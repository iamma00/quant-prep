# M11 · Advanced order execution

**Stage:** Execution, protocols and production  
**Project:** P05 · Execution algorithms and cost decomposition  
**Prerequisites:** M01 · Discrete mathematics, algorithms and coding patterns, M10 · Exchange and protocol engineering  
**Topics:** 48 · **Invariants:** 5

## Why this module exists

Execution is where alpha meets impact. A strategy that looks profitable at the mid can lose money on arrival, spread, queue and opportunity cost.

## Topics

### Benchmarks and schedules

- VWAP
- TWAP
- POV
- Implementation shortfall
- Arrival price
- Schedule optimization
- Liquidation algorithms
- Urgency curves

### Order types and routing

- Dark pool interaction
- Repeated auction routing
- Conditional orders
- Iceberg orders
- Pegged orders
- Midpoint matching
- Limit-chasing
- Smart cancellation
- Opportunistic participation
- Trade-at rules
- Price-time versus pro-rata venues
- Queue-position value
- Cancel/replace priority

### Cost and impact

- Adverse-selection controls
- Market-impact estimates
- Alpha decay
- Forecast uncertainty
- Broker cost allocation
- Transaction-cost decomposition
- Slippage decomposition
- Timing alpha
- Implementation-alpha analysis
- Temporary versus permanent impact
- Realized implementation cost
- Planned versus actual participation

### Market structure

- NBBO and consolidated quotes
- Odd lots
- Retail price improvement
- Block trades
- Primary and off-exchange volume

### Constraints

- Participation-level constraints
- Queue-position estimation
- Market-depth conditioning
- Volatility and spread conditioning
- End-of-day and auction pressure
- Client mandate constraints
- Restricted securities
- Borrow availability
- Settlement constraints
- FX conversion for cross-border execution

## Invariants you must be able to state

1. Every execution report states the benchmark, the arrival price and the cost decomposition.
2. Planned participation and realized participation are reconciled.
3. Impact is separated into temporary and permanent components before it is used to size a strategy.
4. A schedule respects participation, liquidity and mandate constraints.
5. Queue position is an estimate with a confidence range, not a fact.

## Build

Build VWAP, POV and implementation-shortfall schedulers against a synthetic book; compare realized cost with the benchmark and decompose the slippage.

## Financial interpretation

Execution is the last mile of alpha. Most strategies die in the gap between signal price and realized fill.

## Evidence

- Project: [P05 · Execution algorithms and cost decomposition](../projects/P05-execution/README.md)
- Stack: Python, C++ optional
- Definition of done:
  - Planned and realized participation reconcile.
  - Implementation shortfall is decomposed and signed correctly.
  - Urgency and participation constraints are respected.

## Next step

Continue with [M12 · Researcher computing and data engineering](m12-researcher-computing-and-data-engineering.md).
