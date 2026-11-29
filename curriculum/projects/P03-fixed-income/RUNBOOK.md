# P03 runbook

Setup, test, benchmark, profile, clean, reproduce, analyze, present and post-mortem for the curve and risk project.

## 0. Prerequisites

- Python 3.12+.
- No third-party packages.

## 1. Setup

```bash
cd curriculum/projects/P03-fixed-income
export PYTHONPATH="$PWD/python"
python -m fixedincome curve
```

The curve table prints `tenor,df,zero,forward_1y`. Sanity: `DF(0) = 1`, DFs decrease, zero rates are plausible for the market.

## 2. Test

From the repository root:

```bash
python -m unittest tests.test_p03_fixed_income -v
```

The critical test is `test_bootstrap_reprices_every_input`: every input must reprice inside `1e-9` bp. If it fails, do not loosen the tolerance until you have checked the interpolation and the solve.

## 3. Benchmark

```bash
time python -m fixedincome report
```

Record the number of pillars, the repricing error in basis points, elapsed seconds and the total DV01. Run three times and report the median. A benchmark that omits the repricing error is not evidence.

## 4. Profile

```bash
python -m cProfile -s cumtime -m fixedincome report
```

Expect the bootstrap and bisection to dominate. If report formatting dominates, profile the curve directly and keep the report out of the hot path.

## 5. Clean

```bash
find . -name __pycache__ -type d -prune -exec rm -rf {} +
rm -f reports/benchmark-*.md reports/benchmark-*.json reports/profile-*.md reports/profile-*.json
python -m fixedincome report
```

The canonical report is generated, never hand-edited. Regenerate it after every semantic change.

## 6. Reproduce

```bash
python -m fixedincome report \
  --out reports/curve-report.md \
  --json reports/curve-report.json
sha256sum reports/curve-report.json
```

Run twice. The JSON must be byte-identical. The Markdown uses only deterministic formatting.

## 7. Analyze

- Does the curve reprice every deposit and swap? What is the worst error?
- Is the curve monotone in discount factors? Are all forwards positive?
- What is the 10y swap DV01? Does it match a hand calculation?
- Does the sum of key-rate DV01s equal the parallel DV01?
- What is the hedge ratio? Is the sign correct?
- How much P&L does a 25bp curvature shock create?
- What are carry and roll separately?
- Which input is most influential on the 10y point?

## 8. Common failures

| Symptom | Likely cause | Fix |
|---|---|---|
| Reprice error large at a swap | closed-form solve ignored interpolation | solve the final DF under the actual curve |
| Negative forward | discount factors not monotone | inspect input rates; check bootstrap order |
| Key-rate sum ≠ parallel | bump profiles do not sum to one | use triangular bumps with zero at neighbours |
| Hedge ratio sign looks wrong | payer/receiver convention | document `payer=True` as pay fixed |
| Bond not at par | coupon ≠ par rate or wrong frequency | compare `bond.coupon` with `par_swap_rate` |
| Duration off by 100 | basis points versus decimal | DV01 per 1bp; duration = −DV01/price·10,000 |

## 9. Present

Five slides:

1. **Curve** — pillars, DF, zero and forward.
2. **Repricing** — every input, error in bp.
3. **Risk** — parallel DV01, key-rate profile, hedge ratio.
4. **Scenario** — parallel and butterfly P&L, carry/roll.
5. **Limitations** — single curve, no calendar, no basis, no credit.

## 10. Post-mortem template

Use the P01 template. For curve failures, add:

- Which input did not reprice?
- Which interpolation segment was involved?
- Was the failure a data error, a convention error or a solver error?
- What test now covers it?

## 11. Ready criteria

- [ ] Curve reprices every input inside `1e-9` bp.
- [ ] Tests pass.
- [ ] Report reproduces byte-for-byte.
- [ ] Key-rate sum equals parallel DV01.
- [ ] Hedge ratio documented with sign convention.
- [ ] Carry and roll separated in the memo.
- [ ] Limitations stated explicitly.
