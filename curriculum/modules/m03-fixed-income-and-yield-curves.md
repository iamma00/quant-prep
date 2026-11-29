# M03 · Fixed income and yield curves

**Stage:** Markets and instruments  
**Project:** P03 · Fixed-income curve bootstrapper and DV01-neutral butterfly  
**Prerequisites:** M02 · Mathematical finance and stochastic calculus  
**Topics:** 54 · **Invariants:** 5

## Why this module exists

Rates are the discount rate for every other asset. A trader who cannot build a curve, explain carry and roll, or hedge DV01 is guessing about the largest risk in the book.

## Topics

### Cash flows and yields

- Bond cash flows
- Yield to maturity
- Spot and forward rates
- Zero-coupon curves
- Discount factors

### Curve construction

- Swap curves
- Treasury curves
- Bootstrapping curves
- Yield-curve construction from cash, futures and swaps
- Interpolation: linear, log-linear and splines
- Curve smoothing and fitting diagnostics
- Negative-rate curve construction
- OIS discounting
- Multiple curves
- Collateral discounting
- Basis swaps

### Rates and financing

- Overnight rates
- SOFR
- EURIBOR
- TONAR
- SONIA
- Repo markets
- General collateral
- Haircuts
- Financing spreads

### Risk

- Duration
- Modified duration
- Effective duration
- Key-rate duration
- Convexity
- DV01
- Basis point value
- Yield-curve PCA

### Products and credit

- Inflation-linked bonds
- Breakeven inflation
- TIPS
- Mortgages
- Prepayment risk
- Mortgage-backed securities
- Credit spreads
- Spread duration
- Credit default swaps
- CDS indices
- Recovery
- Hazard rates
- Sovereign debt
- Auction and supply effects

### Strategies

- Carry and roll
- Liability-driven investment
- Curve steepeners and flatteners
- Butterfly trades
- Relative value
- Carry trades
- Negative convexity

## Invariants you must be able to state

1. Discount factors are positive, decreasing in maturity and equal to 1 at time zero.
2. Bootstrapped instruments reprice to their market quotes within the stated tolerance.
3. DV01 is additive only within the stated curve and bump convention.
4. A butterfly is DV01-neutral and curve-neutral at the chosen key rates.
5. Every curve states its collateral, day-count, calendar and interpolation assumptions.

## Build

Bootstrap a multi-curve discount set from deposits, futures and swaps; reprice the inputs; build a DV01-neutral butterfly and explain its carry.

## Financial interpretation

This is the language of funding, collateral and relative value. It is also the prerequisite for swap, swaption and credit work.

## Evidence

- Project: [P03 · Fixed-income curve bootstrapper and DV01-neutral butterfly](../projects/P03-fixed-income/README.md)
- Stack: Python, C++ optional
- Definition of done:
  - All input instruments reprice inside tolerance.
  - Curve is monotone in discount factors and free of negative forwards.
  - Butterfly is DV01-neutral at the chosen key rates.
  - Carry, roll and curve P&L are attributed separately.

## Next step

Continue with [M04 · FX and commodities](m04-fx-and-commodities.md).
