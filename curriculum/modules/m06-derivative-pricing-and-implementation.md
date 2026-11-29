# M06 · Derivative pricing and implementation

**Stage:** Probability, stochastic calculus and pricing  
**Project:** P06 · Derivatives pricing and calibration workbench  
**Prerequisites:** M02 · Mathematical finance and stochastic calculus  
**Topics:** 38 · **Invariants:** 5

## Why this module exists

A pricing library is a collection of numerical methods with domain-specific failure modes. The goal is to choose the method, prove its error behaviour and calibrate it without arbitrage.

## The four passes

Every topic is taught in this order:

1. Intuition: identify the payoff, the risk factors and the hedging instruments.
2. Derivation: write the risk-neutral expectation or PDE and the boundary conditions.
3. Implementation: choose the numerical method, prove convergence and report error.
4. Interpretation: attribute P&L to delta, gamma, vega, theta, funding and counterparty risk.

## Topics

### Monte Carlo

- Monte Carlo confidence intervals
- Control variates
- Antithetic sampling
- Quasi-random sequences
- Variance reduction

### PDE and finite differences

- Finite-difference grids
- Boundary conditions
- Stability and convergence
- Crank-Nicolson
- Alternating direction implicit methods
- PDE calibration

### Transform methods

- Fourier pricing
- FFT methods
- COS methods
- Characteristic functions

### Volatility surfaces

- Market-implied density
- Volatility arbitrage
- Surface arbitrage
- Calendar spread arbitrage
- Butterfly arbitrage
- Volatility skew
- Term structure
- Surface smoothing
- Dupire local volatility
- Jump calibrations
- Stochastic-local hybrid models
- Smile interpolation

### Products and hedging

- Index and single-name correlation
- Dispersion
- Autocallables
- Variance swaps
- Volatility swaps
- Delta-hedged P&L
- Theta, gamma, and Vega attribution
- Model hedging
- Shadow illiquidity
- Counterparty-adjusted valuation
- Funding-adjusted valuation

## Invariants you must be able to state

1. A pricer reproduces a known limit: Black-Scholes, a zero-volatility limit or a no-arbitrage bound.
2. A surface is free of calendar and butterfly arbitrage before it is used for risk.
3. A Monte Carlo standard error is reported with every price and every Greek.
4. A PDE scheme states its stability condition, boundary treatment and grid convergence.
5. A calibration reports parameter stability and the risk it transfers to the hedge.

## Build

Build a pricing workbench with Black-Scholes, Monte Carlo, Crank-Nicolson and a Fourier pricer; calibrate a surface and check arbitrage.

## Financial interpretation

This is where model risk becomes visible: the price is the easy part, the hedge and the calibration are the product.

## Evidence

- Project: [P06 · Derivatives pricing and calibration workbench](../projects/P06-derivatives/README.md)
- Stack: Python, C++ optional
- Definition of done:
  - At least three methods agree in a limiting case.
  - Confidence intervals and convergence orders are reported.
  - Surface passes calendar and butterfly checks.
  - Delta-hedged P&L is attributed to gamma, vega, theta and funding.

## Next step

Continue with [M07 · Advanced machine learning for markets](m07-advanced-machine-learning-for-markets.md).
