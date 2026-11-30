# Quant Systems Curriculum

A reproducible path from discrete mathematics and stochastic calculus to production trading systems. The curriculum is project-first: a module is not complete until something runs, fails, is fixed and is explained.

**18 modules · 957 topics · 106 invariants · 11 projects · 6 phases**

The published app embeds the same structured bundle (`curriculum.json`), so the printable pages, the project index and the offline app cannot drift apart.

## How to use it

1. Read the module page and write down the invariants before touching code.
2. Run the linked project in Python first; then read or build the C++23 implementation.
3. Produce evidence: tests, a benchmark, a cost model and a short memo.
4. Pass the validation gate before any machine-learning project or live allocation.
5. Record failures in the evidence log. A negative result is an asset.

## Principles

- Project first: a module is not complete until something runs, fails, is fixed and is explained.
- Four passes: intuition, derivation, implementation, financial interpretation.
- Evidence over narrative: every claim has a sample, a cost model and a falsification condition.
- Validation before ML: no leakage, no multiple-testing shortcut, no live capital.
- Invariants before optimisations: correctness is the first latency budget.
- Reproduce or it did not happen: data snapshot, code revision and environment are part of the result.
- Write the failure log: a negative result is an asset, not an embarrassment.
- Explain it to three audiences: a trader, an engineer and a risk officer.

## Stages and modules

### Foundations

The mathematics, data and systems vocabulary everything else assumes.

| # | Module | Topics | Invariants | Project |
|---|---|---:|---:|---|
| M01 | [Discrete mathematics, algorithms and coding patterns](modules/m01-discrete-mathematics-algorithms-and-coding-patterns.md) | 30 | 5 | P01 |
| M12 | [Researcher computing and data engineering](modules/m12-researcher-computing-and-data-engineering.md) | 64 | 6 | P02 |
| M13 | [Core developer and operating-system knowledge](modules/m13-core-developer-and-operating-system-knowledge.md) | 118 | 5 | P01 |
| M14 | [Rust and modern C++ systems](modules/m14-rust-and-modern-c-systems.md) | 77 | 5 | P01 |
| M18 | [Market data engineering and lineage](modules/m18-market-data-engineering-and-lineage.md) | 80 | 10 | P11 |

### Probability, stochastic calculus and pricing

From Brownian motion to implementable pricing and calibration.

| # | Module | Topics | Invariants | Project |
|---|---|---:|---:|---|
| M02 | [Mathematical finance and stochastic calculus](modules/m02-mathematical-finance-and-stochastic-calculus.md) | 35 | 5 | P06 |
| M06 | [Derivative pricing and implementation](modules/m06-derivative-pricing-and-implementation.md) | 38 | 5 | P06 |

### Markets and instruments

Rates, FX, commodities, credit and the macro state that moves them.

| # | Module | Topics | Invariants | Project |
|---|---|---:|---:|---|
| M03 | [Fixed income and yield curves](modules/m03-fixed-income-and-yield-curves.md) | 54 | 5 | P03 |
| M04 | [FX and commodities](modules/m04-fx-and-commodities.md) | 32 | 5 | P04 |
| M05 | [Credit and counterparty risk](modules/m05-credit-and-counterparty-risk.md) | 33 | 5 | P08 |
| M08 | [Economics and market knowledge](modules/m08-economics-and-market-knowledge.md) | 47 | 5 | P04 |

### Validation gate

No model, strategy or ML system passes this gate without out-of-sample evidence.

| # | Module | Topics | Invariants | Project |
|---|---|---:|---:|---|
| M07 | [Advanced machine learning for markets](modules/m07-advanced-machine-learning-for-markets.md) | 44 | 5 | P09 |
| M15 | [Paper reading and scientific literacy](modules/m15-paper-reading-and-scientific-literacy.md) | 37 | 5 | P02 |

### Execution, protocols and production

How orders become fills, and how systems survive at microsecond scale.

| # | Module | Topics | Invariants | Project |
|---|---|---:|---:|---|
| M10 | [Exchange and protocol engineering](modules/m10-exchange-and-protocol-engineering.md) | 62 | 7 | P07 |
| M11 | [Advanced order execution](modules/m11-advanced-order-execution.md) | 48 | 5 | P05 |

