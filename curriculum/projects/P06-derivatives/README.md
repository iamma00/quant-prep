# P06 · Derivatives pricing and calibration workbench

**Status: planned.** This is the project brief. The acceptance criteria are fixed; the implementation lands in the next phase.

A single option price is easy to produce and hard to trust. This project builds the same price four ways and makes them agree in a limit, then calibrates a surface and checks that the surface is arbitrage-free.

## Why this project

M02 teaches the stochastic derivation and M06 teaches the implementation. P06 is where the two meet:

- A closed form is a check, not the product.
- A Monte Carlo without a confidence interval and a convergence order is an anecdote.
- A calibrated surface without calendar and butterfly checks is a fitting exercise, not a model.
- A delta-hedged P&L without attribution cannot tell you whether the model or the hedge failed.

## Scope

| Component | Method | Acceptance |
|---|---|---|
| European call/put | Black-Scholes closed form | Put-call parity to machine precision |
| European call/put | Monte Carlo under GBM | Price inside the confidence interval; variance reduction reduces it |
| European call/put | Crank-Nicolson PDE | Converges at second order in space and time |
| European call/put | Fourier/COS | Agrees with the closed form to `1e-10` |
| American put | Binomial / Longstaff-Schwartz | Early-exercise boundary monotone in spot |
| Implied volatility | Robust solver | Roundtrip `price → vol → price` to `1e-12` |
| Surface | Parametric or SVI fit | Calendar and butterfly checks pass |
| Hedging | Delta-hedged P&L | Attributed to gamma, vega, theta and funding |

## Proposed layout

```
P06-derivatives/
  python/pricing/
    black_scholes.py      closed form, greeks, implied vol
    monte_carlo.py        GBM paths, antithetic and control variates
    pde.py                Crank-Nicolson with boundary conditions
    fourier.py            characteristic function and COS method
    american.py           binomial and Longstaff-Schwartz
    surface.py            calibration, interpolation, arbitrage checks
    pnl.py                delta-hedged P&L attribution
    report.py
    cli.py
  cpp/                    optional: PDE and Monte Carlo kernels
  tests/                  in the repository test suite
  reports/
```

## Mathematics

Under the risk-neutral measure:

```
dS = (r − q) S dt + σ S dW
```

Black-Scholes:

```
C = S e^(−qT) N(d1) − K e^(−rT) N(d2)
d1 = [ln(S/K) + (r − q + σ²/2)T] / (σ√T),  d2 = d1 − σ√T
```

The PDE is

```
∂V/∂t + ½σ²S² ∂²V/∂S² + (r − q)S ∂V/∂S − rV = 0
```

with terminal condition `V(S,T) = payoff(S)`. Crank-Nicolson averages explicit and implicit steps and is unconditionally stable for the diffusion equation; the log-price grid removes the `S²` coefficient and improves accuracy near `S = 0`.

The COS method writes the price as a Fourier-cosine expansion of the characteristic function over a truncated domain. For GBM the characteristic function is known, so the method is fast and spectrally accurate.

## Calibration and arbitrage checks

Fit implied volatilities across strikes and maturities with weights from bid/offer. Checks:

- **Calendar:** total implied variance `σ²T` is non-decreasing in `T` at fixed moneyness.
- **Butterfly:** the risk-neutral density implied by the second strike derivative is non-negative; discrete check on call prices `C(K−) − 2C(K) + C(K+) >= 0`.
- **Monotonicity:** call prices decrease in strike; put prices increase.
- **Bounds:** `max(S e^(−qT) − K e^(−rT), 0) <= C <= S e^(−qT)`.

A failed check is a rejection, not a warning to be suppressed.

## Delta-hedged P&L

Over a small step, the P&L of a delta-hedged option is approximately

```
dP&L ≈ ½ Γ (dS² − σ²S²dt) + ν dσ + Θ dt − funding
```

The project reports each term separately on a simulated path. The residual should be small; a large residual means a missing term or a hedge error.

## Quick start (target)

```bash
cd curriculum/projects/P06-derivatives
PYTHONPATH=python python -m pricing report \
  --out reports/pricing-report.md \
  --json reports/pricing-report.json
```

## Tests (target)

- Closed form against a known reference set.
- Put-call parity.
- Monte Carlo bias and confidence-interval coverage.
- PDE convergence order on a refined grid.
- COS versus closed form across strikes.
- Implied-vol roundtrip including deep wings.
- American price bounds and monotonicity in spot.
- Surface arbitrage checks pass on a clean surface and fail on a deliberately broken one.
- P&L attribution residual below tolerance.
- Report determinism.

## Definition of done

- [ ] At least three methods agree in a limiting case.
- [ ] Confidence intervals and convergence orders are reported.
- [ ] Surface passes calendar and butterfly checks.
- [ ] Delta-hedged P&L is attributed to gamma, vega, theta and funding.
- [ ] One deliberately broken surface is rejected by the checks.
- [ ] Runbook reproduced from a clean checkout.

## What this project will not do

- No stochastic volatility or jump calibration beyond a named extension.
- No American Monte Carlo for multi-factor products.
- No credit, funding or collateral valuation adjustments (P08 covers CVA).
- No production risk engine or intraday recalibration.

## Exercises

1. Add a Heston characteristic function and price with COS; calibrate to a synthetic surface.
2. Add a local-volatility Dupire calibration and compare the implied surface.
3. Replace the binomial tree with a finite-difference American solver and compare the exercise boundary.
4. Add a variance-reduction study: antithetic, control variate, importance sampling.
5. Add a jump-diffusion model and show how the short-dated smile changes.
6. Build a P&L explain that reconciles to `1e-6` on a simulated path.

## Read next

- M02 for the stochastic derivation.
- M06 for the pricing implementation topics.
- P03 for curve discounting.
- P08 for counterparty valuation adjustments.
