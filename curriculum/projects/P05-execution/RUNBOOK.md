# P05 runbook

Setup, test, reproduce, benchmark, profile, clean, analyze, present and post-mortem for the execution project.

## 0. Prerequisites

- Python 3.12+.
- No third-party packages.

## 1. Setup

```bash
cd curriculum/projects/P05-execution
export PYTHONPATH="$PWD/python"
python -m execution --help
```

## 2. Test

From the repository root:

```bash
python -m unittest discover -s tests -p "test_p05_*.py" -v
```

The decomposition identity and the sign tests are the critical ones. If `delay + execution + opportunity + fees != total`, stop and fix the accounting before looking at any result.

## 3. Reproduce

```bash
python -m execution report \
  --out reports/execution-report.md \
  --json reports/execution-report.json
sha256sum reports/execution-report.json
```

Run twice. The JSON must be byte-identical. Record the best schedule, its total cost and the max participation.

## 4. Benchmark

The simulator is not latency-sensitive, but schedule generation should be cheap:

```bash
python -X importtime -m execution report --out /tmp/r.md --json /tmp/r.json 2>&1 | tail -20
python -m timeit -n 1000 -s "import sys; sys.path.insert(0, 'python'); from execution import twap_schedule" "twap_schedule(1_000_000, 100)"
```

For a production scheduler, measure end-to-end decision latency, not schedule construction alone.

## 5. Profile

```bash
python -m cProfile -s cumtime -m execution report \
  --out reports/profile.md --json reports/profile.json
```

The simulator and schedule construction should dominate. If report formatting is hot, keep presentation out of the measurement path.

## 6. Clean

```bash
find . -name __pycache__ -type d -prune -exec rm -rf {} +
rm -f reports/benchmark-*.md reports/benchmark-*.json reports/profile-*.md reports/profile-*.json
python -m execution report --out reports/execution-report.md --json reports/execution-report.json
```

The canonical report is generated, never hand-edited. Regenerate it after every semantic change.

## 7. Analyze

- Which schedule has the lowest total cost, and why?
- How much of the cost is delay versus execution versus opportunity?
- What happens to the ranking when the drift is reversed?
- What happens when volatility doubles?
- At what participation does the capacity curve cross a 10 bp hurdle?
- What does POV leave unfilled, and what does that cost?
- Is the Almgren-Chriss path plausible at high risk aversion, or does it exceed a participation limit?
- Which parameter is doing most of the work?

## 8. Common failures

| Symptom | Likely cause | Fix |
|---|---|---|
| Negative cost for a buy | side sign or price path direction | check `side` and the path; cost is signed |
| Slices do not sum to target | rounding or POV cap | inspect `total` and `unfilled`; do not normalise silently |
| POV fills everything at once | target below first interval capacity | expected; increase target or reduce participation |
| Participation > 100% | target too large for the volume | raise volume, add slices or reduce target |
| Almgren-Chriss same as TWAP | risk aversion near zero | expected limit; raise `risk_aversion` |
| Impact dominates everything | volatility or coefficient too high | calibrate; report in bp per participation |
| Report changes between runs | floating-point order or missing seed | keep the path deterministic; compare canonical JSON |

## 9. Present

Five slides:

1. **Problem** — one parent order, several schedules, one benchmark.
2. **Accounting** — the decomposition identity and its sign convention.
3. **Result** — cost table and the reason for the ranking.
4. **Capacity** — cost versus participation and the break-even hurdle.
5. **Limits** — no queue, no permanent impact, no calibrated coefficients.

## 10. Post-mortem template

Use the P01 template. For execution incidents, add:

- What was the arrival price and benchmark?
- Which cost component was unexpected?
- Was the schedule violated, or was the market path outside the model?
- Did the child-order lifecycle behave correctly under cancel/replace?
- What test now covers the failure?

## 11. Ready criteria

- [ ] Tests pass.
- [ ] Decomposition identity holds to machine precision.
- [ ] Report reproduces byte-for-byte.
- [ ] Capacity curve is monotone.
- [ ] At least one scenario where the ranking reverses is documented.
- [ ] Limitations are stated explicitly.