### Professional judgment

Law, communication, psychology and the habits that keep an edge honest.

| # | Module | Topics | Invariants | Project |
|---|---|---:|---:|---|
| M09 | [Legal, ethics and regulatory knowledge](modules/m09-legal-ethics-and-regulatory-knowledge.md) | 48 | 6 | P10 |
| M16 | [Oral and written quant communication](modules/m16-oral-and-written-quant-communication.md) | 46 | 7 | P02 |
| M17 | [Trading psychology and decision quality](modules/m17-trading-psychology-and-decision-quality.md) | 49 | 5 | P10 |

## Validation gate

[Validation gate: before any model or ML](modules/validation-gate.md) is a mandatory checkpoint, not a module you skim. It requires a trial count, purged and embargoed folds, a deflated Sharpe ratio, cost and capacity sensitivity, and a retained negative result. No ML project or live allocation passes without it.

## Projects

| Project | Title | Status | Stack | Modules |
|---|---|---|---|---|
| P01 | [Limit order book and matching engine](projects/P01-order-book/README.md) | implemented | Python 3.12+, C++23, CMake | m01-discrete-math, m10-protocols, m11-execution, m13-core-developer, m14-rust-cpp |
| P02 | [Research validation harness](projects/P02-validation/README.md) | implemented | Python 3.12+, stdlib only | gate-validation, m12-research-computing, m15-paper-reading, m16-communication |
| P03 | [Fixed-income curve bootstrapper and DV01-neutral butterfly](projects/P03-fixed-income/README.md) | implemented | Python, C++ optional | m03-fixed-income |
| P04 | [FX carry and cross-currency basis monitor](projects/P04-fx-commodities/README.md) | implemented | Python | m04-fx-commodities, m08-economics |
| P05 | [Execution algorithms and cost decomposition](projects/P05-execution/README.md) | implemented | Python, C++ optional | m11-execution, m10-protocols |
| P06 | [Derivatives pricing and calibration workbench](projects/P06-derivatives/README.md) | planned | Python, C++ optional | m02-stochastic-calculus, m06-derivatives |
| P07 | [Market-data protocol and deterministic replay](projects/P07-protocols/README.md) | planned | Rust, C++23 | m10-protocols, m13-core-developer, m14-rust-cpp |
| P08 | [Counterparty exposure and CVA engine](projects/P08-counterparty/README.md) | planned | Python, C++ optional | m05-credit-counterparty |
| P09 | [Causal and robust ML research pipeline](projects/P09-ml/README.md) | planned | Python | m07-ml, gate-validation, m12-research-computing |
| P10 | [Production reliability and incident command](projects/P10-reliability/README.md) | planned | Rust, Python, shell | m09-legal-regulatory, m13-core-developer, m14-rust-cpp, m17-psychology |
| P11 | [Deterministic market-data pipeline](projects/P11-data-pipeline/README.md) | implemented | Python 3.12+, C++23, CMake | m18-data-engineering, m12-research-computing, m13-core-developer |

Each project owns a runbook with the same shape: setup, test, benchmark, profile, clean, reproduce, analyze, present and post-mortem.

## Phases

| Phase | Weeks | Modules | Project | Outcome |
|---|---|---|---|---|
| Phase 0 · Orientation | 1 | m01-discrete-math, m13-core-developer | P01 | Read the map; run P01 in Python and C++; explain price-time priority and three invariants. |
| Phase 1 · Foundations and validation | 2-6 | m12-research-computing, m18-data-engineering, m14-rust-cpp, gate-validation | P02/P11 | A reproducible validation report plus a deterministic Python/C++ data pipeline with quarantine, bars, a manifest and a negative-results entry. |
| Phase 2 · Rates and FX | 7-12 | m02-stochastic-calculus, m03-fixed-income, m04-fx-commodities, m08-economics | P03/P04 | A bootstrapped curve, a DV01-neutral butterfly and an FX carry/basis decomposition. |
| Phase 3 · Pricing and credit | 13-18 | m06-derivatives, m05-credit-counterparty | P06/P08 | Three pricing methods agree in a limit; a surface is arbitrage-checked; CVA is computed for a small book. |
| Phase 4 · Execution and protocols | 19-26 | m10-protocols, m11-execution | P05/P07 | A deterministic feed replay and an execution scheduler with cost decomposition. |
| Phase 5 · ML, law and judgment | 27-36 | m07-ml, m09-legal-regulatory, m15-paper-reading, m16-communication, m17-psychology | P09/P10 | A model card, a kill-switch drill, a post-mortem and a five-minute defense of the whole system. |

