# M18 · Market data engineering and lineage

**Stage:** Foundations  
**Project:** P11 · Deterministic market-data pipeline  
**Prerequisites:** M12 · Researcher computing and data engineering  
**Topics:** 80 · **Invariants:** 10

## Why this module exists

Research is only as good as the tape it stands on. A backtest inherits every duplicate, late event, silent schema change and timezone mistake in its input. This module treats ingestion, validation, storage, orchestration and lineage as part of the hypothesis, not as plumbing that someone else owns.

## Topics

### Ingestion and transport

- Batch, micro-batch and streaming ingestion
- FIX, ITCH, OUCH and PCAP adapters
- Message buses and durable queues
- At-least-once, at-most-once and effectively-once delivery
- Backpressure and bounded buffers
- Compression and checksum verification
- Schema registry and wire-format versioning
- Clock synchronisation and timestamp sources
- Raw landing zone and immutable bronze layer
- Replay from the original transport log

### Contracts and validation

- Explicit column types, units and null semantics
- Integer prices and fixed-point quantities
- Strict parsing versus silent coercion
- Range, monotonicity and referential checks
- Row conservation as a first-class invariant
- Fail-closed versus fail-open policy
- Quarantine tables with line numbers and reasons
- Data contracts between producers and consumers
- Schema evolution and compatibility modes
- Synthetic cases for every rejection reason

### Identity, duplicates and idempotency

- Natural keys versus surrogate event identifiers
- Exact duplicates versus conflicting duplicates
- Deduplication windows and retained history
- Idempotent writes and upserts
- Idempotency keys and exactly-once boundaries
- Transaction boundaries across sinks
- Retry storms and poison messages
- Dead-letter queues and manual replay
- Backfill overlap with live traffic
- Reconciliation after a partial write

### Event time, watermarks and replay

- Event time versus ingest time versus processing time
- Allowed lateness and watermark advancement
- Out-of-order arrivals and deterministic sorting
- Session, tumbling and sliding windows
- Late-data policy: drop, quarantine or revise
- Deterministic replay of a historical tape
- Clock skew between venue and collector
- Time-zone and daylight-saving boundaries
- Exchange calendars and trading sessions
- Reprocessing with the original event timestamps

### Storage, layout and table formats

- Parquet, Arrow and column-oriented scans
- Partitioning by date, symbol and venue
- Small-file compaction and retention
- Immutable snapshots and time travel
- ACID table formats and transactional commits
- Catalogues and dataset registries
- Hot, warm and cold storage tiers
- Row-group statistics and predicate pushdown
- Sort order and compression trade-offs
- Local-first caches and offline research

### Orchestration and operations

- DAGs, dependencies and idempotent tasks
- Scheduling, retries and exponential backoff
- Backfills, re-runs and late-arriving partitions
- Service-level objectives and freshness budgets
- Alerting on quality, freshness and volume
- Runbooks and on-call ownership
- Blue/green and shadow pipelines
- Cost and capacity monitoring
- Disaster recovery and restore drills
- Kill switch for a corrupt downstream feed

### Quality, lineage and governance

- Completeness, uniqueness, validity and timeliness
- Volume, distribution and freshness anomalies
- Column-level lineage and impact analysis
- Dataset fingerprints and manifests
- Code revision, environment and seed capture
- Data licences and redistribution limits
- Personal data and permitted-use boundaries
- Retention, deletion and legal hold
- Access control and audit trails
- Blameless data-incident post-mortems

### Bars, features and point-in-time correctness

- Time, tick, volume and dollar bars
- Trade bars versus quote bars
- OHLCV, VWAP and notional reconciliation
- Corporate actions and price adjustment
- Availability time versus period time
- Point-in-time joins and as-of semantics
- Survivorship-free universes
- Feature stores and training-serving skew
- Leakage audits for derived features
- Bar construction as a versioned contract

## Invariants you must be able to state

1. Every input row is accepted or quarantined with a reason; input equals accepted plus quarantined.
2. A record is identified by source and event id, and the duplicate policy is explicit and tested.
3. Accepted events are ordered by event time and then event id, never by hash iteration order.
4. Event time, ingest time and processing time are separate; lateness is measured against a declared watermark.
5. Every published output is an immutable snapshot with counts, hashes and the code revision that produced it.
6. A retry or backfill is idempotent and cannot double-count volume, notional or trades.
7. Bar volume and notional reconcile exactly to the accepted ticks that built them.
8. A point-in-time join uses availability time; no future row can enter a feature or a label.
9. Schema changes are versioned and rejected before ingestion, never coerced silently.
10. A pipeline failure fails closed and leaves downstream consumers on the last verified snapshot.

## Build

Implement P11: a deterministic tick pipeline in Python and C++23 with identical golden bundles, explicit quarantine reasons, integer OHLCV bars and a manifest that proves row conservation and reproducibility.

## Financial interpretation

A price series is a claim about what was knowable and when. Data engineering is how that claim becomes auditable; without it, alpha is usually a timestamp bug with a good story.

## Evidence

- Project: [P11 · Deterministic market-data pipeline](../projects/P11-data-pipeline/README.md)
- Stack: Python 3.12+, C++23, CMake
- Definition of done:
  - Python and C++ produce byte-identical bundles for every shared case.
  - Every input row is accepted or quarantined; totals reconcile after every run.
  - Duplicate, late and invalid rows have explicit machine-readable reasons.
  - Bar volume, notional, OHLC ordering and integer VWAP satisfy their invariants.
  - The manifest fingerprints ticks, bars and quarantine and records the policy.
  - A generated tape benchmarks the pipeline and re-runs produce the same fingerprint.
- Deep dive: [data-pipeline-contracts.md](../deep-dives/data-pipeline-contracts.md)

## Next step

Return to the [curriculum map](../README.md) and start the validation gate.
