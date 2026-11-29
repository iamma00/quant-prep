# M12 · Researcher computing and data engineering

**Stage:** Foundations  
**Project:** P02 · Research validation harness  
**Prerequisites:** M01 · Discrete mathematics, algorithms and coding patterns  
**Topics:** 64 · **Invariants:** 6

## Why this module exists

Most research time is spent finding, aligning and trusting data. Reproducibility, point-in-time joins and survivorship correction are not infrastructure niceties; they are part of the hypothesis.

## Topics

### Formats and compute

- Vectorization
- Chunked computation
- Arrow data format
- Parquet
- Column-oriented stores
- DuckDB
- ClickHouse
- PostgreSQL
- TimescaleDB
- Data warehouses

### Pipelines and lineage

- Partition strategies
- Query planning
- Incremental pipelines
- Data lineage
- Point-in-time joins
- Data fingerprints
- Experiment tracking
- Artifact tracking
- Job scheduling
- Distributed computation
- Spark and Ray basics
- Daily P&L attribution
- Unexplained P&L and reconciliation breaks
- Alpha, beta, cost and FX attribution

### Market data correctness

- Corporate-action adjustment
- Price and return adjustment
- Dividend adjustments
- Split adjustments
- Delisted security handling
- Missingness patterns
- Market calendars
- Exchange holidays
- Time-zone normalization
- DST handling
- Cross-exchange alignment
- Timestamp precision
- Point-in-time universes
- Survivorship correction
- Selection-bias correction
- Look-ahead-free feature generation

### Reproducibility

- Reproducible environments
- Dependency pinning
- Research notebooks versus production modules
- Model registries
- Dataset registries
- Feature registries
- Reproduce-every-result workflows

### Performance

- GPU profiling
- Numerical reproducibility
- Floating-point comparison
- Random seed control
- Parallel determinism
- Hash and partition stability
- Memory-efficient pandas alternatives
- Polars
- NumPy structured arrays
- Numba
- Cython
- BLAS
- LAPACK

### Numerical linear algebra

- Sparse matrices
- Linear solvers
- Condition numbers
- Numerical stability

## Invariants you must be able to state

1. Every result names the data snapshot, code revision and environment.
2. A point-in-time join uses the availability timestamp, not the period timestamp.
3. A universe includes delisted names for the period in which they were live.
4. A random result is reproducible from a recorded seed and version.
5. A feature is generated without information from after the decision time.
6. Daily P&L is attributed to alpha, beta, costs and FX, with the unexplained residual inside tolerance.

## Build

Build a point-in-time data mart with lineage, survivorship correction and a one-command reproduction of a research result.

## Financial interpretation

Data errors look like alpha until they are reproduced. This module is the difference between a backtest and evidence.

## Evidence

- Project: [P02 · Research validation harness](../projects/P02-validation/README.md)
- Stack: Python 3.12+, stdlib only
- Definition of done:
  - Every split is disjoint and respects purge/embargo.
  - Multiple-testing corrections match reference calculations.
  - Deflated Sharpe decreases as the trial count rises.
  - A negative result can be appended, validated and reproduced.

## Next step

Continue with [M13 · Core developer and operating-system knowledge](m13-core-developer-and-operating-system-knowledge.md).
