# Validation gate · before any model or machine learning

**Stage:** Validation gate  
**Prerequisites:** m01, m02, m06, m12  
**Topics:** 15 · **Invariants:** 5

## Why the gate exists

A backtest is a hypothesis test with a search history attached. The gate exists to stop a flexible model from turning data mining into a convincing story. No ML project and no live allocation passes until every item here has an owner and an artefact.

## Topics

### Multiple testing and selection

- Multiple-testing and deflated significance
- Family-wise error and false discovery rate
- Deflated Sharpe ratio
- Probability of backtest overfitting
- Selection bias from strategy variants

### Time-series validation

- Purged and embargoed validation
- Walk-forward validation
- Nested cross-validation
- Regime and survival analysis
- Out-of-sample data separation

### Economics and implementation

- Costs
- Capacity
- Turnover and borrow
- Negative-result reporting
- Replication before belief

## Invariants

1. The number of trials is recorded before the best result is selected.
2. Every validation split has purge and embargo rules that match the label horizon.
3. The reported Sharpe is deflated for the search, not only for the sample.
4. A strategy is evaluated after costs, capacity and turnover.
5. A negative result is retained in the evidence log.

## Build

Use the P02 validation library to produce a validation report with trial count, purged walk-forward folds, deflated Sharpe, cost/capacity sensitivity and a negative-results entry.

## Financial interpretation

Most published alpha is a search artefact. The gate is the difference between research and a story.

## Evidence

- Project: P02 · Research validation harness
- The gate is passed only when a validation report contains every required artefact and an owner has signed it.
