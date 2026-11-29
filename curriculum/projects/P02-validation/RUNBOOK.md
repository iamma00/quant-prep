# P02 runbook

Setup, test, benchmark, profile, clean, reproduce, analyze, present and post-mortem for the validation harness.

## 0. Prerequisites

- Python 3.12+.
- No third-party packages.

## 1. Setup

```bash
cd curriculum/projects/P02-validation
export PYTHONPATH="$PWD/python"
python -m validation --help
```

## 2. Test

From the repository root:

```bash
python -m unittest tests.test_p02_validation -v
```

The test suite is deterministic. If a test fails, do not regenerate the report until you understand whether the change is semantic.

## 3. Benchmark

Time the statistical path on a larger panel:

```bash
time python -m validation report --trials 500 --observations 5000 \
  --seed 12345 --out reports/benchmark.md --json reports/benchmark.json
```

Record trials, observations, folds, elapsed seconds and the deflated Sharpe. Run three times and report the median. Benchmark the resampling and trial accounting, not the Markdown writer.

## 4. Profile

```bash
python -m cProfile -s cumtime -m validation report --trials 500 --observations 5000 \
  --out reports/profile.md --json reports/profile.json
```

Most time should sit in resampling, Sharpe and multiple-testing code. If report formatting dominates, the benchmark is measuring the wrong thing.

## 5. Clean

```bash
find . -name __pycache__ -type d -prune -exec rm -rf {} +
rm -f reports/benchmark.md reports/benchmark.json reports/profile.md reports/profile.json
python -m validation report --trials 200 --observations 1000 --seed 12345 \
  --out reports/validation-report.md --json reports/validation-report.json
```

Never hand-edit a generated report; regenerate it from the seed.

## 6. Reproduce the report

```bash
python -m validation report \
  --trials 200 --observations 1000 --seed 12345 \
  --out reports/validation-report.md \
  --json reports/validation-report.json
```

Record:

- the seed and trial count;
- the observed and deflated Sharpe;
- the break-even cost;
- the number of folds and the purge/embargo;
- the decision.

Run twice and compare hashes. A report that changes without a seed or code change is a bug.

## 7. Validate the evidence log

```bash
python -m validation evidence --log evidence/negative-results.jsonl --validate
```

Expected: `OK`. A hash mismatch means an entry was edited after append. Do not "fix" it by deleting the entry; append a superseding entry and record why.

## 8. Analyze

Answer these questions:

- What is the trial count, and does it include parameter grids, universes and feature sets?
- Which correction matches the decision being made: family-wise or false discovery?
- Is the purge at least the label horizon plus overlapping feature look-back?
- Does the deflated Sharpe fall below the threshold when the trial count doubles?
- At what cost does the edge disappear?
- At what AUM does capacity destroy the edge?
- Is the result stable across regimes and subperiods?
- What negative control fails as expected?

## 9. Present

A five-minute structure:

1. **Claim** — one sentence, with universe and horizon.
2. **Search** — how many trials, recorded before selection.
3. **Validation** — folds, purge, embargo, deflation.
4. **Economics** — costs, break-even, capacity.
5. **Decision** — reject/park/revise/accept with caveat; what would falsify it.

## 10. Common failures

| Symptom | Likely cause | Fix |
|---|---|---|
| Deflated Sharpe ≈ probabilistic Sharpe | trial count = 1 or `sr_std` = 0 | count every trial; pass the trial Sharpe distribution |
| Folds overlap | `purge=0` or wrong `test_step` | set purge to the label horizon; rerun `assert_no_leakage` |
| Evidence hash mismatch | entry edited after append | append a superseding entry; investigate the edit |
| Report changes between runs | floating-point order or missing seed | sort inputs; fix the seed; compare canonical JSON |
| Capacity Sharpe rises with AUM | negative impact assumption or bad returns | check signs; stress with a positive impact coefficient |

## 11. Post-mortem template

Use the P01 post-mortem template. For research failures, add:

- **Was the hypothesis pre-registered?**
- **Was the trial count recorded before selection?**
- **Which control should have caught this?**
- **What evidence entry was created?**

## 12. Ready criteria

- [ ] Tests pass.
- [ ] Report reproduces byte-for-byte.
- [ ] Evidence log validates.
- [ ] Trial count and purge horizon are justified in the memo.
- [ ] Cost and capacity sensitivity are reported.
- [ ] A negative result is retained.
- [ ] An independent reviewer has read the memo.
