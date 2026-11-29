# M15 · Paper reading and scientific literacy

**Stage:** Validation gate  
**Project:** P02 · Research validation harness  
**Prerequisites:** Validation gate: before any model or ML  
**Topics:** 37 · **Invariants:** 5

## Why this module exists

A paper is a claim, not an instruction. The job is to find the population, the implementation, the dependence structure and the reason the result might not survive contact with costs.

## Topics

### Claim and design

- Identify claim
- Identify population
- Identify outcome
- Identify treatment or signal
- Identify data start and end
- Identify universe
- Identify sample selection
- Identify survivorship treatment
- Identify rebalance date
- Identify trading implementation
- Identify holding period

### Statistics and robustness

- Identify costs
- Identify benchmark
- Identify covariance treatment
- Identify standard errors
- Identify clustering
- Identify multiple testing
- Identify dependence
- Identify outliers
- Identify tiny subsamples
- Identify regime shifts
- Identify alternative explanations
- Identify the null
- Identify what would falsify the claim

### Implementation and economics

- Identify implementation feasibility
- Identify capacity
- Identify data latency
- Identify transaction cost
- Identify whether the result is economic or merely statistical

### Evidence and replication

- Identify whether code or replication data exists
- Identify whether the claim has been independently replicated
- Identify whether the authors disclose failures
- Identify whether the explanation is post hoc
- Identify funding or conflict of interest
- Summarize in five sentences
- Attempt replication before believing
- Add the paper to a failed-evidence log

## Invariants you must be able to state

1. A summary separates the claim from the evidence and from the interpretation.
2. A replication attempt uses the same universe and a defensible cost model.
3. A failed replication is recorded with the reason, not deleted.
4. A paper's economic significance is tested after costs and capacity.
5. A post-hoc explanation is labelled as such.

## Build

Read one paper per week with the 30-question template; replicate one result and write a failed-evidence entry if it does not survive.

## Financial interpretation

Research is a survival process. The failed-evidence log is more valuable than the list of papers you liked.

## Evidence

- Project: [P02 · Research validation harness](../projects/P02-validation/README.md)
- Stack: Python 3.12+, stdlib only
- Definition of done:
  - Every split is disjoint and respects purge/embargo.
  - Multiple-testing corrections match reference calculations.
  - Deflated Sharpe decreases as the trial count rises.
  - A negative result can be appended, validated and reproduced.

## Next step

Continue with [M16 · Oral and written quant communication](m16-oral-and-written-quant-communication.md).
