# P06 runbook (planned)

The implementation is not yet in the repository. This runbook fixes setup, test, benchmark, profile, clean, reproduce, analyze, present and post-mortem now, so the project is built to be operable rather than merely to pass tests.

## 0. Prerequisites (target)

- Python 3.12+ (stdlib only for the reference implementation).
- Optional: C++23 and CMake for the PDE/Monte Carlo kernels.
- No NumPy or SciPy in the reference path; if added, pin them.

## 1. Setup

```bash
cd curriculum/projects/P06-derivatives
export PYTHONPATH="$PWD/python"
python -m pricing --help
```

## 2. Test

```bash
python -m unittest discover -s tests -p "test_p06_*.py" -v
```

Order of trust:

1. Closed form and put-call parity.
2. Implied-vol roundtrip.
3. COS versus closed form.
4. PDE convergence order.
5. Monte Carlo confidence-interval coverage.
6. Surface arbitrage checks.
7. P&L attribution residual.

Do not tune a later method to match an earlier one until the earlier one is independently verified.

## 3. Benchmark

Report, for each method:

- price and standard error (Monte Carlo);
- grid size, time step and runtime (PDE);
- number of terms and runtime (COS);
- absolute error versus the closed form;
- convergence order across two refinements.

A benchmark table without errors and runtimes is not a benchmark.

## 4. Profile

```bash
python -m cProfile -s cumtime -m pricing report
```

For the C++ kernels, use `perf` and report the hot loop. The characteristic-function evaluation and the linear solve are the usual suspects.

## 5. Clean

```bash
find . -name __pycache__ -type d -prune -exec rm -rf {} +
rm -rf build/ cpp/build/ reports/benchmark-* reports/profile-*
python -m pricing report --out reports/pricing-report.md --json reports/pricing-report.json
```

Remove generated grids, paths and scratch surfaces as well as build output. A clean run must rebuild the canonical report from source and fixed seeds.

## 6. Reproduce

```bash
python -m pricing report \
  --out reports/pricing-report.md \
  --json reports/pricing-report.json
sha256sum reports/pricing-report.json
```

Fix every seed. Record the model parameters, the surface snapshot and the code revision.

## 7. Analyze

- Do the four methods agree, and at what tolerance?
- What is the observed convergence order of the PDE?
- Does the Monte Carlo confidence interval cover the closed form across 100 seeds?
- Which strikes and maturities fail the arbitrage checks?
- How stable are the calibrated parameters to a 1 bp bid/offer perturbation?
- What fraction of the delta-hedged P&L is unexplained?
- Which greek dominates the P&L on a typical day?

## 8. Present

Five slides:

1. **Model** — assumptions, SDE, PDE and characteristic function.
2. **Cross-check** — four methods and the error table.
3. **Surface** — fit, residuals and arbitrage checks.
4. **Hedging** — P&L attribution and residual.
5. **Limits** — model risk, calibration risk, numerical risk.

## 9. Post-mortem template

Use the P01 template. For pricing failures, add:

- Which method disagreed, and by how much?
- Was the error a derivation, discretisation, boundary or calibration error?
- Which independent check would have caught it earlier?
- What regression test now covers it?

## 10. Ready criteria

- [ ] All acceptance tests pass.
- [ ] Report reproduces byte-for-byte.
- [ ] Convergence table and confidence intervals reported.
- [ ] Deliberately broken surface is rejected.
- [ ] P&L attribution residual below the agreed tolerance.
- [ ] Limitations stated explicitly.
