# Data pipeline contracts: from tape to trusted bar

A price history is not a fact. It is a set of decisions about which messages
were real, which were duplicates, when they became knowable, what was done with
the late ones and which version of the code transformed them. A research result
inherits every one of those decisions.

This deep dive is the reference for M18 and P11. It covers the contracts that
make a market-data pipeline auditable, the failure modes that survive unit
tests, and the questions to ask before trusting a bar.

## The pipeline is a sequence of contracts

Every stage promises something to the next stage:

| Stage | Promise |
|---|---|
| Transport adapter | Bytes are complete, checksummed and attributed to a source. |
| Parser | The row is either a typed record or a typed rejection. |
| Validator | Domain rules are applied with an explicit policy. |
| Deduplicator | Identity and conflict rules are deterministic. |
| Event-time operator | Ordering and lateness are defined against a watermark. |
| Aggregator | Outputs reconcile exactly to accepted inputs. |
| Writer | The snapshot is immutable and fingerprinted. |
| Catalogue | Consumers can find the snapshot, its schema and its lineage. |

A break anywhere becomes a silent lie downstream. The most expensive data bugs
are not crashes; they are plausible numbers produced from a violated contract.

## Contract one: schema and units

Write the schema down before writing the parser. At minimum: field name, type,
unit, nullability, allowed range and owner. Prices in integer ten-thousandths
and quantities in integer units make cross-language determinism possible. A
floating-point price invites two languages, two rounding modes and two answers.

Rules that pay for themselves:

- Reject quoted commas unless the parser explicitly supports quoting.
- Reject empty required fields instead of defaulting them.
- Reject a leading `+`, whitespace and thousands separators in integers.
- Keep event time in UTC milliseconds; local time belongs to presentation.
- State whether a missing value means zero, unknown or unavailable.
- Version the schema and reject incompatible changes before ingestion.

Silent coercion is the enemy. A parser that turns `"abc"` into zero has not
parsed anything; it has invented a trade.

## Contract two: identity and duplicates

An event id is only unique inside a source. The durable key is usually
`(source, event_id)` or `(venue, session, sequence)`. Define it explicitly.

There are two duplicate classes:

- **Exact duplicate.** Same key and same payload. Safe to drop, but count it.
- **Conflicting duplicate.** Same key, different payload. Never choose silently.
  Quarantine it, alert, and reconcile against the venue or the raw transport log.

Deduplication needs a window. An unbounded set of every id ever seen is a memory
leak; a one-minute window will miss a replay from yesterday. The window is a
policy decision tied to the maximum retransmission horizon of the source.

Idempotency is the write-side counterpart. A retry after a timeout must not
double-count. Store the idempotency key atomically with the effect, not after it.
"Exactly once" is usually "effectively once": at-least-once delivery plus an
idempotent sink plus a reconciliation job.

## Contract three: time

Three clocks matter and they are not interchangeable:

- **Event time** is when the exchange says the event happened.
- **Ingest time** is when the collector received it.
- **Processing time** is when the pipeline handled it.

A watermark is a claim that no event older than a threshold is expected. It is
not a wall-clock time and it is not a guarantee. Late data still arrives. The
policy must say whether a late row is dropped, quarantined, or used to revise a
published bar. Revision is the most dangerous option because it changes history;
if you choose it, version the output and notify consumers.

Determinism requires sorting by `(event_time, event_id)`, not by arrival order,
thread completion order or hash iteration order. The same tape must produce the
same bytes on a laptop, a CI runner and a replay cluster. Wall-clock timestamps
inside the output destroy that property.

## Contract four: quarantine instead of deletion

A rejected row is evidence. Keep the original line number, the raw key and a
machine-readable reason. Quarantine is not a graveyard; it is a work queue.

Useful reason codes are stable and specific:

```text
MALFORMED_ROW
BAD_EVENT_ID
DUPLICATE
DUPLICATE_CONFLICT
BAD_TIMESTAMP
EVENT_AFTER_INGEST
UNKNOWN_SYMBOL
BAD_PRICE
BAD_QTY
BAD_SIDE
BAD_VENUE
LATE_EVENT
```

Two metrics follow immediately: rejection rate by reason, and time-to-empty for
the quarantine queue. A pipeline that quarantines 30% of a feed is not healthy
just because it did not crash.

Row conservation is the first invariant: every input row is accepted or
quarantined. If those totals do not reconcile, a row disappeared and no
downstream number can be trusted.

## Contract five: bars are derived, not observed

A one-minute bar is an aggregation with a versioned definition. State:

- the bar size and alignment (UTC epoch milliseconds, not local midnight);
- whether it uses trades, quotes or midpoints;
- how open, high, low and close are selected when events share a timestamp;
- the VWAP rounding rule and the notional unit;
- how empty minutes are represented (omitted, forward-filled or null);
- how sessions, holidays and daylight-saving transitions are handled.

Bar invariants are cheap and catch expensive bugs:

- volume equals the sum of accepted tick quantities;
- trade count equals the number of accepted ticks;
- `low <= min(open, close) <= max(open, close) <= high`;
- VWAP equals rounded notional divided by volume;
- every bar start is aligned to the configured size.

Point-in-time correctness is a separate contract. A join must use the time a
field became available, not the period it describes. A restated GDP number and
a revised earnings estimate are different facts from their first prints. A
feature that uses the later value is a time machine, and the backtest will love
it.

## Contract six: storage and snapshots

