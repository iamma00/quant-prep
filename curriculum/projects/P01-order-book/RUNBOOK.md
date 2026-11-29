# P01 runbook

Setup, test, benchmark, profile, clean, reproduce, analyze, present and post-mortem for the order-book project.

## 0. Prerequisites

- Python 3.12+ (stdlib only).
- C++23 compiler: GCC 13+, Clang 17+ or MSVC 19.38+.
- CMake 3.25+.
- Optional: `perf`, `valgrind`, `hyperfine`, `clang-tidy`, `clang-format`.

On Windows this repository uses MSYS2 UCRT64:

```powershell
$env:PATH = "C:\msys64\ucrt64\bin;" + $env:PATH
```

## 1. Setup

```bash
cd curriculum/projects/P01-order-book
export PYTHONPATH="$PWD/python"
python -m orderbook selftest
```

Expected: `selftest OK` with the number of cases and checks.

C++:

```bash
cmake -S cpp -B cpp/build -DCMAKE_BUILD_TYPE=Release
cmake --build cpp/build --parallel
```

## 2. Test

Python:

```bash
python -m unittest discover -s ../../../tests -p 'test_p01_*.py' -v
```

C++:

```bash
ctest --test-dir cpp/build --output-on-failure
```

Cross-language equivalence is part of the C++ test: every tape in `cases/` is replayed and compared byte-for-byte with `expected/`.

Regenerate expected output only when the semantics change intentionally:

```bash
for tape in cases/*.tape; do
  name=$(basename "$tape" .tape)
  python -m orderbook replay "$tape" --out "expected/$name.out"
done
git diff -- expected/
```

Every diff in `expected/` is a semantic change. Explain it in the commit message.

## 3. Benchmark

```bash
python -m orderbook bench --events 20000 --seed 42
./cpp/build/bin/p01_bench cases/06-stress.tape
```

Record: events, trades, median seconds, events per second, p50/p99/max microseconds (Python) and checksum. Compare only on the same machine, with the same build type and the same tape.

A benchmark without a checksum is a bug: it can be optimised into doing nothing.

## 4. Profile

Python:

```bash
python -m cProfile -s cumtime -m orderbook replay cases/06-stress.tape
```

C++:

```bash
perf record -g ./cpp/build/bin/p01_bench cases/06-stress.tape
perf report
```

On Windows, use Visual Studio's profiler or `perf` under WSL. Look for allocation, `std::map` lookup and list traversal first.

## 5. Clean

```bash
rm -rf cpp/build
find . -name __pycache__ -type d -prune -exec rm -rf {} +
```

Do not delete `cases/` or `expected/`; they are the specification.

## 6. Reproduce

```bash
git rev-parse HEAD
python --version
c++ --version
cmake --version
python -m orderbook replay cases/06-stress.tape
./cpp/build/bin/p01_replay cases/06-stress.tape | sha256sum
```

Record the commit, compiler, flags and checksums in the report.

## 7. Analyze

Answer these in the memo:

- What is the throughput and where is the bottleneck?
- Which operation is O(log n) or worse, and does it matter at the target rate?
- What happens under a burst of cancels?
- Which invariant would fail first if the level index drifted?
- What is the memory per open order?
- What changes for 10 symbols, 1,000 symbols and a full exchange feed?

## 8. Present

A five-slide structure:

1. **Problem** — replay the same tape in two languages; prove equivalence.
2. **Design** — data structures, price-time rules, accounting identity.
3. **Evidence** — tests, stress case, checksums, benchmark.
4. **Failure** — one bug found (quantity conservation), how it was detected and fixed.
5. **Next** — snapshot/restore, auctions, Rust port.

## 9. Post-mortem template

Use this for any incident or failed change:

```markdown
## Summary
One paragraph: what broke, for how long, and the impact.

## Timeline (UTC)
- HH:MM — event
- HH:MM — detection
- HH:MM — mitigation
- HH:MM — recovery

## Trigger
The event that started the failure.

## Root cause
The control or invariant that failed.

## Contributing factors
Design, tests, monitoring, staffing, incentives.

## What went well
Detection, containment, communication.

## Actions
| Action | Owner | Date | Test that proves it |
|---|---|---|---|

## Evidence
Commit, tape, checksum, logs, replay command.
```

## 10. Failure log

Keep a running `EVIDENCE.md` or use the P02 negative-result log:

| Date | Change | Symptom | Root cause | Fix | Test added |
|---|---|---|---|---|---|
| 2026-11-26 | modify accounting | quantity conservation failed | traded volume counted once, identity assumed once | conservation is `S = 2T + C + O` | randomized stress + all tapes |

## 11. Ready criteria

- [ ] Python selftest passes.
- [ ] C++ tests pass.
- [ ] All six tapes match byte-for-byte.
- [ ] Stress case passes with invariant checks after every event.
- [ ] Benchmark recorded with checksum.
- [ ] One profile captured and explained.
- [ ] Runbook reproduced from a clean checkout.
- [ ] Post-mortem written for the last bug.
