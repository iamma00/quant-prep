# Coding patterns with invariants

Interview practice usually presents coding as a list of isolated puzzles. Production trading systems reward something narrower and more valuable: a small set of patterns whose invariants you can state, test and instrument under concurrency, failure and replay.

This deep dive is the reference for M01 and for the coding sections of M13 and M14. Every pattern has four parts:

1. **Invariant** — the property that must hold after every operation.
2. **Failure mode** — the way a plausible implementation breaks it.
3. **Test** — the smallest test that would have caught the failure.
4. **Trading use** — where the pattern appears in a real system.

Use the pattern, not the puzzle. If a problem does not reduce to one of these, write down its invariant first.

## 1. Bounded queue / ring buffer

**Invariant.** `0 <= head, tail < capacity`; the number of readable elements equals `(tail - head + capacity) % capacity`; a producer never overwrites an unread element without an explicit overwrite policy.

**Failure mode.** Using `head == tail` for both empty and full, then treating one as the other. Another: publishing `tail` before writing the slot, so a consumer reads stale memory.

**Test.** Single producer and consumer, capacity 2, interleave writes and reads, assert FIFO order and that a full queue rejects rather than corrupts. Under TSan, assert no data race on the slot.

**Trading use.** Market-data ingestion, order-gateway queues, logging, metrics export. The lock-free single-producer/single-consumer ring is the canonical low-latency structure.

## 2. LRU cache

**Invariant.** Every key in the hash map appears exactly once in the intrusive list; list order is recency order; `size <= capacity` after every operation.

**Failure mode.** Updating the map without unlinking the old list node, or evicting the tail without erasing the map entry. The two structures silently diverge and the cache grows without bound.

**Test.** Insert `capacity + 1` keys, assert the least-recently used key is gone, then touch a key and assert it survives the next eviction. Randomised operations with a reference `OrderedDict` are better than hand-picked cases.

**Trading use.** Reference-data caches, instrument lookup, session state, memoised curve prices.

## 3. Union-find (disjoint sets)

**Invariant.** `find(x) == find(y)` iff `x` and `y` are in the same set; the parent graph is a forest; path compression never changes the root identity.

**Failure mode.** Union by rank without updating the root's size, or path compression during an iteration that assumes stable parents.

**Test.** Random unions and finds against a naive set-of-sets reference. Check that the number of components decreases by exactly one per successful union.

**Trading use.** Corporate-action identity mapping, clearing-member netting groups, connected-component analysis of counterparty networks, clustering.

## 4. Segment tree / Fenwick tree

**Invariant.** Each node stores the associative aggregate of its range; `query(l, r)` combines exactly the nodes covering `[l, r)`; point updates touch only the path to the root.

**Failure mode.** Mixing inclusive and exclusive bounds; building a Fenwick tree with `i += i & -i` but querying with `i -= i & -i` on the wrong index; non-invertible aggregates used with a prefix-difference query.

**Test.** Random point updates and range queries against an O(n) reference, including empty ranges and the full range. For Fenwick, test every index boundary.

**Trading use.** Rolling volume, P&L histograms, order-book depth aggregation, variance swaps on tick data, risk limits by bucket.

## 5. Heap / top-k / order statistics

**Invariant.** A min-heap's parent is no greater than its children; a top-k structure contains exactly the `k` largest (or smallest) elements seen; the heap size never exceeds the bound.

**Failure mode.** Using a max-heap for a k-largest problem and evicting the wrong element; forgetting to deduplicate keys; allowing the heap to grow to O(n) in a latency-sensitive path.

**Test.** Stream random values, compare the top-k set with a sorted reference after every insert; test `k = 1`, `k = n`, and duplicate values.

**Trading use.** Best bid/offer ladders, top-of-book caches, largest-exposure reports, latency percentile sketches (with a bounded heap), scheduler priority queues.

## 6. Reservoir sampling

**Invariant.** After `n` items, every item has probability `k / n` of being in the sample of size `k`; the sample size is exactly `min(k, n)`.

**Failure mode.** Using `rand() % n` with a biased or low-entropy generator; materialising the stream; reseeding per item.

**Test.** Run 100,000 trials on a small stream and check inclusion frequencies within a statistical tolerance; verify determinism under a fixed seed.

**Trading use.** Sampling ticks for debugging without bias, auditing a random subset of orders, building retention samples from a firehose.

## 7. Count-Min Sketch and heavy hitters

**Invariant.** The estimated count is never below the true count (with non-negative updates); the error is bounded by `epsilon * N` with probability `1 - delta`; the width and depth match the configured error.

**Failure mode.** Using signed updates without a conservative-update rule; hashing with a weak or non-independent family; treating the estimate as exact.

**Test.** Compare estimates with exact counts on a known stream; assert the no-underestimate property; measure the empirical error distribution.

**Trading use.** Heavy-hitter detection in order flow, per-client message rates, symbol-frequency monitoring, cache admission.

## 8. Bloom filter

**Invariant.** No false negatives for inserted items; the false-positive rate is approximately `(1 - e^(-kn/m))^k`; the bit array is never cleared implicitly.

