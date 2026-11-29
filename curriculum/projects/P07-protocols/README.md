# P07 · Market-data protocol and deterministic replay

**Status: planned.** This is the project brief and the acceptance contract.

A feed handler that loses a message, applies a delta twice or silently reorders events will make every downstream number wrong while the system looks healthy. This project builds the protocol layer where correctness is observable: sequence numbers, gaps, retransmission, snapshots, clocks and replay.

## Why this project

M10 covers exchanges and protocols, M13 covers operating systems and measurement, and M14 covers Rust and C++23. P07 is the applied test:

- A snapshot plus a delta stream must reconstruct the book exactly.
- A gap must be detected before the state is used.
- A duplicate must be idempotent.
- Replay must be bit-for-bit deterministic across runs and platforms.
- Failover must not create two active writers.

## Scope

| Component | Requirement |
|---|---|
| FIX-like session | Logon, heartbeat, sequence numbers, resend request, reject, logout |
| ITCH-like feed | Add, execute, cancel, replace, delete; order reference numbers |
| Snapshot | Sequence-stamped book image |
| Delta log | Append-only, length-prefixed, checksummed records |
| Gap handling | Detect, request retransmission, buffer or resync |
| Clock handling | Monotonic receive time, exchange timestamp, normalisation |
| Replay | Deterministic reconstruction and canonical output |
| Failover | Leader election or lease; single active writer |

## Proposed layout

```
P07-protocols/
  rust/
    session/              FIX-like state machine and codec
    feed/                 ITCH-like decoder and book builder
    replay/               deterministic engine and hasher
    failover/             lease and fencing
  cpp/                    optional second implementation for equivalence
  cases/                  encoded message tapes
  expected/               canonical replay output
  docs/                   protocol notes and state diagrams
```

## Message format

The tape is length-prefixed and checksummed so a truncated record is detectable:

```
record := length:u32 | type:u8 | sequence:u64 | payload | crc32:u32
```

Sequence numbers are per channel and strictly increasing. A duplicate is accepted only if its payload hash matches the stored record; otherwise it is a protocol error.

## State machine

```
DISCONNECTED -> CONNECTING -> LOGON_SENT -> ACTIVE
ACTIVE -> RESEND_REQUESTED -> ACTIVE
ACTIVE -> LOGOUT_SENT -> DISCONNECTED
any -> FAILED
```

Every transition is in an explicit table. An event that is illegal in the current state returns a typed error and leaves the state unchanged. Terminal states have no outgoing transitions.

## Book reconstruction

The book builder applies:

1. Snapshot at sequence `S`.
2. Deltas with sequence `S+1, S+2, ...`.
3. Buffered deltas when a gap is detected.
4. Resync if the gap cannot be repaired from the retained log.

Invariants after every event:

- Best bid < best ask.
- Every order reference appears at most once.
- Level quantities equal the sum of their orders.
- The applied sequence is contiguous.
- The checksum of the reconstructed book matches the expected value.

## Determinism

Replay must produce identical bytes on every run. Sources of nondeterminism to eliminate:

- wall-clock time in output;
- hash-map iteration order;
- floating-point formatting;
- thread scheduling;
- uninitialised memory;
- locale-dependent formatting.

The canonical output uses integer prices, fixed-width fields and a stable sort.

## Failover

The failover drill uses a lease with a fencing token:

- Only the holder of a valid, unexpired lease may write.
- Every write carries the fencing token; the storage layer rejects stale tokens.
- A new leader must obtain a higher token before writing.
- The old leader is fenced even if it believes it is still active.

Test: partition the leader, elect a new one, heal the partition and assert the old leader's writes are rejected and its state is reconciled.

## Quick start (target)

```bash
cd curriculum/projects/P07-protocols
cargo run --release -- replay cases/feed.tape --out out/feed.replay
cargo test --release
```

## Tests (target)

- Codec roundtrip for every message type.
- Sequence gap, duplicate and reorder injection.
- Snapshot plus delta equals direct application.
- Truncated and corrupted records are rejected at the right offset.
- Replay is byte-identical across runs and builds.
- State-machine transition table is exhaustive.
- Fencing rejects a stale writer.
- Clock normalisation handles a backwards jump.

## Definition of done

- [ ] Snapshot plus delta reconstructs the book.
- [ ] Injected gaps, duplicates and reordering are detected or repaired.
- [ ] Replay is bit-for-bit deterministic across runs.
- [ ] Failover cannot create two active writers.
- [ ] Runbook reproduced from a clean checkout.

## What this project will not do

- No claim of full FIX or ITCH conformance; the messages are a teaching subset.
- No exchange certification, drop copy or regulatory reporting.
- No kernel-bypass or hardware timestamping.
- No multi-venue best-execution routing.

## Exercises

1. Add a second channel and prove per-channel sequence independence.
2. Add a compression layer and show replay is unchanged.
3. Replace the lease with Raft and re-run the split-brain drill.
4. Add a market-data replay that reproduces P01's expected trades.
5. Measure decode latency at the 99.9th percentile under a burst.
6. Add a fuzz target for the decoder and run it for an hour.

## Read next

- M10 for the protocol and exchange topics.
- M13 for memory, I/O and measurement.
- M14 for Rust and C++23 mechanics.
- P01 for the book semantics that replay must reproduce.
