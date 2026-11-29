# P01 · Limit order book and matching engine

A readable Python reference implementation and a C++23 implementation that replay the same event tape to the same trades and snapshots.

This is the first project because it teaches the two habits everything else depends on:

1. **State has invariants.** An order book is not a bag of orders; it is a price-time priority structure with conservation of quantity.
2. **Replay is the test.** A deterministic tape plus canonical output is worth more than a hundred hand-written assertions about internal fields.

## What is implemented

- Integer-tick prices; no floating point in the book.
- Price-time priority, partial fills, maker-price execution.
- Add, cancel and modify.
- Same-price quantity decrease keeps priority; same-price increase keeps priority; a price change is a cancel/replace and may trade immediately.
- Explicit quantity accounting across both sides.
- Invariant checks after every event in Python and C++.
- Deterministic workload generator using a 64-bit LCG.
- Canonical output and FNV-1a checksum shared by both languages.
- Six tapes, including a 400-event stress case and an invalid-input case.

## Layout

```
P01-order-book/
  cases/                 shared event tapes
  expected/              canonical expected output per tape
  python/orderbook/      Python reference engine, replay, CLI, generator
  cpp/include/orderbook/ C++23 header
  cpp/src/               engine, replay, CLI
  cpp/tests/             C++ unit and cross-language tests
  cpp/tools/bench.cpp    benchmark
```

## Event tape

The tape is deliberately comma-separated so Python and C++ can parse it without a JSON dependency:

```
# comment
A,<id>,<B|S>,<price>,<qty>    add
C,<id>                        cancel
M,<id>,<price>,<qty>          modify
```

Blank lines and `#` comments are ignored. Every other line is an event, even if it is rejected. Rejections are part of the output.

## Output

For each event:

```
REJECT,<event>,<CODE>          if the event was rejected
TRADE,<seq>,<maker>,<taker>,<price>,<qty>
BOOK,<event>,<bid>,<bid_qty>,<ask>,<ask_qty>,<open_orders>,<open_qty>,<traded_qty>
```

At the end:

```
END,<events>,<trades>,<open_orders>,<open_qty>,<traded_qty>,<cancelled_qty>,<checksum>
```

The checksum is FNV-1a over the TRADE, REJECT and BOOK lines, excluding END. Both implementations produce the same bytes.

## Invariants

- `submitted = 2 × traded + cancelled + open` for quantity measured across both sides.
- Best bid < best ask; the book is never crossed after an event.
- Every level's quantity equals the sum of its orders.
- Every order in a level is in the correct side and price.
- No non-positive price or quantity is ever stored.
- Trade and event sequence numbers are strictly increasing.

The Python engine raises `AssertionError`; the C++ engine throws `std::runtime_error`. A failed invariant stops replay.

## Quick start

Python:

```bash
cd curriculum/projects/P01-order-book
PYTHONPATH=python python -m orderbook selftest
PYTHONPATH=python python -m orderbook replay cases/04-modify.tape
```

C++23:

```bash
cd curriculum/projects/P01-order-book/cpp
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
./build/bin/p01_replay ../cases/06-stress.tape | head
```

On Windows with MSYS2 UCRT64:

```powershell
$env:PATH = "C:\msys64\ucrt64\bin;" + $env:PATH
cmake -S curriculum/projects/P01-order-book/cpp -B build/p01 -G "MinGW Makefiles" -DCMAKE_BUILD_TYPE=Release
cmake --build build/p01 --parallel
ctest --test-dir build/p01 --output-on-failure
```

## Benchmark

Python:

```bash
PYTHONPATH=python python -m orderbook bench --events 20000 --seed 42
```

C++:

```bash
./cpp/build/bin/p01_bench cases/06-stress.tape
```

The Python implementation is intentionally readable. The C++ implementation is the first performance reference, not a production engine. A production engine would replace the ordered map with a tick array, avoid per-order allocation and use a lock-free feed path.

## Design notes

- `Order` objects are identified by integer ID. A cancelled ID cannot be reused.
- The bid price index is ascending and the best bid is the last element; the ask index is ascending and the best ask is the first.
- A repriced modify removes the old order, accounts its remainder as cancelled, then submits a new order at the new price. The new order is matched before resting.
- Rejections increment the event counter but do not change book state. The expected output includes the rejected event's BOOK line.
- The stress tape deliberately references orders that have already filled; those events are rejected and must not corrupt accounting.

## What this project does not do

- No hidden/iceberg orders, stop orders, pegs or auctions.
- No self-trade prevention, risk checks, throttles or drop copy.
- No multi-symbol or multi-venue routing.
- No persistence or snapshot/restore (P07).
- No latency modelling; the benchmark measures single-threaded throughput.

## Exercises

1. Add an `R` command that restores a snapshot and prove replay equivalence.
2. Add self-trade prevention with a documented policy and a test for each side.
3. Replace the Python list of price levels with a heap and show the output is unchanged.
4. Add an auction uncross at the open with maximum-volume, minimum-imbalance and reference-price tie-breaks.
5. Add a second symbol and a shared risk limit; prove the invariant still holds.
6. Port the engine to Rust with the same tape and expected outputs (P07/P10 direction).

## Read next

- `RUNBOOK.md` for the full setup, test, benchmark, profile and post-mortem procedure.
- M01 deep dive on coding patterns with invariants.
- M10 for FIX/ITCH and matching lifecycle.
- M11 for execution.
- M14 for Rust and C++23 systems.
