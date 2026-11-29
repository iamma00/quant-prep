# P09 · Causal and robust ML research pipeline

**Status: planned.** This is the project brief and the acceptance contract.

Machine learning belongs in this curriculum only after the validation gate. P09 is the pipeline that must pass it: a time-series model with purged walk-forward validation, a simple baseline, drift monitoring, a causal check and a model card.

## Why this project

M07 covers machine learning for markets, the validation gate covers search and leakage, and M12 covers research computing. P09 is the applied test:

- No feature uses information that was unavailable at the decision time.
- A simple baseline is reported on the same folds.
- The model survives deflation and cost stress, or it is rejected.
- Drift and decay have an action threshold.
- The model card states failure modes and a review date.

## Scope

| Component | Requirement |
|---|---|
| Data snapshot | Immutable, hashed, point-in-time |
| Feature pipeline | Lagged, causality-audited, no full-sample statistics |
| Labels | Horizon-aware, purged from training |
| Validation | Purged walk-forward with embargo, nested tuning |
| Baseline | Linear model or momentum on the same folds |
| Model | Gradient boosting or regularised regression (stdlib approximation acceptable) |
| Evaluation | Net Sharpe, deflated Sharpe, turnover, capacity, drawdown |
| Monitoring | Feature drift, prediction drift, performance decay |
| Model card | Purpose, data, features, limits, failure modes, review date |

## Proposed layout

```
P09-ml/
  python/mlpipe/
    data.py               snapshot loading and hashing
    features.py           lagged features and causality checks
    labels.py             forward returns and horizon
    validation.py         reuses P02 splits and deflation
    model.py              baseline and main model
    evaluate.py           net performance and cost stress
    drift.py              PSI, KS and performance monitors
    card.py               model card generator
    report.py
    cli.py
```

## Causality rules

For a decision at time `t`:

- A feature may use data with timestamp `<= t` only.
- A label spanning `[t, t + h]` must be purged from any training sample whose decision time is within `h` of the test block.
- Normalisation, imputation and target encoding are fit inside each training fold, never on the full sample.
- The universe is point-in-time; no survivorship.
- The timestamp is the availability time, not the event time.

The pipeline should contain an automated check that shifts every feature by one extra bar and confirms the result does not improve. A feature that improves when lagged further is suspect.

## Baseline discipline

Every model is compared with:

1. A constant or buy-and-hold baseline.
2. A simple momentum or carry signal.
3. A linear model on the same features.

If the complex model cannot beat the baseline after costs and deflation, it is rejected. The baseline is not a formality; it is the hypothesis the model must beat.

## Drift and decay

- **Feature drift:** population stability index or a two-sample test against the training window.
- **Prediction drift:** distribution of scores versus the training distribution.
- **Performance decay:** rolling net Sharpe and hit rate against the validation distribution.
- **Action threshold:** a pre-registered level at which the model is halved, parked or retrained.

Monitoring without an action is decoration.

## Model card

Required fields:

```
purpose, owner, version, date
data snapshot and hash
universe and period
features and their availability
label and horizon
validation design and trial count
performance (gross, net, deflated)
cost and capacity assumptions
known failure modes
drift monitors and thresholds
review date and kill criteria
```

## Quick start (target)

```bash
cd curriculum/projects/P09-ml
PYTHONPATH=python python -m mlpipe report \
  --snapshot data/snapshot-2026-11.json \
  --out reports/ml-report.md \
  --json reports/ml-report.json
```

## Tests (target)

- Feature causality: shifting a feature forward never uses future data.
- Label purge: no training label overlaps a test block.
- Fold leakage assertions from P02 pass.
- Baseline and model use identical folds.
- Deflated Sharpe uses the recorded trial count.
- Drift monitor fires on a shifted distribution and stays quiet on an unchanged one.
- Model card contains every required field.
- Report determinism under a fixed seed.

## Definition of done

- [ ] No feature uses post-decision information.
- [ ] A simple baseline is reported alongside the model.
- [ ] Drift and decay are monitored with an action threshold.
- [ ] The model card states failure modes and review date.
- [ ] The pipeline rejects a deliberately leaky feature.
- [ ] The validation gate artefacts exist.
- [ ] Runbook reproduced from a clean checkout.

## What this project will not do

- No deep learning, GPU training or large language models.
- No alternative-data ingestion beyond a governed stub.
- No online learning or intraday retraining.
- No claim that a positive backtest is a live edge.

## Exercises

1. Add a leaky feature and show the pipeline rejects it.
2. Add a regime feature and test whether it survives purged validation.
3. Replace the model with a regularised linear model and compare deflated Sharpe.
4. Add a walk-forward drift report with an action threshold.
5. Build a feature-availability audit from the data dictionary.
6. Add a cost model from P05 and re-evaluate capacity.

## Read next

- The validation gate deep dive.
- M07 for the ML topics.
- P02 for the validation library.
- P05 for cost and capacity.
- P10 for deployment and incident response.
