# P08 runbook (planned)

The implementation is not yet in the repository. This runbook fixes setup, test, benchmark, profile, clean, reproduce, analyze, present and post-mortem for the counterparty project.

## 0. Prerequisites (target)

- Python 3.12+ (stdlib only for the reference implementation).
- No third-party packages in the reference path.

## 1. Setup

```bash
cd curriculum/projects/P08-counterparty
export PYTHONPATH="$PWD/python"
python -m credit --help
```

## 2. Test

```bash
python -m unittest discover -s tests -p "test_p08_*.py" -v
```

Order of trust:

1. Trade cash flows and valuation.
2. Exposure non-negativity and netting.
3. Collateral logic and the margin call sequence.
4. CVA direction under shocks.
5. Wrong-way risk.
6. Report determinism.

## 3. Benchmark

```bash
time python -m credit report --out reports/benchmark.md --json reports/benchmark.json
```

Record the number of paths, netting sets, PFE quantiles, elapsed seconds and the CVA. Run three times and report the median. Benchmark the exposure aggregation, not the report writer.

## 4. Profile

```bash
python -m cProfile -s cumtime -m credit report \
  --out reports/profile.md --json reports/profile.json
```

Expect path generation and netting-set aggregation to dominate. If formatting dominates, profile the exposure engine directly.

## 5. Clean

```bash
find . -name __pycache__ -type d -prune -exec rm -rf {} +
rm -f reports/benchmark-*.md reports/benchmark-*.json reports/profile-*.md reports/profile-*.json
python -m credit report --out reports/credit-report.md --json reports/credit-report.json
```

The canonical report is generated from fixed seeds and portfolio inputs, never hand-edited.

## 6. Reproduce

```bash
python -m credit report \
  --out reports/credit-report.md \
  --json reports/credit-report.json
sha256sum reports/credit-report.json
```

Record the portfolio, netting sets, CSA terms, spread curve, recovery and seed.

## 7. Analyze

- What is current exposure versus PFE at 95% and 99%?
- How much does netting reduce CVA?
- How much does collateral reduce CVA, and how much remains because of the margin period of risk?
- What happens to CVA when the spread doubles?
- What happens when the collateral threshold rises?
- How large is the wrong-way-risk adjustment?
- Which trade contributes most to exposure, and why?
- Is the CVA dominated by the near-dated or far-dated buckets?

## 8. Common failures

| Symptom | Likely cause | Fix |
|---|---|---|
| Negative exposure | netting applied across non-enforceable sets | restrict netting to the legal set |
| CVA falls when spread rises | sign or discounting error | check `PD` and `DF`; CVA must increase |
| Collateral removes all CVA | margin period of risk ignored | add the MPOR window |
| Netting has no effect | trades in separate sets | verify set membership |
| Wrong-way risk has no effect | correlation not wired into default | check the scenario path |
| PFE not monotone | wrong quantile or horizon | sort exposures; check the definition |

## 9. Present

Five slides:

1. **Portfolio** — trades, netting sets, CSA terms.
2. **Exposure** — current exposure and PFE profile.
3. **Collateral** — margin call sequence and residual risk.
4. **CVA** — base, netting and collateral effects, wrong-way stress.
5. **Limits** — model risk, legal enforceability, data gaps.

## 10. Post-mortem template

Use the P01 template. For credit incidents, add:

- Which exposure or collateral assumption was wrong?
- Was the netting set legally enforceable?
- Did the margin call arrive before the close-out?
- Was wrong-way risk identified in advance?
- What test now covers the failure?

## 11. Ready criteria

- [ ] All acceptance tests pass.
- [ ] Report reproduces byte-for-byte.
- [ ] Netting and collateral effects are quantified.
- [ ] Wrong-way risk is a named scenario with a magnitude.
- [ ] Stress directions are verified.
- [ ] Limitations stated explicitly.
