# The validation gate

A backtest is a hypothesis test with a search history attached. The gate exists to stop a flexible model from turning data mining into a convincing story.

No machine-learning project and no live allocation passes this gate until every item has an owner and an artefact. The gate is deliberately bureaucratic: the cost of a false positive is a blown risk budget, not a rejected paper.

## The five questions

1. **What was the claim, exactly?** Population, universe, sample, signal, holding period, rebalance rule, execution assumption and benchmark.
2. **How many things were tried?** Every variant, parameter, universe and feature set counts. The number is recorded before the best result is selected.
3. **Is the validation causal?** Purge and embargo match the label horizon. Test blocks are strictly after training. No feature uses information that was unavailable at the decision time.
4. **Does it survive implementation?** Costs, turnover, borrow, capacity, latency and constraints are modelled and stressed.
5. **What would falsify it?** A pre-registered condition, a negative control and a retained negative result.

If any answer is missing, the decision is **reject**, not "promising".

## Gate checklist

### 1. Claim and data

- [ ] Claim written in one sentence, with direction, horizon and universe.
- [ ] Data snapshot identified by hash or immutable version.
- [ ] Point-in-time universe; delisted and acquired names handled.
- [ ] Corporate actions and price/return adjustments documented.
- [ ] Time zone, calendar and timestamp precision documented.
- [ ] Missingness and outliers inspected, not silently filled.
- [ ] Data licence permits the intended use and redistribution.
- [ ] Code revision and environment pinned.

### 2. Search accounting

- [ ] Trial count recorded before selection.
- [ ] Every parameter grid, feature set and universe variant counted.
- [ ] The best result is reported alongside the distribution of all trials.
- [ ] Multiple-testing correction chosen and justified: Bonferroni/Holm for family-wise control, Benjamini-Hochberg for false discovery under independence or positive dependence.
- [ ] Deflated Sharpe reported with the trial count, sample length, skew and kurtosis.
- [ ] Probability of backtest overfitting or an equivalent selection diagnostic reported where feasible.

### 3. Time-series validation

- [ ] Purge gap at least the label horizon plus any feature look-back that overlaps the label.
- [ ] Embargo after each test block removes post-test information from later training.
- [ ] Walk-forward folds are sequential; no random K-fold.
- [ ] Nested validation for hyperparameters, with the outer test block untouched.
- [ ] Regime and survival analysis: performance by volatility, liquidity and drawdown regime.
- [ ] A simple baseline (buy-and-hold, momentum, linear model) reported on the same folds.

### 4. Economics

- [ ] Commission, spread, market impact and fees modelled from execution data, not assumed.
- [ ] Turnover and holding period reconcile with the signal.
- [ ] Borrow, financing, FX conversion and funding costs included where relevant.
- [ ] Capacity estimated as a function of AUM and participation; the edge is shown to survive a stress multiple.
- [ ] Break-even cost reported.
- [ ] Liquidity and position limits respected.
- [ ] P&L attribution separates alpha, beta, sector, carry, roll, FX and costs.

### 5. Robustness

- [ ] Parameter sensitivity is smooth, not a knife-edge.
- [ ] Results survive a reasonable perturbation of costs and fills.
- [ ] Out-of-sample period includes at least one stress regime.
- [ ] Negative controls (shuffled labels, random signals, lagged signals) fail.
- [ ] Alternative explanations (beta, size, value, momentum, carry, volatility) tested.
- [ ] Subperiod and regional stability reported.
- [ ] The result is economic, not merely statistically significant.

### 6. Evidence and decision

- [ ] A negative-result entry exists in the evidence log with hash.
- [ ] The memo states the falsification condition and the monitoring plan.
- [ ] A pre-mortem lists the top five ways this fails in production.
- [ ] An independent reviewer has attempted a replication or a red-team critique.
- [ ] The decision is one of: reject, park, revise, accept-with-caveat.
- [ ] If accepted, limits, kill-switch thresholds and a review date are set.

## Decision rules

