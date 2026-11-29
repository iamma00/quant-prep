# P02 · Research validation harness

A stdlib-only Python library for the questions that decide whether a backtest is evidence:

- How many things were tried?
- Are the validation splits causal?
- Does the Sharpe survive the search?
- Does the edge survive costs and capacity?
- Is the negative result recorded?

The demonstration is deliberately adversarial: it searches 200 zero-signal strategies, selects the best in-sample Sharpe, and then rejects it. That is the expected result.

## What is implemented

| Module | Purpose |
|---|---|
| `validation/splits.py` | Purged, embargoed walk-forward folds; leakage assertions |
| `validation/multiple_testing.py` | Bonferroni, Holm, Benjamini-Hochberg |
| `validation/sharpe.py` | Annualised Sharpe, probabilistic Sharpe, deflated Sharpe, minimum track record |
| `validation/costs.py` | Net returns, break-even cost, cost and capacity sensitivity |
| `validation/evidence.py` | Hashed, append-only negative-result log |
| `validation/report.py` | Deterministic Markdown and JSON report |
| `validation/cli.py` | `report` and `evidence` commands |

## Quick start

```bash
cd curriculum/projects/P02-validation
PYTHONPATH=python python -m validation report \
  --trials 200 --observations 1000 --seed 12345 \
  --out reports/validation-report.md \
  --json reports/validation-report.json
```

Expected headline:

```
decision=reject deflated_psr≈0.68
```

The exact number depends on the seed. The probabilistic Sharpe is high (the selected trial is different from zero); the deflated Sharpe is not (it accounts for 200 trials).

## Splits

```python
from validation import purged_walk_forward, assert_no_leakage

folds = purged_walk_forward(
    1000,
    train_size=252,
    test_size=63,
    purge=5,
    embargo=5,
    test_step=63,
)
assert_no_leakage(folds, purge=5, embargo=5)
```

Rules:

- Training indices are strictly before the test block.
- A purge gap of at least the label horizon separates training from testing.
- The embargo removes observations after each test block from later training windows.
- Test blocks are contiguous. `test_step` may leave gaps between blocks.
- Random K-fold is not provided. If a diagnostic needs it, label it non-causal.

## Multiple testing

```python
from validation import all_corrections

for result in all_corrections([0.001, 0.008, 0.02, 0.04], alpha=0.05):
    print(result.method, result.rejected_count, result.threshold)
```

- **Bonferroni** controls the family-wise error rate under any dependence.
- **Holm** controls the family-wise error rate and is uniformly more powerful than Bonferroni.
- **Benjamini-Hochberg** controls the false-discovery rate under independence or positive dependence.

Adjusted p-values preserve input order.

## Sharpe definitions

- `sharpe_ratio(returns)` returns an **annualised** ratio using `periods_per_year` (default 252).
- `periodic_sharpe(returns)` returns the non-annualised ratio.
- `probabilistic_sharpe_ratio(sr, n_obs, ...)` expects a **periodic** Sharpe and returns the probability that the true Sharpe exceeds a benchmark. It adjusts for skew and kurtosis.
- `deflated_sharpe_ratio(sr, n_obs, trials, trial_sharpes=...)` subtracts the expected maximum Sharpe from a search of `trials` strategies.
- `min_track_record_length(...)` returns the observations needed to reject a benchmark at a confidence level.

The deflated result is the number that belongs in a research memo. The probabilistic result alone is not enough after a search.

## Costs and capacity

```python
from validation import cost_sensitivity, capacity_scenarios, break_even_cost_bps

rows = cost_sensitivity(gross_returns, turnover, [0, 1, 2, 5, 10])
be = break_even_cost_bps(gross_returns, turnover)
scenarios = capacity_scenarios(gross_returns, turnover, [10, 100, 500, 1000])
```

The cost model is explicit and linear:

```
net_return_t = gross_return_t - turnover_t * cost_bps / 10_000
```

Capacity adds a linear impact term per million of AUM. It is a sensitivity tool, not a market-impact model. Estimate the parameters from execution data before using it for allocation.

## Evidence log

The log is JSON Lines. Required fields:

```
id, date, owner, title, claim, data_snapshot, code_revision, method,
result, decision, reason
```

Optional: `tags`, `links`, `metrics`, `hash`.

```python
from validation import EvidenceEntry, NegativeResultLog

log = NegativeResultLog("evidence/negative-results.jsonl")
log.append(EvidenceEntry(
    id="neg-001",
    date="2026-11-26",
    owner="research",
    title="Momentum variant failed after costs",
    claim="A 20-day momentum variant has a positive net Sharpe.",
    data_snapshot="prices-2026-11-24",
    code_revision="abc1234",
    method="Purged walk-forward, 5-day purge, 10 bps cost",
    result="Net Sharpe 0.12, interval crosses zero",
    decision="reject",
    reason="No out-of-sample evidence after costs",
))
assert log.validate() == []
```

Every entry has a SHA-256 over its canonical JSON. Tampering is visible. A missing snapshot or code revision is a validation error, not a formatting nuisance.

## Report contents

The generated report includes:

- claim, design, trial count, observation count;
- walk-forward fold table with purge and embargo;
- probabilistic and deflated Sharpe;
- cost sensitivity table;
- capacity sensitivity table;
- multiple-testing illustration;
- break-even cost;
- decision and reproduction command.

## Tests

```bash
cd ../../..
python -m unittest tests.test_p02_validation -v
```

The suite covers split leakage, embargo, corrections, Sharpe monotonicity, cost/capacity direction, evidence hashing and tampering, and report determinism.

## What this library does not do

- No data loading, feature engineering or model fitting.
- No bootstrapped confidence intervals for arbitrary statistics.
- No full White reality-check or Hansen SPA test.
- No transaction-cost model estimated from fills; the cost input must come from elsewhere.
- No portfolio construction, risk model or execution simulator.
- No substitute for a pre-registered hypothesis and an independent review.

## Exercises

1. Add a stationary bootstrap for the Sharpe difference between two strategies.
2. Add White's reality check or Hansen's SPA test and compare with the deflated Sharpe.
3. Estimate purge from the actual label horizon and feature look-back, not a round number.
4. Add a `trial_sharpes` histogram to the report.
5. Extend the evidence log with a review signature and a supersedes link.
6. Add a cost model with a square-root impact term and calibrate it from P05.

## Read next

- The validation gate deep dive.
- P05 for execution cost and capacity data.
- P09 for the ML pipeline that must pass this gate.