**Failure mode.** Using the filter as an authority (treating "maybe" as "yes"), or sizing it for the wrong cardinality so the false-positive rate collapses.

**Test.** Insert a known set, query all inserted items (must be true), then query a disjoint set and compare the observed false-positive rate with the formula.

**Trading use.** Avoiding disk lookups for known order IDs, duplicate-message suppression, pre-filtering symbol universes. Never use it to authorise a trade.

## 9. Consistent hashing / rendezvous hashing

**Invariant.** Adding or removing one node remaps only `~1/N` of keys; every key maps to exactly one live node; the mapping is deterministic given the node set.

**Failure mode.** Hashing `key % N` and calling it consistent; failing to handle node-set changes during a rebalance; two clients disagreeing on the node set.

**Test.** Add and remove nodes, measure the fraction of keys remapped; assert determinism across insertion orders for rendezvous hashing.

**Trading use.** Sharding instruments across gateways, assigning symbols to research workers, partitioning a replay across cores.

## 10. Token bucket / rate limiter

**Invariant.** The number of admitted operations in any interval never exceeds the configured rate plus burst; tokens are non-negative; time is monotonic.

**Failure mode.** Using wall-clock time that can jump backwards; refilling with floating-point drift; allowing a burst to exceed the exchange throttle.

**Test.** Simulate a monotonic clock, admit a burst, then assert the long-run rate converges to the configured rate; test clock jumps explicitly.

**Trading use.** Exchange message throttles, order-entry rate limits, API quotas, log-volume control.

## 11. State machine with an explicit transition table

**Invariant.** Every state has a defined set of legal events; an illegal event leaves state unchanged and returns a typed error; terminal states have no outgoing transitions.

**Failure mode.** A chain of `if` statements that permits impossible transitions (filled → pending, cancelled → acknowledged); retries that replay a non-idempotent transition.

**Test.** Enumerate every `(state, event)` pair and assert the table's result or rejection. Property-test random event sequences and assert the state is always in the declared set.

**Trading use.** Order lifecycle (`pending_new → new → partially_filled → filled/cancelled/rejected`), FIX session state, clearing and settlement, incident command.

## 12. Idempotent command handler

**Invariant.** Applying the same command with the same idempotency key more than once has the same effect as applying it once; the key is stored with the result.

**Failure mode.** Retrying after a timeout without checking whether the first attempt committed; using a client-generated key that changes on retry; storing the key after the side effect instead of atomically with it.

**Test.** Send the same command twice, including a crash between the side effect and the acknowledgement, and assert one effect and the same response.

**Trading use.** Order submission, cancels, transfers, post-trade allocations, update application.

## 13. Snapshot plus delta with sequence numbers

**Invariant.** Applying deltas in sequence to a snapshot reproduces the live state; a gap is detected before the state is used; replay from any snapshot plus the retained delta log is deterministic.

**Failure mode.** Applying a delta out of order; using a snapshot older than the retained log; resetting the sequence on reconnect without a new snapshot.

**Test.** Build a random event stream, take snapshots at arbitrary points, inject duplicates, gaps and reordering, and assert detection and recovery. Compare the reconstructed state with the direct application byte-for-byte.

**Trading use.** Market-data feeds, order-book replication, configuration management, event-sourced P&L, update bundles.

## 14. Backpressure with bounded queues

**Invariant.** When a downstream stage is slow, the system either blocks, drops with a counted policy, or sheds load; memory does not grow without bound; the chosen policy is visible in metrics.

**Failure mode.** An unbounded queue that hides a slow consumer until the process is killed; dropping messages silently; blocking the market-data thread on a logging call.

**Test.** Inject a slow consumer, assert queue depth is bounded, and assert the drop/block counter matches the number of affected messages.

**Trading use.** Feed handlers, strategy-to-order-gateway paths, logging, metrics, replay.

## 15. Deterministic scheduler / timer wheel

**Invariant.** A timer fires at or after its deadline, never before; cancelled timers do not fire; the ordering of equal deadlines is deterministic.

**Failure mode.** Using wall-clock time for deadlines; firing early because of a rounding error; cancelling by value and removing the wrong entry.

**Test.** A fake clock advances in irregular steps, including backwards jumps; assert exact firing order and that cancelled timers never fire.

**Trading use.** TWAP/VWAP slices, auction timers, heartbeat timeouts, retry backoff, strategy cool-downs.

## 16. Append-only log with checksums

**Invariant.** A record is visible only after its length and checksum are durable; replay stops at the first corrupt record and reports the offset; the log is never modified in place.

**Failure mode.** Writing the payload before the header; treating a short read as a valid record; silently skipping corruption.

**Test.** Truncate a log at every byte offset and assert the recovery result is either the last complete record or a precise error. Flip one bit and assert detection.

**Trading use.** Order and fill logs, audit trails, event sourcing, replay, post-mortem evidence.

## 17. Two-phase commit / prepare-commit

**Invariant.** A transaction is either committed by all participants or by none; a participant can recover its decision after a crash; the coordinator's decision is durable before it is sent.

