# M05 · Credit and counterparty risk

**Stage:** Markets and instruments  
**Project:** P08 · Counterparty exposure and CVA engine  
**Prerequisites:** M02 · Mathematical finance and stochastic calculus, M03 · Fixed income and yield curves  
**Topics:** 33 · **Invariants:** 5

## Why this module exists

Derivative P&L is only real if the counterparty survives. CVA, margin, netting and close-out are not back-office details; they change the price and the capital of every OTC trade.

## Topics

### Exposure and valuation adjustments

- Counterparty exposure
- Current exposure
- Potential future exposure
- Credit valuation adjustment
- Debit valuation adjustment
- Funding valuation adjustment
- Capital valuation adjustment
- Wrong-way risk
- Right-way risk

### Margins and clearing

- Bilateral margin
- Variation and initial margin
- Netting agreements
- ISDA structures
- Central clearing
- CCP substitution
- Haircuts
- Stress margins
- Default funds
- Recovery assumptions

### Networks and settlement

- Correlation between credit and market risk
- Cross-asset counterparty networks
- OTC settlement
- Delivery-versus-payment
- Failed trade processes
- Liquidation and close-out risk
- Collateral rehypothecation
- Central bank access

### Capital and liquidity

- Leverage limits
- Regulatory capital
- Basel-style risk-weighted concepts
- Leverage ratios
- Liquidity coverage
- Net stable funding

## Invariants you must be able to state

1. Exposure is measured under a stated netting set, collateral agreement and close-out convention.
2. CVA is computed from exposure paths and default probabilities, not from a single spread.
3. Initial margin is a stressed liquidation cost, not a haircut chosen for convenience.
4. Wrong-way risk is identified before the trade, not after the default.
5. Capital and funding adjustments are attributed separately from market risk.

## Build

Simulate exposure paths for a small OTC book; compute current exposure, PFE, a simplified CVA and the margin call sequence under stress.

## Financial interpretation

Counterparty risk is the price of trusting someone else's balance sheet. It belongs in pricing, limits and liquidity planning.

## Evidence

- Project: [P08 · Counterparty exposure and CVA engine](../projects/P08-counterparty/README.md)
- Stack: Python, C++ optional
- Definition of done:
  - Netting and collateral conventions are explicit.
  - Wrong-way risk is a named scenario.
  - CVA moves in the expected direction under spread and exposure shocks.

## Next step

Continue with [M06 · Derivative pricing and implementation](m06-derivative-pricing-and-implementation.md).
