# P11 data pipeline report

Deterministic tick ingestion, validation, deduplication, late-data quarantine
and one-minute bar construction. The same cases are replayed by the Python
reference and the C++23 implementation.

## Configuration

- Bar size: 60000 ms
- Allowed lateness: 5000 ms
- Maximum event/ingest skew: 1000 ms
- Symbols: BTCUSD, ETHUSD, SOLUSD

## Totals

| Metric | Value |
| --- | ---: |
| Cases | 4 |
| Input rows | 32 |
| Accepted ticks | 18 |
| Quarantined rows | 14 |
| Bars | 9 |
| Invariant failures | 0 |
| Nondeterministic cases | 0 |

## Cases

| Case | Input | Accepted | Quarantined | Bars | Fingerprint | Checks |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| 01-clean | 8 | 8 | 0 | 3 | `2c3f389ab2c5fa95` | pass / deterministic |
| 02-duplicates | 6 | 3 | 3 | 3 | `43025ecf1eec1212` | pass / deterministic |
| 03-late | 6 | 4 | 2 | 2 | `09a259401f8f1c3c` | pass / deterministic |
| 04-invalid | 12 | 3 | 9 | 1 | `5ef0680f3ddf0099` | pass / deterministic |

## Quarantine reasons

| Reason | Count |
| --- | ---: |
| BAD_PRICE | 1 |
| BAD_QTY | 1 |
| BAD_SIDE | 1 |
| BAD_TIMESTAMP | 1 |
| BAD_VENUE | 1 |
| DUPLICATE | 1 |
| DUPLICATE_CONFLICT | 2 |
| EVENT_AFTER_INGEST | 1 |
| LATE_EVENT | 3 |
| MALFORMED_ROW | 1 |
| UNKNOWN_SYMBOL | 1 |

## Invariants checked

- `input = accepted + quarantined` after every run.
- Accepted event IDs are unique and sorted by `(event_time_ms, event_id)`.
- Bar volume and trade count reconcile to accepted ticks.
- OHLC ordering holds; VWAP is the integer rounded notional/volume.
- Every bar start is aligned to the configured bar size.
- Re-running the same input produces the same fingerprint.
