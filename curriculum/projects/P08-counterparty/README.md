# P08 · Counterparty exposure and CVA engine

**Status: planned.** This is the project brief and the acceptance contract.

Credit risk is where the mathematics meets the contract. A CVA number is only as good as its netting set, its collateral agreement and its exposure simulation. This project builds all three explicitly.

## Why this project

M05 covers credit and counterparty risk. The failure mode this project prevents is a CVA that looks precise but assumes away the clauses that matter:

- netting only inside a legally enforceable set;
- collateral with thresholds, minimum transfer amounts and haircuts;
- close-out conventions;
- wrong-way risk as a named scenario, not a footnote.

## Scope

| Component | Requirement |
|---|---|
| Exposure simulation | Risk-factor paths, trade valuation, netting sets |
| Current exposure | `max(V, 0)` per netting set |
| PFE | Quantile of future exposure at a horizon |
| Collateral | Threshold, MTA, haircut, margin period of risk |
| CVA | Discounted expected loss with recovery and default probability |
| Wrong-way risk | Correlation between exposure and counterparty spread |
| Stress | Spread widening, collateral dispute, close-out delay |

## Proposed layout

```
P08-counterparty/
  python/credit/
    trades.py             swaps, forwards, options and their cash flows
    exposure.py           path simulation and netting
    collateral.py         CSA terms and margin call sequence
    cva.py                CVA, DVA and simplifications
    stress.py             spread, exposure and collateral scenarios
    report.py
    cli.py
```

## Mathematics

CVA for a netting set:

```
CVA = (1 − R) Σ E[EE(t_i) · 1{τ ∈ (t_{i−1}, t_i]}] · DF(t_i)
```

with `EE(t) = E[max(V(t), 0)]`, recovery `R` and default time `τ`. Under independence between exposure and default, the expectation factorises into `EE(t_i) · PD(t_{i−1}, t_i)`.

Collateralised exposure:

```
E_coll(t) = max(V(t) − C(t), 0),  C(t) = collateral held
```

with margin calls triggered by exposure above the threshold plus MTA, and a margin period of risk before collateral is delivered.

## Conventions that must be explicit

- Close-out: netted, collateralised, at mid or at bid/offer.
- Netting set membership and enforceability.
- Collateral eligibility, haircut and rehypothecation.
- Interest on collateral and dispute resolution.
- Default probability source: CDS spread, rating transition or internal model.
- Recovery assumption and seniority.

A number without these conventions is not comparable to any other CVA number.

## Wrong-way risk

Two named scenarios:

1. **General wrong-way risk:** counterparty spread widens when the market moves against the counterparty, increasing exposure at the same time as default probability.
2. **Specific wrong-way risk:** the exposure is directly linked to the counterparty (e.g. equity swap on the counterparty's own stock).

The project reports CVA under independence and under a stressed correlation, and shows the direction and magnitude of the difference.

## Quick start (target)

```bash
cd curriculum/projects/P08-counterparty
PYTHONPATH=python python -m credit report \
  --out reports/credit-report.md \
  --json reports/credit-report.json
```

## Tests (target)

- Exposure is non-negative and zero for a fully collateralised, in-the-money position within the threshold.
- PFE is monotone in confidence level and horizon.
- CVA increases with spread, exposure and horizon; decreases with recovery.
- Collateral reduces CVA but not to zero because of the margin period of risk.
- Netting reduces CVA relative to a sum of standalone trades.
- Wrong-way correlation increases CVA.
- Stress scenarios move in the expected direction.
- Report determinism.

## Definition of done

- [ ] Netting and collateral conventions are explicit.
- [ ] Wrong-way risk is a named scenario.
- [ ] CVA moves in the expected direction under spread and exposure shocks.
- [ ] The margin call sequence is simulated and reported.
- [ ] One deliberately mis-specified netting set is rejected.
- [ ] Runbook reproduced from a clean checkout.

## What this project will not do

- No full Monte Carlo of a production portfolio.
- No regulatory capital, IMM or SA-CVA.
- No xVA desk, FVA, MVA or KVA.
- No legal review of netting enforceability.

## Exercises

1. Add a second counterparty and a netting set that spans both, then show the effect of set membership.
2. Add a collateral dispute that delays delivery by five days.
3. Calibrate default probability from a CDS curve and compare with a flat assumption.
4. Add a Gaussian copula between exposure and default and report CVA sensitivity.
5. Add a close-out at bid/offer and compare with mid.
6. Build a CVA VaR and a stress test table.

## Read next

- M05 for the credit and counterparty topics.
- P03 for curve discounting.
- P06 for derivative valuation.
- P10 for incident command when a counterparty limit is breached.
