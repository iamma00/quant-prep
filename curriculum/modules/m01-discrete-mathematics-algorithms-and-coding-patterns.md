# M01 · Discrete mathematics, algorithms and coding patterns

**Stage:** Foundations  
**Project:** P01 · Limit order book and matching engine  
**Prerequisites:** None  
**Topics:** 30 · **Invariants:** 5

## Why this module exists

Trading systems are graph, queue, scheduling and counting problems under latency and correctness constraints. The goal is not a list of puzzles; it is a small set of patterns with invariants you can prove, test and instrument.

## Topics

### Counting and recurrences

- Combinatorics
- Generating functions
- Recurrence relations

### Graphs and flows

- Graph theory
- Minimum spanning trees
- Shortest paths
- Maximum flow
- Bipartite matching

### Algorithm design

- Dynamic programming
- Greedy algorithms
- Randomized algorithms
- Approximation algorithms
- Online algorithms
- Parallel algorithms
- Scheduling theory
- Lower bounds
- Amortized complexity

### Data structures

- Union-find
- Segment trees
- Fenwick trees
- Tries
- Heaps
- LRU/LFU caches
- Convex hull

### Systems-aware algorithms

- Cache-aware algorithms
- Streaming algorithms
- Reservoir sampling
- Count-Min Sketch
- Heavy hitters
- Bloom filters

## Invariants you must be able to state

1. Every loop has a stated invariant that is true before, during and after the loop.
2. A greedy choice is paired with an exchange argument, not with intuition alone.
3. A data structure's complexity claim names the operation, the input model and the memory cost.
4. A streaming algorithm states its error bound, failure probability and space budget.
5. A cache policy states eviction order, concurrency model and what happens on a miss storm.

## Build

Implement the same order-book and matching semantics twice: a readable Python reference and a C++23 implementation with identical traces.

## Financial interpretation

Price-time priority, queue position, cancel/replace storms and heavy-hitter detection are algorithmic problems with money attached.

## Evidence

- Project: [P01 · Limit order book and matching engine](../projects/P01-order-book/README.md)
- Stack: Python 3.12+, C++23, CMake
- Definition of done:
  - Python and C++ replay the same JSONL cases to the same trades and snapshots.
  - Invariants are checked after every event.
  - A randomized stress case never produces a crossed book or lost quantity.
  - The runbook covers setup, test, benchmark, profile, clean, reproduce and post-mortem.
- Deep dive: [01-coding-patterns-and-invariants.md](../deep-dives/01-coding-patterns-and-invariants.md)

## Next step

Continue with [M02 · Mathematical finance and stochastic calculus](m02-mathematical-finance-and-stochastic-calculus.md).
