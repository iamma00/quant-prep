# M02 · Mathematical finance and stochastic calculus

**Stage:** Probability, stochastic calculus and pricing  
**Project:** P06 · Derivatives pricing and calibration workbench  
**Prerequisites:** M01 · Discrete mathematics, algorithms and coding patterns  
**Topics:** 35 · **Invariants:** 5

## Why this module exists

A pricing model is a measure, a process and a numerical scheme. Skipping the measure makes the code look right while the hedge is wrong. The module is taught in four passes: intuition, stochastic derivation, numerical implementation, financial interpretation.

## The four passes

Every topic is taught in this order:

1. Intuition: what risk is being traded, what is random, what is hedged?
2. Derivation: write the SDE, choose the measure, derive the PDE or expectation.
3. Implementation: discretise, bound the error, verify against a closed form or a second method.
4. Interpretation: explain the hedge, the assumptions that fail, and the P&L attribution.

## Topics

### Probability foundations

- Brownian motion
- Gaussian processes
- Martingales
- Markov processes

### Stochastic calculus

- Ito's lemma
- Ito integrals
- Stochastic differential equations
- Geometric Brownian motion
- Feynman-Kac formula
- PDEs in finance

### Measure change and no-arbitrage

- Girsanov theorem
- Risk-neutral measures
- Equivalent martingale measures
- Radon-Nikodym derivatives
- Change of numeraire
- Forward measures
- No-arbitrage arguments
- Fundamental theorems of asset pricing
- Complete and incomplete markets

### Numerical implementation

- Euler-Maruyama
- Milstein methods
- Weak and strong convergence
- Variance reduction
- Quasi-Monte Carlo
- Longstaff-Schwartz
- Least-squares Monte Carlo
- Backward stochastic differential equations

### Processes and models

- Levy processes
- Jump-diffusion processes
- Stochastic volatility
- Affine term structure models
- Heath-Jarrow-Morton
- Libor Market Model
- Flesaker-Hughston
- Change-point processes

## Invariants you must be able to state

1. Every expectation names the measure and the filtration.
2. A change of numeraire changes the drift, never the economics.
3. A discretisation states strong and weak convergence separately.
4. A Monte Carlo estimate carries a confidence interval and a bias discussion.
5. A model used for hedging is tested on delta-hedged P&L, not only on price fit.

## Build

Price a path-dependent claim with Monte Carlo and a PDE; show convergence, confidence intervals and a hedging attribution.

## Financial interpretation

The same mathematics prices a barrier, a swaption, a variance swap and a counterparty exposure. The interpretation changes; the measure discipline does not.

## Evidence

- Project: [P06 · Derivatives pricing and calibration workbench](../projects/P06-derivatives/README.md)
- Stack: Python, C++ optional
- Definition of done:
  - At least three methods agree in a limiting case.
  - Confidence intervals and convergence orders are reported.
  - Surface passes calendar and butterfly checks.
  - Delta-hedged P&L is attributed to gamma, vega, theta and funding.

## Next step

Continue with [M03 · Fixed income and yield curves](m03-fixed-income-and-yield-curves.md).
