# M07 · Advanced machine learning for markets

**Stage:** Validation gate  
**Project:** P09 · Causal and robust ML research pipeline  
**Prerequisites:** Validation gate: before any model or ML, M01 · Discrete mathematics, algorithms and coding patterns, M12 · Researcher computing and data engineering  
**Topics:** 44 · **Invariants:** 5

## Why this module exists

ML is a leverage layer on top of data and validation. It is taught only after the leakage, backtesting and multiple-testing gates, because a flexible model amplifies a bad experiment.

## Topics

### Evaluation and reproducibility

- Reproducibility
- Out-of-sample data separation
- Embargoed samples
- Cross-validation for time series
- Nested cross-validation
- Alternative-data leakage and provenance
- Multiple-testing adjustment for model selection

### Interpretation

- Feature importance
- Permutation importance
- SHAP
- Partial dependence
- Anchors

### Online learning and drift

- Online learning
- Concept drift
- Covariate shift
- Label delay
- Weak supervision
- Self-supervised learning
- Representation learning

### Deep and graph models

- Graph neural networks
- Transformers for sequences
- Attention for time series

### Reinforcement learning and bandits

- Reinforcement learning
- Contextual bandits
- Constrained optimization
- Actor-critic systems
- Policy evaluation
- Off-policy bias
- Distributional reinforcement learning

### Causal and robust learning

- Causal forests
- Double machine learning
- Double/debiased machine learning
- Causal Bayesian networks
- Synthetic controls
- Heterogeneous treatment effects
- Meta-learning
- Domain adaptation
- Robust prediction
- Model ensembles
- Bayesian optimization
- Hyperparameter uncertainty
- AutoML risks
- Monitoring model decay
- Model governance

## Invariants you must be able to state

1. No feature is computed with information that was unavailable at the decision time.
2. Every cross-validation split states purge, embargo and grouping rules.
3. A model's economic value is measured after costs, capacity and turnover.
4. A drift monitor has a baseline, a threshold and an action.
5. A model card states owner, purpose, training window, failure modes and review date.

## Build

Build a time-series classifier with purged walk-forward validation, a drift monitor and a model card; compare it with a simple baseline.

## Financial interpretation

The model is rarely the edge. The edge is a valid data advantage, a robust validation design and a cost-aware implementation.

## Evidence

- Project: [P09 · Causal and robust ML research pipeline](../projects/P09-ml/README.md)
- Stack: Python
- Definition of done:
  - No feature uses post-decision information.
  - A simple baseline is reported alongside the model.
  - Drift and decay are monitored with an action threshold.
  - The model card states failure modes and review date.

## Next step

Continue with [M08 · Economics and market knowledge](m08-economics-and-market-knowledge.md).
