# M04 · FX and commodities

**Stage:** Markets and instruments  
**Project:** P04 · FX carry and cross-currency basis monitor  
**Prerequisites:** M02 · Mathematical finance and stochastic calculus, M03 · Fixed income and yield curves  
**Topics:** 32 · **Invariants:** 5

## Why this module exists

FX is a relative-price system with two funding legs; commodities are a storage, transport and convenience-yield system. Both punish people who import equity intuition unchanged.

## Topics

### FX instruments and parity

- Spot FX
- FX forwards
- FX swaps
- Cross-currency basis
- Covered and uncovered interest parity
- Triangular arbitrage
- Forward points
- FX intervention
- Currency peg and crisis mechanics

### FX risk and liquidity

- Carry and momentum
- Volatility surfaces
- Risk reversals
- Butterflies
- G10 vs emerging-market liquidity

### Commodity curves

- Commodity spot markets
- Futures curves
- Roll yield
- Cost of carry
- Convenience yield
- Contango
- Backwardation
- Calendar spreads
- Commodity seasonality
- Storage and transport constraints

### Energy and agriculture

- Crude refining spreads
- Crack spreads
- Spark spreads
- Crush spreads
- Weather and agricultural derivatives
- Energy market settlement
- Natural-gas and power granularity
- Commodity index rebalancing

## Invariants you must be able to state

1. A cross-currency basis is quoted with two currencies, two tenors and a collateral convention.
2. Covered interest parity is an arbitrage boundary, not a forecast.
3. A commodity futures curve is a storage and financing statement before it is a forecast.
4. Roll yield is separated from spot return and from collateral return.
5. Every EM trade states its convertibility, settlement and peg risk.

## Build

Build a carry-and-basis monitor for three currency pairs and two commodity curves; decompose returns into spot, carry, roll and basis.

## Financial interpretation

FX and commodities are where macro, funding and physical constraints meet. The same trade can be a carry trade, a basis trade or a storage trade.

## Evidence

- Project: [P04 · FX carry and cross-currency basis monitor](../projects/P04-fx-commodities/README.md)
- Stack: Python
- Definition of done:
  - Triangular arbitrage and covered parity are checked.
  - Carry, spot, roll and basis are separated.
  - Peg and convertibility risk are explicit fields.

## Next step

Continue with [M05 · Credit and counterparty risk](m05-credit-and-counterparty-risk.md).
