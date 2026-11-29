# P05 · Execution algorithms and implementation shortfall

A stdlib-only toolkit that schedules a parent order and decomposes the cost of executing it.

The project exists to make one point precise: **execution cost is not a number, it is a decomposition with a sign and a benchmark.** A schedule that looks cheap on spread can be expensive in delay; a schedule that completes every share can be expensive in impact.

## What is implemented

| Module | Purpose |
|---|---|
| `execution/schedules.py` | TWAP, VWAP, POV, Almgren-Chriss; quantity invariants |
| `execution/simulator.py` | Deterministic fill simulator; delay/execution/opportunity/fee decomposition; cost and capacity curves |
| `execution/report.py` | Reproducible Markdown and JSON report |
| `execution/cli.py` | `report`, `schedules`, `capacity` commands |

## Schedule invariants

Every schedule satisfies:

- Slice quantities are non-negative.
- Quantity sums to at most the target; any remainder is `unfilled`, never silently dropped.
- Slice time fractions are strictly increasing.
- A schedule with zero target, zero slices or negative volume is rejected.

POV is the interesting case: it allocates `participation × interval volume` per interval and **stops when the target is met**. If total market volume is too low, the order does not complete, and the unfilled remainder is explicit.

## Almgren-Chriss

Under linear temporary impact, the remaining position follows

```
X(t) = Q · sinh(κ(T − t)) / sinh(κT),    κ = sqrt(λσ² / η)
```

where `λ` is risk aversion, `σ` volatility and `η` the temporary-impact coefficient. Higher risk aversion front-loads the schedule; as `λ → 0` the path converges to TWAP. The implementation ignores permanent impact and constraints, so it is a baseline, not a production scheduler.

## Cost decomposition

With `side = +1` for a buy and `−1` for a sell, and all quantities signed as cost:

```
delay       = side · (first_fill_price − arrival) · target
execution   = side · Σ(fill_price − first_fill_price) · fill_qty
opportunity = side · (final_price − first_fill_price) · unfilled_qty
fees        = fee_bps / 10_000 · Σ fill_price · fill_qty
total       = delay + execution + opportunity + fees
```

The identity is exact and tested. Positive means cost; negative means a gain relative to the benchmark. Selling slowly into a rising market has a negative execution cost — that is a real gain, not a bug.

The fill model is deliberately transparent:

```
impact_bps = impact_coefficient · sqrt(participation) · volatility_bps
fill_price = mid ± (half_spread + impact)
```

It is a sensitivity model. Calibrate the coefficients from execution data before using it for allocation.

## Quick start

```bash
cd curriculum/projects/P05-execution
PYTHONPATH=python python -m execution report \
  --out reports/execution-report.md \
  --json reports/execution-report.json
```

Expected headline:

```
best=Almgren-Chriss total_bps=+43.44
```

## Example

```python
from execution import simulate, twap_schedule

schedule = twap_schedule(1_000_000, 20)
result = simulate(
    schedule,
    side="buy",
    arrival_price=100.0,
    price_path=[100.0 + 0.05 * i for i in range(20)],
    interval_volume=[500_000.0] * 20,
)
print(result.total_bps)
print(result.components)
```

## Report contents

- A deterministic intraday mid path with drift and a smooth wiggle.
- TWAP, VWAP, POV 10% and Almgren-Chriss on the same path.
- Full cost decomposition per schedule.
- A capacity curve from 1% to 50% participation.
- Explicit limitations.

The target is 12% of daily volume, so POV 10% cannot complete. That is intentional: it makes opportunity cost visible instead of identically zero.

## Tests

```bash
cd ../../..
python -m unittest discover -s tests -p "test_p05_*.py" -v
```

Coverage: schedule sums and caps, invalid inputs, POV unfilled remainder, Almgren-Chriss front-loading and TWAP limit, buy/sell cost signs, decomposition identity, zero-cost baseline, opportunity cost, participation guard, cost monotonicity, report determinism.

## What this project does not do

- No real order book, queue position or limit fills; every child is a market order.
- No intraday volume forecast error, auction, dark pool or midpoint matching.
- No permanent impact, cross-asset impact or alpha-decay model.
- No latency, cancellation, adverse selection or information leakage.
- No calibrated impact coefficients.

These are deliberate boundaries. P05 teaches the accounting identity and the trade-off; P07 and P10 add the production machinery.

## Exercises

1. Add a limit-order child that fills only if the mid crosses; measure the fill-rate versus cost trade-off.
2. Add permanent impact and show how it changes the optimal schedule.
3. Calibrate the impact coefficient from a synthetic fill log and compare with the assumed value.
4. Add an alpha-decay term and derive the cost-optimal schedule with a time-varying urgency.
5. Add a VWAP benchmark and compute the tracking error of each schedule.
6. Add a bootstrap over volume profiles and report a distribution of cost, not a point estimate.
7. Add a child-order state machine with partial fills, cancels and rejects, reusing P01's lifecycle.

## Read next

- M11 for the full execution topic list.
- P01 for the order-book mechanics behind the fills.
- P02 for cost and capacity validation.
- P07 for deterministic replay of the execution path.