## Implementation priorities

| # | Priority | Status | Detail |
|---|---|---|---|
| 1 | Implement project code | started | P01-P05 and P11 are implemented with tests and reports; P06-P10 have executable specifications and runbooks. P06 is the next build. |
| 2 | Add a complete test suite | started | P01 and P11 have Python and C++ tests plus cross-language byte comparisons. P02-P05 have deterministic unit tests. App tests and CI wiring cover both surfaces. |
| 3 | Add statistical validation modules | implemented | Multiple testing, purged walk-forward, probabilistic/deflated Sharpe, cost/capacity and negative-result logging live in P02. |
| 4 | Add state schema and migration | planned | Version every local store, write forward migrations and test old snapshots before adding more local data. |
| 5 | Improve app observability | planned | Health, state, feed, search, backup and error diagnostics with a redacted export. |
| 6 | Add fixed-income and FX modules | implemented | P03 bootstraps and reprices a curve with DV01 and key-rate risk; P04 implements CIP, basis, carry, triangular checks and commodity carry. |
| 7 | Add implementation runbooks | implemented | P01-P11 have setup, test, benchmark, profile, clean, reproduce, analyze, present and post-mortem sections; P01-P05 and P11 also have generated reports. |

## Twenty highest-value additions

| # | Topic | Where | Status |
|---|---|---|---|
| 1 | Multiple-testing and deflated significance | Gate V / P02 | implemented |
| 2 | Purged and embargoed validation | Gate V / P02 | implemented |
| 3 | Fixed income and yield curves | m03 / P03 | implemented |
| 4 | FX and cross-currency basis | m04 / P04 | implemented |
| 5 | Credit and counterparty risk | m05 / P08 | specified |
| 6 | Protocol engineering | m10 / P07 | specified |
| 7 | Exchange matching and order lifecycle | m10 / P01 | implemented |
| 8 | Execution cost and capacity analysis | m11 / P05 | implemented |
| 9 | Numerical methods for PDEs and Monte Carlo | m06 / P06 | specified |
| 10 | Causal and robust machine learning | m07 / P09 | specified |
| 11 | Project and model failure logs | Gate V / P02 | started |
| 12 | Alternative-data governance | m18 / m09 | specified |
| 13 | Clock, timestamp, packet-loss and replay correctness | m18 / P11 | implemented |
| 14 | P&L attribution | m06 / P06 | specified |
| 15 | Pre-mortem and post-mortem exercises | m16 / P10 | specified |
| 16 | Interview communication drills | m16 | specified |
| 17 | Legal and compliance boundaries | m09 | specified |
| 18 | Distributed systems and failover | m10 / P07 | specified |
| 19 | Measurement and statistical benchmarking | m13 / P01 | started |
| 20 | Reproducibility and data lineage | m18 / P11 | implemented |

## Repository commands

```bash
python tools/build_curriculum.py        # regenerate this page, curriculum.json and module pages
python tools/verify_curriculum.py       # structural, coverage and LF checks
python -m unittest discover -s tests     # Python project and app-pipeline tests
node --test tests/js                     # state-migration tests
```

C++23 build and test commands live in each project runbook. The canonical P01 command is:

```bash
cmake -S curriculum/projects/P01-order-book/cpp -B build/p01 -DCMAKE_BUILD_TYPE=Release
cmake --build build/p01 --parallel
ctest --test-dir build/p01 --output-on-failure
```

## Coverage

See [COVERAGE.md](COVERAGE.md) for the module-by-module topic and invariant counts, and the mapping from the original seventeen knowledge domains to this build.
