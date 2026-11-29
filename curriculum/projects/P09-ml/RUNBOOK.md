# P09 runbook (planned)

The implementation is not yet in the repository. This runbook fixes setup, test, benchmark, profile, clean, reproduce, analyze, present and post-mortem for the ML project.

## 0. Prerequisites (target)

- Python 3.12+.
- Stdlib reference path; optional pinned third-party libraries for a comparison run.

## 1. Setup

```bash
cd curriculum/projects/P09-ml
export PYTHONPATH="$PWD/python"
python -m mlpipe --help
```

## 2. Test

```bash
python -m unittest discover -s tests -p "test_p09_*.py" -v
```

The causality tests come first. A model with a leaky feature can pass every performance test and still be worthless.

## 3. Benchmark

```bash
time python -m mlpipe report --snapshot data/snapshot-2026-11.json \
  --out reports/benchmark.md --json reports/benchmark.json
```

Record rows, features, trial count, fit and predict seconds, peak memory and the cost-adjusted Sharpe. Run three times and report the median. A model benchmark without cost and capacity is not a trading benchmark.

## 4. Profile

```bash
python -m cProfile -s cumtime -m mlpipe report --snapshot data/snapshot-2026-11.json \
  --out reports/profile.md --json reports/profile.json
```

Expect feature construction, leakage checks and validation splits to dominate. Profile the whole pipeline, not only the model fit; most wasted time and most leakage live before the estimator.

## 5. Clean

```bash
find . -name __pycache__ -type d -prune -exec rm -rf {} +
rm -f reports/benchmark-*.md reports/benchmark-*.json reports/profile-*.md reports/profile-*.json
rm -rf artifacts/scratch models/scratch
python -m mlpipe report --snapshot data/snapshot-2026-11.json \
  --out reports/ml-report.md --json reports/ml-report.json
```

Delete scratch models and artifacts; keep the snapshot hash and the canonical report.

## 6. Reproduce

```bash
python -m mlpipe report \
  --snapshot data/snapshot-2026-11.json \
  --out reports/ml-report.md \
  --json reports/ml-report.json
sha256sum reports/ml-report.json
```

Record the snapshot hash, code revision, seed, trial count and environment.

## 7. Analyze

- Does the model beat the baseline after costs?
- Is the deflated Sharpe above the pre-registered threshold?
- Which features carry the signal, and are they available at decision time?
- Does a one-bar additional lag destroy the result?
- What is the turnover and capacity?
- Which regime contributes most of the performance?
- Does the drift monitor fire before performance decays in the holdout?
- What is the model's failure mode, in one sentence?

## 8. Common failures

| Symptom | Likely cause | Fix |
|---|---|---|
| Excellent in-sample, poor out-of-sample | leakage or overfitting | run the causality audit; count trials |
| Model beats baseline only before costs | cost ignored | net the P&L; stress costs |
| Deflated Sharpe near probabilistic | trial count = 1 | count every variant |
| Drift monitor never fires | threshold too loose or wrong statistic | calibrate on a shifted sample |
| Feature importance unstable | correlated features or short sample | report stability across folds |
| Report changes between runs | unseeded model or unordered features | fix the seed; sort features |

## 9. Present

Five slides:

1. **Claim** — one sentence, with universe and horizon.
2. **Data and causality** — snapshot, features, purge.
3. **Validation** — folds, trial count, deflation, baseline.
4. **Economics** — costs, capacity, drawdown.
5. **Monitoring and limits** — drift thresholds, failure modes, review date.

## 10. Post-mortem template

Use the P01 template. For model failures, add:

- Was the failure a data, feature, validation or execution problem?
- Which monitor should have caught it, and when?
- Did the model card list the failure mode?
- What is the rollback and retrain procedure?

## 11. Ready criteria

- [ ] Causality and purge tests pass.
- [ ] Baseline reported on identical folds.
- [ ] Deflated Sharpe and trial count recorded.
- [ ] Cost and capacity stress reported.
- [ ] Drift monitor has an action threshold.
- [ ] Model card complete and reviewed.
- [ ] Runbook reproduced from a clean checkout.
