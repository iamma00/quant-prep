# M08 · Economics and market knowledge

**Stage:** Markets and instruments  
**Project:** P04 · FX carry and cross-currency basis monitor  
**Prerequisites:** M03 · Fixed income and yield curves, M04 · FX and commodities  
**Topics:** 47 · **Invariants:** 5

## Why this module exists

Macro releases, policy rules and positioning explain why the same technical signal works in one regime and fails in another. This is not forecasting; it is context for risk and regime awareness.

## Topics

### Activity, inflation and labour

- National accounts
- Gross domestic product
- Inflation indices
- Employment reports
- Purchasing managers' indexes
- Wage growth
- Labor participation
- Productivity
- ISM surveys

### Rates, policy and inflation

- Yield spreads
- Term premium
- Real rates
- Inflation expectations
- Central-bank reaction functions
- Taylor rules
- Phillips curves
- Fiscal and monetary policy
- Government budget constraints
- Debt sustainability

### External sector and currencies

- External balances
- Capital flows
- Reserve currencies
- Trade balances
- Currency crises
- Sovereign crises

### Cycles and crises

- Recession definitions
- Leading indicators
- Commodity cycles
- Supply shocks
- Demand shocks
- Bank-lending channels
- Credit cycles
- Liquidity cycles
- Balance-sheet recessions
- Banking crises
- Financial crises
- Business cycles

### Events, positioning and liquidity

- Event windows
- Announcement surprises
- Surprise versus consensus
- Revision effects
- Market positioning
- Crowding
- Sector rotation
- Liquidity premiums
- Risk-on and risk-off dynamics
- Volatility spillovers

## Invariants you must be able to state

1. A macro claim states the data vintage, release time and revision policy.
2. A surprise is measured against the consensus available before the release.
3. A regime label is defined ex ante and tested out of sample.
4. A positioning proxy states whether it is price, flow or survey based.
5. A crisis narrative is separated from the tradable signal.

## Build

Build a release-event study with point-in-time consensus, surprise buckets and an explicit no-look-ahead rule.

## Financial interpretation

Macro knowledge is a risk map, not a crystal ball. It tells you which exposures are correlated when liquidity disappears.

## Evidence

- Project: [P04 · FX carry and cross-currency basis monitor](../projects/P04-fx-commodities/README.md)
- Stack: Python
- Definition of done:
  - Triangular arbitrage and covered parity are checked.
  - Carry, spot, roll and basis are separated.
  - Peg and convertibility risk are explicit fields.

## Next step

Continue with [M09 · Legal, ethics and regulatory knowledge](m09-legal-ethics-and-regulatory-knowledge.md).
