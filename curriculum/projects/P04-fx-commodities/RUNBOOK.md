# P04 runbook

Setup, test, benchmark, profile, clean, reproduce, analyze, present and post-mortem for the FX and commodity project.

## 0. Prerequisites

- Python 3.12+.
- No third-party packages.

## 1. Setup

```bash
cd curriculum/projects/P04-fx-commodities
export PYTHONPATH="$PWD/python"
python -m fxcm cip
```

Sanity: a high-yield foreign currency (BRL) must have negative forward points against USD; a low-yield currency (JPY) must have positive points.

## 2. Test

From the repository root:

```bash
python -m unittest tests.test_p04_fx_commodities -v
```

The critical tests are:

- `test_hedged_carry_is_zero_under_cip` — the identity must hold to machine precision.
- `test_implied_basis_roundtrip` — a forward built with a basis must recover it.
- `test_triangular_rich_cross` and `test_costs_remove_the_edge`.

## 3. Benchmark

```bash
time python -m fxcm report
```

Record the spot and forward points, the CIP residual, the implied basis, elapsed seconds and the carry decomposition. Run three times and report the median. Benchmark the parity and carry arithmetic, not the Markdown writer.

## 4. Profile

```bash
python -m cProfile -s cumtime -m fxcm report
```

Expect forward pricing and carry decomposition to dominate. If report formatting dominates, profile the calculations directly and keep presentation out of the hot path.

## 5. Clean

```bash
find . -name __pycache__ -type d -prune -exec rm -rf {} +
rm -f reports/benchmark-*.md reports/benchmark-*.json reports/profile-*.md reports/profile-*.json
python -m fxcm report
```

The canonical report is generated, never hand-edited. Regenerate it after every semantic change.

## 6. Reproduce

```bash
python -m fxcm report \
  --out reports/fx-report.md \
  --json reports/fx-report.json
sha256sum reports/fx-report.json
```

Run twice; JSON must be byte-identical.

## 7. Analyze

- Does CIP hold for each pair? What is the residual?
- What basis is implied by the EUR/USD market forward?
- What hedged return does that basis produce?
- How many years of BRL carry does a 20% depreciation erase?
- Is the triangular edge real after 2bp costs? After 10bp?
- Is gold in contango or backwardation? Why?
- What convenience yield is implied by the market futures price?
- What is the roll yield for a long gold versus a long oil position?
- How many futures contracts hedge the gold exposure?

## 8. Common failures

| Symptom | Likely cause | Fix |
|---|---|---|
| Hedged carry not zero | basis sign or compounding mismatch | check the formula and the `basis_bp` sign |
| Positive basis raises carry | sign convention reversed | basis is added to the foreign rate; positive reduces carry |
| Implied basis wrong | forward quoted inverted | confirm units: second currency per first |
| Triangular edge sign wrong | cross quoted inverted | check `EUR/JPY` vs `JPY/EUR` |
| Contango/backwardation reversed | front/back order | front is the nearer expiry |
| Roll sign unexpected | long versus short | long sells front, buys back |
| Hedge count off by 100 | exposure units vs dollar value | `hedge_ratio` expects dollar exposure |

## 9. Present

Five slides:

1. **Identity** — CIP and the forward points.
2. **Basis** — market forward vs CIP, implied basis.
3. **Carry** — hedged and unhedged, spot stress.
4. **Commodities** — fair curve, convenience, roll.
5. **Limits** — no forecast, no microstructure, no convertibility.

## 10. Post-mortem template

Use the P01 template. For market-identity failures, add:

- Which rate, spot or forward was wrong?
- Was the error a convention (quote direction, compounding) or a data error?
- Did the test compare against an independent source?
- What invariant now catches it?

## 11. Ready criteria

- [ ] Tests pass.
- [ ] CIP residual is at machine precision.
- [ ] Basis roundtrip passes.
- [ ] Report reproduces byte-for-byte.
- [ ] Spot stress shows the left tail.
- [ ] Commodity structures and roll signs are explained.
- [ ] Limitations are stated explicitly.
