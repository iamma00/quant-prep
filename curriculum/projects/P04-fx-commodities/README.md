# P04 · FX carry and cross-currency basis monitor

A stdlib-only Python toolkit for FX forwards, covered interest parity, implied basis, hedged and unhedged carry, triangular checks and commodity cost-of-carry.

The project separates **identities** from **forecasts**. A forward is not a prediction; it is the price of funding two currencies. A commodity future is not a forecast; it is spot plus carry minus convenience.

## What is implemented

| Module | Purpose |
|---|---|
| `fxcm/fx.py` | CIP forward, implied basis, hedged carry, unhedged scenarios, triangular edge |
| `fxcm/commodities.py` | Fair futures, implied convenience, roll yield, hedge contracts |
| `fxcm/report.py` | Deterministic FX and commodity report |
| `fxcm/cli.py` | `report` and `cip` commands |

## Conventions

Continuous compounding, time in years.

```
F = S · exp((r_domestic − (r_foreign + basis)) · T)
```

`basis` is a spread added to the foreign rate, in basis points for the API. A positive basis makes the foreign currency more expensive to fund through FX swaps and reduces the hedged return of a long-foreign position. Market quote conventions differ by pair; the formula is the contract.

Hedged carry on one unit of domestic capital:

```
buy foreign spot, invest at r_foreign, sell forward:
return = (F / S) · exp(r_foreign · T) − exp(r_domestic · T)
```

Under CIP with zero basis, this is zero. With a positive basis, it is negative. With a negative basis, it is positive. The sign convention is explicit and tested.

Commodity cost-of-carry:

```
F = S · exp((r + storage − convenience) · T)
```

Roll yield for a long position moving from front to back:

```
roll = (front − back) / back
```

Backwardation (`front > back`) gives a positive roll for the long. Contango gives a negative roll.

## Quick start

```bash
cd curriculum/projects/P04-fx-commodities
PYTHONPATH=python python -m fxcm cip
PYTHONPATH=python python -m fxcm report \
  --out reports/fx-report.md \
  --json reports/fx-report.json
```

Expected:

```
eur_basis_bp≈+21.8
```

## Example

```python
from fxcm import fx_forward, implied_basis_bp, hedged_carry, triangular_edge

quote = fx_forward(1.0850, 0.045, 0.030, 1.0)
print(quote.forward, quote.points)

basis = implied_basis_bp(1.0850, 1.0990, 0.045, 0.030, 1.0)
print(basis, hedged_carry(1.0850, 0.045, 0.030, 1.0, basis_bp=basis))

edge = triangular_edge(1.0850, 150.00, 162.90, cost_bp=2.0)
print(edge.implied_cross, edge.edge_bp, edge.action)
```

## Report contents

- CIP table for EUR/USD, USD/JPY, USD/BRL and USD/CHF.
- Implied EUR basis from a market forward.
- Hedged carry with and without basis.
- Unhedged BRL carry under −30% to +10% spot moves.
- Triangular EUR/JPY check with costs.
- Gold and crude oil fair futures, implied convenience, roll yield and structure.
- Gold hedge contract count.
- Limitations: no stochastic process, no bid/offer, no funding spread, no convertibility.

## Tests

```bash
cd ../../..
python -m unittest tests.test_p04_fx_commodities -v
```

Coverage:

- CIP formula and forward points sign;
- implied basis roundtrip;
- zero hedged carry under CIP;
- positive basis reduces hedged return, negative raises it;
- basis cost identity;
- unhedged carry monotonicity;
- triangular rich/cheap detection and cost threshold;
- commodity fair value, backwardation/contango, implied convenience roundtrip;
- roll yield sign and annualisation;
- hedge ratio;
- report determinism.

## What this project does not do

- No FX volatility surface, risk reversals or butterflies (M04/M06).
- No stochastic spot or jump process; this is not a forecasting model.
- No bid/offer, financing spread, credit charge or capital cost.
- No settlement, holiday or day-count convention.
- No capital controls or convertibility limits.
- No storage optionality, physical delivery or seasonal model.
- No crack, spark or crush spread model; the curriculum covers them, the code does not yet.

## Exercises

1. Add a forward curve across tenors and a basis term structure.
2. Add a carry-to-volatility ratio using an implied vol input; show how the ranking changes.
3. Add a pegged-currency scenario with a devaluation jump and a convertibility freeze.
4. Add a crack spread (crude, gasoline, heating oil) and a spark spread (gas, power).
5. Add seasonality to the natural-gas curve and a storage optimisation.
6. Add a triangular arbitrage simulator with latency and partial fills.

## Read next

- M04 for the full FX and commodity topic list.
- M08 for the macro and policy context.
- P06 for FX options and volatility surfaces.
- P08 for counterparty exposure on FX forwards.