The research layer should read immutable snapshots, not a mutable table that
changes under a running experiment. Each snapshot needs a manifest with:

- dataset name and schema version;
- row counts by partition and by quarantine reason;
- content hashes of the canonical files;
- the code revision and configuration that produced it;
- the input snapshot or transport offset it came from;
- the creation time of the snapshot, not of the rows.

Columnar formats such as Parquet and Arrow are the default for research because
they scan cheaply and preserve types. Partition by date first, then symbol or
venue only when the query pattern justifies it. Small files are a tax: compact
them, but never rewrite history in place without a new snapshot id.

Table formats add ACID commits and time travel. They do not remove the need for
lineage. A transaction that commits garbage is still a transaction.

## Contract seven: orchestration and failure

A scheduled task is not a pipeline. A pipeline has dependencies, idempotency,
retries, alerting and a documented recovery path. Backfills overlap with live
traffic, so the write path must be able to absorb a re-run of last Tuesday
without duplicating it.

Design for these failures:

- a poison message that crashes every retry;
- a partial write between two sinks;
- a schema change deployed by the producer at 02:00;
- a clock jump or a daylight-saving boundary;
- a partition that arrives six hours late;
- a corrupt file that passes the checksum because the checksum was computed
  after corruption;
- a downstream consumer that reads the directory while it is being written.

The safe pattern is write-new, verify, then atomically publish a pointer. Never
let consumers watch a half-written directory. Fail closed: if the new snapshot
fails its invariants, keep serving the last verified snapshot and page a human.

## Contract eight: lineage and governance

Lineage answers three questions: where did this number come from, what else is
affected if it is wrong, and who is allowed to use it. Column-level lineage is
more useful than dataset-level lineage because it identifies the exact feature
and report that inherited a bad field.

Governance is part of engineering:

- record the licence and permitted use of every external dataset;
- keep personal or confidential fields out of research copies;
- enforce retention and deletion, including backups and caches;
- log who read or exported a restricted dataset;
- preserve evidence for audits and incidents;
- treat vendor SLA breaches as data-quality incidents with an owner.

A dataset without a licence is not free; it is a liability with a download
button.

## A minimal production checklist

Before a dataset is used for research, answer yes to all of these:

- [ ] The schema, units and null semantics are written down and versioned.
- [ ] Every input row is accepted or quarantined with a reason.
- [ ] Identity and duplicate policy are explicit and tested.
- [ ] Event, ingest and processing time are separate.
- [ ] The watermark and late-data policy are declared.
- [ ] Ordering is deterministic and independent of thread or hash order.
- [ ] Bars reconcile exactly to accepted ticks.
- [ ] The snapshot is immutable and has a manifest with hashes.
- [ ] A re-run or backfill is idempotent.
- [ ] Point-in-time joins use availability time.
- [ ] The code revision and config are recorded with the data.
- [ ] A failed run leaves consumers on the last verified snapshot.
- [ ] Licence, retention and access rules are recorded.

If any box is unchecked, the correct status is "unknown", not "probably fine".

## How this appears in an interview

Data-engineering interview questions are usually invariant questions in
disguise. When asked how to ingest a feed, say the contract before the tool:

> "I would land the raw bytes immutably, parse into a typed record, key it by
> source and event id, validate units and ranges, and quarantine rejects with a
> reason. I would sort by event time and id, define a watermark and a late-data
> policy, and publish an immutable snapshot with counts and hashes. The runner
> would be idempotent, so a retry cannot double-count. The first tests are row
> conservation, duplicate conflict handling, late-event policy and bar
> reconciliation."

That answer demonstrates more production judgment than a list of vendor logos.

## Mapping to the projects

| Contract | Where it is exercised |
|---|---|
| Strict schema and integer units | P11 `python/datapipe/pipeline.py`, `cpp/src/pipeline.cpp` |
| Duplicate and conflict policy | P11 cases 02 and 04, both test suites |
| Watermark and late data | P11 case 03 and the generated tape |
| Quarantine with reasons | P11 `quarantine.csv` and report totals |
| Deterministic ordering | P11 canonical bundle and FNV-1a fingerprint |
| Bar reconciliation | P11 invariants and Python/C++ tests |
| Immutable manifest | P11 `manifest.json` with section hashes |
| Replay determinism | P01 order-book tape and P11 bundle comparison |
| Point-in-time correctness | M12 and P02 validation harness |
| Incident response | P10 reliability drills |

## Exercises

1. Add a `source` column and change identity to `(source, event_id)`. Add a case
   where the same id from two sources is legitimate and must not be deduplicated.
2. Add a second late-data policy that revises a published bar. Version the bar
   and show which downstream manifest changes.
3. Replace FNV-1a with SHA-256 and prove the manifest still matches the files.
4. Add a partition key and write one file per `(symbol, date)`. Make the merge
   deterministic regardless of file discovery order.
5. Inject a schema change mid-tape and reject it before ingestion with a
   versioned error rather than a column shift.
6. Build a tiny orchestration DAG that runs the Python and C++ pipelines, diffs
   their bundles and publishes only on a match.
7. Add a point-in-time feature join and a deliberately leaky join, then show the
   backtest improvement that the leak creates.

## Further reading

- M18 for the full topic list and invariants.
- P11 README and RUNBOOK for the runnable reference.
- P02 for the validation gate that consumes the pipeline's snapshots.
- P07 for protocol-level replay and gap recovery.
- P10 for incident command when a feed or a snapshot is wrong.
