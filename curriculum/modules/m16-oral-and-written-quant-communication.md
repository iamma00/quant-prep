# M16 · Oral and written quant communication

**Stage:** Professional judgment  
**Project:** P02 · Research validation harness  
**Prerequisites:** None  
**Topics:** 46 · **Invariants:** 7

## Why this module exists

An uncommunicated result cannot be allocated capital, reviewed or defended. The skill is not presentation polish; it is claim/evidence separation under questioning.

## Topics

### Formats

- Signal memo format
- Trading-idea pitch
- Five-minute project pitch
- Two-minute technical summary
- No-notes project explanation
- Executive summary
- Technical appendix

### Evidence and uncertainty

- Edge explanation
- Failure explanation
- Statistical uncertainty
- Cost assumptions
- Capacity assumptions
- Negative-result explanation
- Risk-limitation explanation
- Assumption register
- Evidence hierarchy
- Claim/evidence separation
- Limitations section
- Alternative-explanation section

### Reviews and incidents

- Backtest critique
- Code walkthrough
- Production incident walkthrough
- Failure log and incident register
- Blameless post-mortem
- Action tracking and follow-up
- Decision log
- Pre-mortem
- Post-mortem
- Research peer review
- Red-team review

### Audience and honesty

- Plain-English translation
- Avoiding overconfidence
- Answering unknown questions honestly
- Saying 'I do not know' correctly
- Using base rates
- Communicating uncertainty numerically
- Presenting P&L
- Defending a trade idea
- Defending a system design
- Defending a research model
- Explaining the same project to different audiences

### Interview drills

- Five-minute project deep dive
- Whiteboard a matching engine
- Critique your own backtest under questioning
- Estimate a market size from first principles
- Explain a failure and what changed

## Invariants you must be able to state

1. Every claim has a number, a sample and a caveat.
2. A negative result is presented with the same clarity as a positive one.
3. An estimate of uncertainty is numerical, not adjectival.
4. A post-mortem separates trigger, root cause, contributing factors and action.
5. Every production incident produces a blameless post-mortem with dated, owned actions.
6. Every interview drill is practised aloud and scored against a rubric.
7. A pitch states what would make the idea wrong.

## Build

Deliver the same P01/P02 result as a two-minute summary, a five-minute pitch and a one-page memo; have a peer red-team the claims.

## Financial interpretation

Capital follows clarity. The ability to explain a failure is part of the ability to manage risk.

## Evidence

- Project: [P02 · Research validation harness](../projects/P02-validation/README.md)
- Stack: Python 3.12+, stdlib only
- Definition of done:
  - Every split is disjoint and respects purge/embargo.
  - Multiple-testing corrections match reference calculations.
  - Deflated Sharpe decreases as the trial count rises.
  - A negative result can be appended, validated and reproduced.

## Next step

Continue with [M17 · Trading psychology and decision quality](m17-trading-psychology-and-decision-quality.md).
