# Validation report · synthetic search demonstration

This report is generated from `P02-validation` and is deliberately reproducible. It searches zero-signal strategies, selects the best in-sample result, and then applies the same gate a real strategy must pass.

## Claim under test

The best of **200** zero-signal trials has an annualised Sharpe of **1.62** over **1000** observations. Is that evidence of an edge?

## Design

- Observations: 1000
- Trials searched: 200
- Walk-forward folds: 11 (purge=5, embargo=5)
- Best trial: periodic SR 0.1019, annualised SR 1.6174

## Result

| Metric | Value |
|---|---:|
| Best annualised Sharpe | 1.617 |
| Probabilistic Sharpe vs zero | 0.9993 |
| Expected max Sharpe from 200 trials | 0.0874 |
| Deflated Sharpe probability | 0.6758 |
| Break-even cost | 49.55 bps |
| Decision | **reject** |

The probabilistic Sharpe is high because it asks only whether the selected trial is different from zero. The deflated Sharpe is the relevant number: it asks whether the best result survives the search that produced it.

## Walk-forward splits

| Fold | Train start | Train end | Test start | Test end | Train n | Test n |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 246 | 252 | 314 | 247 | 63 |
| 1 | 63 | 309 | 315 | 377 | 247 | 63 |
| 2 | 126 | 372 | 378 | 440 | 242 | 63 |
| 3 | 189 | 435 | 441 | 503 | 237 | 63 |
| 4 | 252 | 498 | 504 | 566 | 232 | 63 |
| 5 | 320 | 561 | 567 | 629 | 227 | 63 |
| 6 | 383 | 624 | 630 | 692 | 227 | 63 |
| 7 | 446 | 687 | 693 | 755 | 227 | 63 |
| … | | | | | | |
*3 more folds omitted from the printed table.*

Every training index ends at least `purge` samples before the test block. The embargo removes post-test observations from later training windows.

## Cost sensitivity

| Cost (bps) | Annual return | Net Sharpe |
|---:|---:|---:|
| 0.0 | 0.2497 | 1.617 |
| 1.0 | 0.2447 | 1.585 |
| 2.0 | 0.2396 | 1.552 |
| 5.0 | 0.2245 | 1.454 |
| 10.0 | 0.1993 | 1.291 |

## Capacity sensitivity

| AUM ($m) | Effective cost (bps) | Annual return | Net Sharpe |
|---:|---:|---:|---:|
| 10 | 6.0 | 0.2195 | 1.422 |
| 100 | 51.0 | -0.0073 | -0.047 |
| 500 | 251.0 | -1.0153 | -6.576 |
| 1000 | 501.0 | -2.2753 | -14.737 |

## Multiple-testing illustration

| Method | Rejected | Tested | Threshold |
|---|---:|---:|---:|
| bonferroni | 0 | 20 | 0.0025 |
| holm | 0 | 20 | 0.0500 |
| benjamini-hochberg | 0 | 20 | 0.0000 |

## Conclusion

**REJECT.** The selected trial does not clear the deflated-Sharpe gate. This is the expected result for a search over pure noise, and it is the reason the validation gate exists. A real strategy must add out-of-sample evidence, a cost model estimated from fills, a capacity estimate and a retained negative-result entry.

## Reproduce

```bash
PYTHONPATH=curriculum/projects/P02-validation/python python -m validation report --trials 200 --observations 1000 --seed 12345
```