**Failure mode.** Committing locally before the coordinator's decision is durable; retrying a prepare without idempotency; a participant that forgets its vote.

**Test.** Inject a crash at each step (before prepare, after prepare, after commit decision, after local commit) and assert the recovered state is consistent.

**Trading use.** Cross-venue orders, clearing, allocations, ledger transfers.

## 18. Two-key / four-eyes control

**Invariant.** A sensitive action requires two distinct authenticated principals; the same principal cannot satisfy both approvals; the approval is bound to the exact action payload.

**Failure mode.** Comparing display names instead of identity; allowing the requester to approve their own request; approving a hash that does not cover all fields.

**Test.** Attempt self-approval, replay an approval with a modified payload, and approve with an expired credential; all must fail.

**Trading use.** Kill switch, large orders, limit changes, model deployment, payment release.

## 19. Circuit breaker

**Invariant.** After a configured number of failures, the breaker opens for a cool-down; while open, calls fail fast; half-open admits a bounded probe; a successful probe closes it.

**Failure mode.** Counting failures per call rather than per dependency; resetting the counter on every success so a flapping dependency never trips; opening without a metric.

**Test.** A fake dependency fails `N` times, then succeeds; assert the state sequence and the number of calls actually made.

**Trading use.** Venue gateways, market-data connections, reference-data services, external risk checks.

## 20. Bulkhead / resource isolation

**Invariant.** A failure in one pool cannot exhaust the resources of another; each pool has its own queue, thread or connection budget; saturation is measured per pool.

**Failure mode.** One shared thread pool for market data, orders and logging; one slow venue starving all others.

**Test.** Saturate one pool and assert the latency and error rate of the others stay within budget.

**Trading use.** Per-venue gateways, per-strategy risk, per-tenant research jobs.

## 21. Golden-master / approval test

**Invariant.** A deterministic input produces a byte-identical output; an intentional change updates the golden file in the same commit as the code and the explanation.

**Failure mode.** Regenerating golden files automatically in CI so a regression becomes the new truth; timestamping outputs so they are never identical.

**Test.** Run the same tape twice and compare hashes; run on two platforms and compare canonical output.

**Trading use.** Matching-engine replay, pricing, curve construction, fee calculation, report generation.

## 22. Property-based invariant test

**Invariant.** For all generated inputs in the domain, the invariant holds; the generator covers boundary cases and adversarial shapes; a failure is shrunk to a minimal example.

**Failure mode.** Testing only hand-picked examples; a generator that never produces duplicates, empty sets or crossing prices; a flaky random seed.

**Test.** Generate 10,000 random books, apply random events, and assert conservation, no crossed book and priority. Shrink any failure.

**Trading use.** Order book, risk engine, P&L attribution, curve bootstrapper, protocol parser.

## How to use this in an interview

When you get a coding problem, say the pattern and the invariant before writing code:

> "This is a bounded FIFO with one producer and one consumer. The invariant is that `tail` is published only after the slot is written, and the queue never overwrites unread data. I'll test FIFO order, full/empty boundaries, and a single-producer/single-consumer race under TSan."

Then implement the smallest correct version, test the invariant, and only then optimise. The interviewer learns more from a correct invariant than from a clever data structure.

## Mapping to the projects

| Pattern | Project | Where |
|---|---|---|
| Price-time priority, quantity conservation | P01 | `orderbook/engine.py`, `cpp/src/engine.cpp` |
| Snapshot plus delta, checksum replay | P01 | tape replay, FNV-1a checksum |
| Purged walk-forward, multiple testing | P02 | `validation/splits.py`, `multiple_testing.py` |
| Curve bootstrap, key-rate partition of unity | P03 | `fixedincome/curve.py`, `risk.py` |
| Triangular arbitrage, cost-aware edge | P04 | `fxcm/fx.py` |
| TWAP/VWAP/POV, implementation shortfall | P05 | `execution/` |
| PDE/Monte Carlo convergence | P06 | `pricing/` |
| FIX session, gap recovery | P07 | planned |
| Exposure simulation, margin sequence | P08 | planned |
| Purged ML, drift monitor | P09 | planned |
| Kill switch, failover, post-mortem | P10 | planned |

## Exercises

1. Implement a single-producer/single-consumer ring buffer in C++23 with `std::atomic` and a release/acquire pair. Prove the memory ordering with a litmus test or TSan.
2. Add an idempotency key to the P01 `add` command. Replay a tape with a duplicated submission and show one effect.
3. Replace P01's ordered price list with a Fenwick tree over a bounded tick range. Keep the replay output identical.
4. Write a property test that generates random modifies and asserts that a same-price decrease keeps priority and a price change loses it.
5. Build a token bucket that survives a wall-clock jump backwards. Test it with a fake clock.
6. Take the P02 evidence log and make append idempotent under a crash between the file write and the fsync. Explain the remaining failure window.

## Further reading

- M01 module page for the full topic list and invariants.
- M13 for memory, I/O, allocators, CPU topology and measurement.
- M14 for Rust and C++23 mechanics.
- P01 and P02 source and runbooks for worked examples.