| Finding | Decision |
|---|---|
| Deflated Sharpe below the agreed threshold | Reject |
| Edge disappears at 1.5× modelled cost | Reject or park |
| Only one parameter setting works | Reject until explained |
| Result depends on a handful of names or days | Reject or revise with robustness |
| No out-of-sample evidence | Park |
| Positive but capacity is too small for the mandate | Park with a capacity note |
| Positive, robust, implementable, independently reviewed | Accept with caveat and limits |

The threshold is a policy choice. Record it before the test. A common starting point is deflated Sharpe probability ≥ 0.95, but the number must match the mandate and the number of trials; it is not a universal law.

## Red flags

- The best result is reported without the trial count.
- The validation split is random K-fold on overlapping labels.
- The sample starts after a known regime change and ends at the backtest date.
- The universe is today's index membership applied to history.
- Features are normalised with full-sample statistics.
- The signal uses a close price to trade at the same close.
- Costs are a single round-number assumption.
- The strategy is explained after the result, not before.
- Only the winning variant is stored.
- The Sharpe is annualised from a short sample without a confidence interval.
- The code cannot be rerun from the recorded snapshot.
- The result is "statistically significant" but smaller than the cost.

## Artefacts the gate requires

1. **Research memo** — claim, design, result, costs, capacity, limitations, falsification condition.
2. **Validation report** — JSON and Markdown, generated by P02, with folds and corrections.
3. **Evidence entry** — hashed, append-only, with the decision and reason.
4. **Reproduction command** — exact interpreter, environment and data snapshot.
5. **Review note** — independent reviewer, date, conflicts and open questions.
6. **Monitoring plan** — metrics, thresholds, owner and review date.

## P02 implementation map

| Gate item | Code |
|---|---|
| Purged/embargoed folds | `validation/splits.py` |
| Multiple testing | `validation/multiple_testing.py` |
| Probabilistic/deflated Sharpe | `validation/sharpe.py` |
| Cost and capacity | `validation/costs.py` |
| Negative-result log | `validation/evidence.py` |
| Reproducible report | `validation/report.py` |
| CLI | `python -m validation report` |

Run the demonstration:

```bash
cd curriculum/projects/P02-validation
PYTHONPATH=python python -m validation report \
  --trials 200 --observations 1000 --seed 12345 \
  --out reports/validation-report.md \
  --json reports/validation-report.json
```

The report searches 200 zero-signal strategies, selects the best in-sample Sharpe, and rejects it after deflation. That is the intended result. If a real strategy cannot survive the same test, it is not a strategy yet.

## A five-sentence memo template

> **Claim.** Over 2010–2025, a 20-day cross-sectional momentum signal in liquid US equities earns a positive net Sharpe after 10 bps round-trip costs.
> **Design.** Point-in-time universe, monthly rebalance, one-day execution lag, purged 25-day walk-forward with a 5-day embargo, 120 trials recorded.
> **Result.** Gross Sharpe 0.62, net 0.31, deflated Sharpe probability 0.41, break-even cost 7.2 bps, capacity $180m at 10% participation.
> **Decision.** Reject: the edge does not survive the search and cost stress.
> **What would change our mind.** A pre-registered out-of-sample test on a new region with an independent data snapshot and a cost model from live fills.

## Pre-mortem template

Before launch, write the failure story:

1. The signal decays because the feature is crowded.
2. The cost model is too optimistic in small caps.
3. A data revision changes the historical signal.
4. The execution schedule is gamed by faster participants.
5. A risk limit is breached during a liquidity gap.

For each: the leading indicator, the threshold, the owner and the action.

## Post-mortem template

1. **Timeline** — what happened, in UTC, with sources.
2. **Impact** — P&L, risk, clients, duration.
3. **Trigger** — the event that started it.
4. **Root cause** — the control that failed.
5. **Contributing factors** — design, monitoring, staffing, incentives.
6. **What went well** — detection, containment, communication.
7. **Actions** — owner, date, test that proves the fix.
8. **Evidence** — logs, hashes, replay command.

Blame-free does not mean consequence-free. It means the review separates the decision process from the outcome.

## The one rule

**If you cannot state what would prove you wrong, you are not doing research.**
