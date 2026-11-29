# P03 · Fixed-income curve bootstrapper and DV01-neutral butterfly

A stdlib-only Python implementation of a par curve bootstrap, log-linear discount interpolation, repricing, DV01, key-rate risk, hedging, curvature scenarios and carry/roll-down.

The project teaches the order that matters: **cash flows → discount factors → curve → risk → trade**.

## What is implemented

| Module | Purpose |
|---|---|
| `fixedincome/instruments.py` | Deposit, par swap and fixed-coupon bond cash-flow schedules |
| `fixedincome/curve.py` | Bootstrap, interpolation, zero/forward rates, swap and bond pricing |
| `fixedincome/risk.py` | Parallel DV01, key-rate DV01, hedge ratio, butterfly, scenarios, carry/roll |
| `fixedincome/report.py` | Deterministic curve and risk report |
| `fixedincome/cli.py` | `report` and `curve` commands |

## Conventions

- Time is in years from the curve date.
- Rates are decimals (`0.04` = 4%), continuously compounded for discounting.
- Deposits use simple compounding: `DF = 1 / (1 + r·T)`.
- Swaps are par swaps with annual (or configured) fixed payments.
- Bonds pay `coupon / frequency` per period plus 100 at maturity.
- Interpolation is linear in log discount factors, so forward rates are piecewise constant.
- Beyond the last pillar, the final forward rate is held flat.
- No day-count, calendar, business-day or holiday adjustment. This is explicit so the mathematics is visible.

## Bootstrap

For a deposit:

```
DF(T) = 1 / (1 + r·T)
```

For a par swap with fixed rate `c`, accrual `α` and payment times `T_i`:

```
c · Σ α·DF(T_i) + DF(T_n) = 1
```

The final discount factor is solved by bisection under the curve's actual interpolation, because coupon dates between the last known pillar and the new maturity depend on the candidate factor. A closed-form formula that ignores interpolation would fail the reprice check. The solver stops at `1e-15` or 200 iterations.

Every input is repriced after construction. The bootstrap raises if the maximum absolute error exceeds `1e-7` bp.

## Risk

- `parallel_dv01(curve, instrument, basis_points=1)` — signed PV change for a +1 bp parallel zero-rate shift, central difference.
- `key_rate_dv01(curve, instrument, tenor)` — same with a triangular zero-rate bump at one pillar.
- `key_rate_profile(...)` — DV01 by pillar and share of absolute risk.
- `hedge_ratio(...)` — notional of a hedge that neutralises parallel DV01.
- `butterfly_curve(...)` — wings +bp, belly −2bp; a curvature scenario.
- `carry_and_roll_down(...)` — coupon income plus price change under an unchanged curve.
- `swap_carry(...)` — fixed minus floating accrual over a horizon, first-order.
- `duration(...)` — modified duration implied by DV01.

The triangular key-rate bumps form a partition of unity across the curve, so the sum of key-rate DV01s equals the parallel DV01 to numerical precision. The test suite asserts this.

## Quick start

```bash
cd curriculum/projects/P03-fixed-income
PYTHONPATH=python python -m fixedincome curve
PYTHONPATH=python python -m fixedincome report \
  --out reports/curve-report.md \
  --json reports/curve-report.json
```

Expected:

```
max_reprice_error_bps≈1e-12
```

The report contains the curve table, reprice table, 10y swap and 5y bond risk, key-rate profiles, hedge ratio, 2s10s30s butterfly P&L, parallel scenarios and carry/roll.

## Example

```python
from fixedincome import (
    Bond, Swap, bootstrap, par_swap_rate, sample_instruments,
    parallel_dv01, key_rate_profile, hedge_ratio,
)

result = bootstrap(sample_instruments())
curve = result.curve

swap10 = Swap(10.0, par_swap_rate(curve, 10.0, 1), 1)
print(parallel_dv01(curve, swap10, payer=True))
print(key_rate_profile(curve, swap10))
```

## Tests

```bash
cd ../../..
python -m unittest tests.test_p03_fixed_income -v
```

Coverage:

- bootstrap reprices every input inside tolerance;
- `DF(0) = 1`, discount factors strictly decreasing, positive forwards;
- log-linear interpolation identity at the midpoint;
- flat-forward extrapolation;
- par swap PV zero; par bond price 100;
- deposit bootstrap;
- DV01 signs and bump-size stability;
- key-rate sum equals parallel DV01;
- key-rate shares sum to one;
- hedge neutralises DV01;
- butterfly leaves neighbouring pillars alone;
- duration in a plausible range;
- carry/roll identity;
- report determinism.

## What this project does not do

- No multi-curve OIS discounting versus IBOR-style forwarding.
- No basis swaps, tenor basis or cross-currency basis.
- No inflation, prepayment, credit or collateral modelling.
- No repo, haircut or financing spread.
- No curve fit across noisy quotes; the inputs are treated as exact.
- No PCA or relative-value signal; the risk is descriptive.

These are deliberate boundaries, not claims of production readiness. P08 adds credit; the curriculum covers the rest.

## Exercises

1. Add a tenor basis curve and price a 10y swap off OIS discounting plus a 3m forward curve.
2. Replace bisection with a Newton solve using the analytic derivative of the par rate with respect to the final DF. Compare iterations.
3. Add bump-and-reprice convexity and a gamma report.
4. Build a DV01-neutral 2s10s30s butterfly and show the residual key-rate exposures.
5. Add a PCA of daily curve changes and decompose P&L into level, slope and curvature.
6. Add a simple Hull-White model and price a swaption; compare with the curve-implied forward.
7. Add day-count conventions and a business-day calendar; show the reprice impact.

## Read next

- M03 for the full fixed-income topic list.
- P02 for validation and cost discipline.
- P06 for swaptions and term-structure models.
- P08 for credit and counterparty risk.
