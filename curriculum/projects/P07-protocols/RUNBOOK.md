# P07 runbook (planned)

The implementation is not yet in the repository. This runbook fixes the operational contract.

## 0. Prerequisites (target)

- Rust stable (edition 2024) and Cargo.
- Optional: C++23 and CMake for the equivalence implementation.
- A POSIX-like shell, or PowerShell with equivalent commands.

## 1. Setup

```bash
cd curriculum/projects/P07-protocols
cargo build --release
cargo test --release
```

## 2. Test

```bash
cargo test --release -- --nocapture
```

The critical tests, in order:

1. Codec roundtrip.
2. Sequence continuity.
3. Gap detection and repair.
4. Duplicate idempotence.
5. Snapshot plus delta equivalence.
6. Truncation and corruption at every byte offset.
7. Cross-run replay hash.
8. Fencing and split-brain.

## 3. Fuzz

```bash
cargo +nightly fuzz run decoder
```

Run for at least one hour before claiming decoder robustness. Keep the corpus and the crash artefacts.

## 4. Benchmark

Report:

- messages per second, decode only;
- messages per second, decode plus book update;
- p50/p99/p99.9 latency;
- allocation count per message;
- resident memory after a 10 million message replay.

Benchmark with the same tape and the same build flags. A throughput number without a latency distribution hides the tail that matters.

## 5. Profile

```bash
perf record -g target/release/replay cases/feed.tape
perf report
```

Look for bounds checks, allocation, branch misses and cache misses, in that order. On Windows, use the Visual Studio profiler or WSL.

## 6. Clean

```bash
cargo clean
rm -rf out/
```

Do not delete `cases/` or `expected/`; they are the specification.

## 7. Reproduce

```bash
git rev-parse HEAD
rustc --version
cargo --version
cargo run --release -- replay cases/feed.tape --out out/feed.replay
sha256sum out/feed.replay
```

Record the commit, toolchain, flags and hash.

## 8. Analyze

- Where is the first gap, and how was it repaired?
- How many duplicates were seen, and were they idempotent?
- Does the reconstructed book match the snapshot at every checkpoint?
- What is the p99.9 decode latency under a burst?
- What happens when the clock jumps backwards?
- Can the old leader write after failover? Show the fencing rejection.
- What is the recovery time from a cold start?

## 9. Present

Five slides:

1. **Protocol** — message set, sequence and snapshot model.
2. **Failure injection** — gaps, duplicates, reordering, truncation.
3. **Replay** — determinism and hashes.
4. **Failover** — lease, fencing and the split-brain drill.
5. **Limits** — teaching subset, no certification, no kernel bypass.

## 10. Post-mortem template

Use the P01 template. For feed incidents, add:

- Which sequence gap or corruption was detected first?
- Did the system stop using state before repair?
- Was the resync correct, and how was it verified?
- Did failover produce two writers? If so, which fence failed?
- What test now covers the failure?

## 11. Ready criteria

- [ ] All tests and the fuzz target pass.
- [ ] Replay hash is stable across runs and machines.
- [ ] Gap, duplicate and reorder drills are documented.
- [ ] Split-brain drill shows the stale writer rejected.
- [ ] Benchmarks include tail latency and memory.
- [ ] Runbook reproduced from a clean checkout.
