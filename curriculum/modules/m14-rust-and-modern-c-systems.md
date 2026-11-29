# M14 · Rust and modern C++ systems

**Stage:** Foundations  
**Project:** P01 · Limit order book and matching engine  
**Prerequisites:** M13 · Core developer and operating-system knowledge  
**Topics:** 77 · **Invariants:** 5

## Why this module exists

Rust gives memory and thread safety without a garbage collector; modern C++ gives deterministic control and a mature low-latency ecosystem. A serious systems quant can read and test both, and knows the FFI boundary.

## Topics

### Rust type and trait system

- Send and Sync
- Rc and Arc
- Interior mutability
- Variance
- Lifetimes
- Trait objects
- Dynamic dispatch
- Static dispatch
- Pin
- Sealed traits
- GATs
- const generics

### Rust async and concurrency

- Future polling
- Async runtimes
- Waker
- Reactor and executor
- Cancellation safety
- Structured concurrency
- Tokio internals
- Rayon parallelism
- Tokio task scheduling
- CPU affinity
- NUMA-aware Rust

### Rust unsafe and interop

- Unsafe code contracts
- Alias requirements
- Miri
- Loom
- FFI
- C ABI
- PyO3
- Zero-copy interop
- Panic behavior
- Abort and unwind
- Panic fencing

### Rust performance and delivery

- Allocators
- Custom allocators
- Profiling Rust binaries
- Cross-compilation
- MSRV
- Rust security maintenance
- Supply-chain dependency risks
- Lock files
- Audit
- Miri and sanitizer strategies
- Benchmarking without compiler-elision errors
- SIMD support
- no_std
- embedded systems
- mmap
- shared memory
- lock-free queues
- memory reclamation
- async networking
- protocol parsers
- zero-copy parsers
- enum-driven state machines
- error handling in financial systems
- fail-fast policies
- deterministic restart
- tracing and span costs
- must_use
- dependency API stability

### C++23 and low-latency C++

- Concepts and requires
- Ranges and views
- Coroutines
- std::expected
- std::mdspan
- std::flat_map and flat_set
- Modules
- constexpr and consteval
- Move semantics and Rule of Zero/Five
- Custom allocators and PMR
- SIMD and intrinsics
- ABI and symbol visibility
- Link-time optimization
- Sanitizers and fuzzing
- C++/Rust FFI boundaries

## Invariants you must be able to state

1. A Send/Sync claim is justified by the ownership and aliasing model.
2. An unsafe block has a safety comment, an invariant and a test strategy.
3. A lock-free structure names its memory-ordering assumptions and reclamation scheme.
4. A C++ hot path avoids exceptions, hidden allocations and virtual dispatch unless measured otherwise.
5. An FFI boundary defines ownership, lifetime, error and panic behaviour on both sides.

## Build

Implement the P01 matching engine in Python and C++23, then add a Rust replay harness that reads the same event log and checks the same invariants.

## Financial interpretation

Language choice is a risk decision: safety, determinism, tooling and latency trade off differently for research, gateways and risk services.

## Evidence

- Project: [P01 · Limit order book and matching engine](../projects/P01-order-book/README.md)
- Stack: Python 3.12+, C++23, CMake
- Definition of done:
  - Python and C++ replay the same JSONL cases to the same trades and snapshots.
  - Invariants are checked after every event.
  - A randomized stress case never produces a crossed book or lost quantity.
  - The runbook covers setup, test, benchmark, profile, clean, reproduce and post-mortem.

## Next step

Continue with [M15 · Paper reading and scientific literacy](m15-paper-reading-and-scientific-literacy.md).
