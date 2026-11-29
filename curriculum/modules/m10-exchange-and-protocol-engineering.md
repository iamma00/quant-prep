# M10 · Exchange and protocol engineering

**Stage:** Execution, protocols and production  
**Project:** P07 · Market-data protocol and deterministic replay  
**Prerequisites:** M01 · Discrete mathematics, algorithms and coding patterns, M13 · Core developer and operating-system knowledge, M14 · Rust and modern C++ systems  
**Topics:** 62 · **Invariants:** 7

## Why this module exists

A trading system is a protocol implementation. Sequence gaps, timestamp drift, multicast loss and reconnect behaviour decide whether the strategy sees the market it thinks it sees.

## Topics

### FIX

- FIX protocol
- FIX sessions
- FIX message lifecycle
- FIX drop copy
- FIX retransmission
- FIX sequence numbers

### Binary and market-data protocols

- ITCH
- OUCH
- BOE
- FAST
- SBE
- FIXP
- Binary protocol framing
- Endianness
- Market-by-order versus market-by-price

### Timestamps and clocks

- Venue timestamps
- Host timestamps
- NIC timestamps
- PTP clocks
- Clock drift
- Timestamp normalization
- Time synchronization across venues
- Packet-loss impact on replay
- Deterministic replay from captured packets

### Sessions and recovery

- Sequence recovery
- Snapshot plus delta
- Out-of-order messages
- Gap detection
- Reconnect behavior
- Session-level heartbeat
- Application-level heartbeat
- Throttle limits
- Retransmission limits
- Broadcast recovery
- Audit replay

### Transport and kernel

- Backpressure
- Packet capture
- TCP and UDP trade-offs
- Multicast joins
- Multicast packet loss
- Kernel receive buffers
- Receive queue monitoring
- NIC RSS
- DMA
- Jumbo frames
- Atomic broadcast
- Direct market access

### Matching and resilience

- Post-trade clearing
- Matching-engine state
- Price-time priority
- Pro-rata allocation
- Order lifecycle state machine
- Cancel/replace semantics
- Self-trade prevention
- Queue position
- Market-event ordering
- Deterministic restart
- Hot-warm-cold redundancy
- Active-passive failover
- Split-brain control
- Consolidated feeds
- Venue certification test cases

## Invariants you must be able to state

1. Every message has a sequence number, a checksum or both, and a defined gap policy.
2. A snapshot plus delta reconstructs the same book as a full replay.
3. Every order state transition is driven by an exchange message, not a local guess.
4. A replay from captured packets reproduces the same book and the same fills.
5. A timestamp states its clock source, epoch and unit.
6. A reconnect either recovers every missed message or declares the gap and resynchronises.
7. A failover cannot produce two active writers for the same order state.

## Build

Implement a FIX-like session and an ITCH-like snapshot/delta feed; inject gaps, duplicates, reordering and clock skew, then replay deterministically.

## Financial interpretation

Microstructure alpha is only as good as the feed. A one-message gap can invert a signal or create a phantom fill.

## Evidence

- Project: [P07 · Market-data protocol and deterministic replay](../projects/P07-protocols/README.md)
- Stack: Rust, C++23
- Definition of done:
  - Snapshot plus delta reconstructs the book.
  - Injected gaps, duplicates and reordering are detected or repaired.
  - Replay is bit-for-bit deterministic across runs.
  - Failover cannot create two active writers.

## Next step

Continue with [M11 · Advanced order execution](m11-advanced-order-execution.md).
