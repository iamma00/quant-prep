# P11 - Deterministic market-data pipeline

A small production-shaped data pipeline implemented twice: a readable Python
reference and a C++23 writer. Both consume the same tick tape, apply the same
validation and lateness policy, build one-minute bars and emit the same bytes.

The point is not to move CSV files. The point is to make the data path
**auditable**: every input row is either accepted or quarantined with a reason,
every output is deterministic, and the manifest fingerprints the exact files
that downstream research will use.

## What is implemented

| Stage | Python | C++23 |
|---|---|---|
| Strict CSV schema and integer parsing | `datapipe/pipeline.py` | `cpp/src/pipeline.cpp` |
| Duplicate and conflicting-duplicate detection | yes | yes |
| Event-time, ingest-time and clock-skew checks | yes | yes |
| Late-data watermark and quarantine | yes | yes |
| Deterministic sort by `(event_time_ms, event_id)` | yes | yes |
| One-minute OHLCV and integer VWAP bars | yes | yes |
| Quarantine with line number and reason | yes | yes |
| FNV-1a manifest over outputs | yes | yes |
| CLI `bundle`, `run`, `verify`, `report`, `bench` | yes | `bundle`, `run`, `verify`, `bench` |
| Golden bundles and unit tests | `tests/test_p11_pipeline.py` | `cpp/tests/test_pipeline.cpp` |

Both writers use integer prices (`price_e4`, ten-thousandths) and integer
quantities. No floating point appears in the output path, so the two languages
cannot disagree about formatting or rounding.

## Quick start

```bash
cd curriculum/projects/P11-data-pipeline
export PYTHONPATH="$PWD/python"

python -m datapipe bundle cases/01-clean.csv
python -m datapipe verify cases/03-late.csv
python -m datapipe run cases/01-clean.csv --out-dir out/01-clean
python -m datapipe report --cases cases \
  --out reports/pipeline-report.md \
  --json reports/pipeline-report.json
```

`bundle` prints the canonical text used by the golden tests:

```
TICKS
...
BARS
...
QUARANTINE
...
MANIFEST
{...}
END
```

`run` writes the same content as separate files: `ticks.csv`, `bars.csv`,
`quarantine.csv`, `manifest.json` and `bundle.txt`.

## C++23 build

```bash
cmake -S curriculum/projects/P11-data-pipeline/cpp -B build/p11 \
  -DCMAKE_BUILD_TYPE=Release
cmake --build build/p11 --parallel 4
ctest --test-dir build/p11 --output-on-failure
```

Or run the CLI directly:

```bash
build/p11/bin/p11_pipeline verify \
  curriculum/projects/P11-data-pipeline/cases/01-clean.csv
```

The C++ test binary compares every `cases/*.csv` bundle with
`expected/*.out`. The Python test does the same. Matching both against the same
golden files is the cross-language contract.

## Input contract

Header:

```text
event_id,event_time_ms,ingest_time_ms,symbol,price_e4,qty,side,venue
```

- `event_id`: unique string; the first occurrence wins.
- `event_time_ms`: exchange event time, Unix milliseconds.
- `ingest_time_ms`: local receive time, Unix milliseconds.
- `symbol`: one of `BTCUSD`, `ETHUSD`, `SOLUSD` by default.
- `price_e4`: integer price in ten-thousandths; must be positive.
- `qty`: integer quantity; must be positive.
- `side`: `B` or `S`.
- `venue`: non-empty venue code.

The parser is intentionally strict. Quoted commas, floating-point prices and
implicit schemas are rejected rather than guessed.

## Policy

| Rule | Behaviour |
|---|---|
| Malformed row | `MALFORMED_ROW` |
| Empty event ID | `BAD_EVENT_ID` |
| Exact duplicate ID and payload | `DUPLICATE` |
| Same ID, different payload | `DUPLICATE_CONFLICT` |
| Unparseable or negative timestamp | `BAD_TIMESTAMP` |
| Event time more than 1,000 ms after ingest | `EVENT_AFTER_INGEST` |
| Symbol outside the configured universe | `UNKNOWN_SYMBOL` |
| Non-positive price | `BAD_PRICE` |
| Non-positive quantity | `BAD_QTY` |
| Side not `B`/`S` | `BAD_SIDE` |
| Empty venue | `BAD_VENUE` |
| Event older than max event time minus 5,000 ms | `LATE_EVENT` |

Quarantine is not deletion. Every rejected row remains in `quarantine.csv` with
its original line number and a machine-readable reason. A data-quality alert can
be built from the reason counts without re-reading the raw feed.

## Output contract

`ticks.csv` contains accepted ticks sorted by `(event_time_ms, event_id)`.
`bars.csv` contains one row per `(symbol, bar_start_ms)` with open, high, low,
close, volume, notional, integer VWAP and trade count. `manifest.json` contains:

- the policy (`bar_ms`, `lateness_ms`, `max_skew_ms`, symbols);
- counts (`input`, `accepted`, `quarantined`, `duplicates`, `bars`);
- FNV-1a fingerprints of the three CSV payloads;
- the maximum accepted event time.

FNV-1a is used because it is trivial to implement identically in both languages
and adequate for detecting accidental drift. It is not a cryptographic
signature. Production lineage should use SHA-256 or BLAKE3 from a maintained
library and should sign the manifest.

## Invariants

- `input_rows = accepted + quarantined`.
- Accepted event IDs are unique.
- Accepted ticks are sorted by `(event_time_ms, event_id)`.
- Bar volume equals accepted tick volume.
- Bar trade count equals accepted tick count.
- OHLC ordering holds and VWAP equals rounded `notional / volume`.
- Every bar start is aligned to the configured bar size.
- Re-running the same input produces the same fingerprint.

The pipeline fails closed if an invariant is violated.

## Layout

```text
P11-data-pipeline/
  cases/                  shared input tapes
  expected/               canonical bundles used by both test suites
  python/datapipe/        Python reference pipeline, report and CLI
  cpp/                    C++23 pipeline, CLI, tests and benchmark
  reports/                generated Markdown and JSON report
  README.md
  RUNBOOK.md
```

## Limits and production upgrades

- The tape is CSV, not a real feed. A production adapter would ingest FIX,
  ITCH, PCAP or a message bus and preserve the same normalized contract.
- The watermark is based on the maximum event time seen, not on a distributed
  event-time system. For out-of-order streams, use a proper watermark and
  allowed-lateness operator with checkpointed state.
- FNV-1a is a drift detector, not a security primitive.
- The pipeline is single-process. The next step is partitioned parallel
  processing with a deterministic merge, then a replayable exactly-once sink.
- Schema evolution is deliberately out of scope. A production registry would
  version the header and reject incompatible changes before ingestion.
