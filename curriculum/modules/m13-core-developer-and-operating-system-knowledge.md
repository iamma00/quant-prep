# M13 · Core developer and operating-system knowledge

**Stage:** Foundations  
**Project:** P01 · Limit order book and matching engine  
**Prerequisites:** None  
**Topics:** 118 · **Invariants:** 5

## Why this module exists

Latency and correctness live below the strategy code: in the scheduler, allocator, NIC, page cache, syscall path and clock. A quant developer who cannot read that stack cannot diagnose a tail.

## Topics

### Processes and memory

- Operating-system processes
- Threads
- Virtual memory
- Page faults
- Copy-on-write
- Shared memory
- Interprocess communication
- File descriptors
- System calls

### I/O and networking

- Sockets
- Epoll
- IOCP
- io_uring
- Polling
- Blocking versus nonblocking I/O
- TCP flow control
- Congestion control
- Nagle algorithm
- TCP_NODELAY
- UDP reliability
- Batching
- Ring buffers
- Circular logs

### Storage and serialization

- Append-only storage
- Write-ahead logs
- Checksums
- CRC
- Checksums for corrupted packets
- Message framing
- Serialization
- Protocol versioning
- Schema evolution
- Endian-safe formats
- Flat buffers
- Cap'n Proto
- Protobuf
- Backward compatibility
- Forward compatibility
- Zero-copy

### Allocators, CPU and topology

- Memory pools
- Slab allocators
- Object pools
- Ring allocators
- Arena allocators
- Alignment
- Cache coloring
- NUMA allocation
- CPU pinning
- IRQ affinity
- Interrupt coalescing
- Busy polling
- Processor topology
- SMT
- Hyperthreading
- BIOS settings
- OS tuning
- Power management
- PCIe and NIC topology
- Kernel configuration

### Compiler and performance

- Compiler optimization
- Link-time optimization
- Profiling guided optimization
- Assembly reading
- SIMD
- Vectorization
- Auto-vectorization limitations
- Intrinsics
- Vectorization barriers
- Branchless code
- Template metaprogramming
- Compile-time dispatch
- ABI
- Linkers
- Dynamic linking
- Static linking
- Symbol visibility
- Relocation
- Shared libraries
- Exception paths

### Correctness and operations

- Sanitizers
- Fuzzing
- Property testing
- Deterministic seeds
- Replay systems
- Fault injection
- Process supervision
- Core dumps
- Symbolication
- Secure memory
- Secrets handling
- Capability design
- Least privilege
- Sandboxing
- Container networking
- Resource limits
- cgroups
- Seccomp
- eBPF
- Observability internals

### Measurement

- Disassembling hot paths
- Tail latency
- Histogram buckets
- Clock read costs
- Sampling bias
- Coordinated omission
- Benchmark methodology
- A/B and canary benchmark comparisons
- Thermal throttling
- Frequency scaling
- Jitter
- Noise isolation
- I/O scheduler
- Swapping
- Time and clock sources
- RDMA
- Kernel bypass
- FPGA acceleration
- GPU accelerators

## Invariants you must be able to state

1. A latency claim states the percentile, the load and the measurement point.
2. A benchmark warms up, pins the CPU and reports variance, not just the mean.
3. A binary search does not cross an allocation, a syscall or a lock on the hot path.
4. A restart is deterministic from the last durable event.
5. A secret never appears in a log, a core dump or a crash report.

## Build

Profile a market-data parser and an order gateway; reduce tail latency without changing semantics, then prove it with a replay and a histogram.

## Financial interpretation

Microseconds are a budget. The OS is part of the strategy, and tail latency is part of the risk.

## Evidence

- Project: [P01 · Limit order book and matching engine](../projects/P01-order-book/README.md)
- Stack: Python 3.12+, C++23, CMake
- Definition of done:
  - Python and C++ replay the same JSONL cases to the same trades and snapshots.
  - Invariants are checked after every event.
  - A randomized stress case never produces a crossed book or lost quantity.
  - The runbook covers setup, test, benchmark, profile, clean, reproduce and post-mortem.

## Next step

Continue with [M14 · Rust and modern C++ systems](m14-rust-and-modern-c-systems.md).
