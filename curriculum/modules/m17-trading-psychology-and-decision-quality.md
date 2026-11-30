# M17 · Trading psychology and decision quality

**Stage:** Professional judgment  
**Project:** P10 · Production reliability and incident command  
**Prerequisites:** None  
**Topics:** 49 · **Invariants:** 5

## Why this module exists

Psychology is not motivation. It is the study of predictable decision errors under uncertainty, time pressure and loss. The controls belong in the process, not in a mantra.

## Topics

### Cognitive biases

- Loss aversion
- Base-rate neglect
- Recency bias
- Confirmation bias
- Anchoring
- Survivorship bias
- Outcome bias
- Hindsight bias
- Overconfidence
- Illusion of control
- Hot-hand fallacy
- Gambler's fallacy
- Selection bias
- Narrative bias
- Sunk-cost bias
- Commitment escalation

### Attention and stress

- Attention constraints
- Memory limits
- Decision fatigue
- Stress physiology
- Tilt
- Revenge trading
- Excessive monitoring
- Sleep and cognition
- Performance pressure
- Incentive misalignment
- Risk-seeking after losses

### Process controls

- Pre-commitment
- Stop-loss policy
- Position limits
- Maximum loss policy
- No-verbal-trade discipline
- Decision checklists
- Two-key approval
- Cooling-off periods
- Data snooping

### Review and calibration

- Process grading
- Outcome-neutral feedback
- Debrief timing
- Blame-free review
- Counterfactual review
- Drawdown behavior
- Confidence calibration
- Logging emotional state
- Identifying decision process failures
- Distinguishing analysis failure from execution failure
- Risk of reviewing too quickly
- Mean-reversion intuition
- Bayesian updating

## Invariants you must be able to state

1. A loss is reviewed as a process and as an outcome, separately.
2. A stop is defined before the position, not after the drawdown.
3. A decision log records the information set and the expected distribution.
4. A confidence statement is calibrated against a track record.
5. A cooling-off rule is automatic and cannot be overridden in the moment.

## Build

Keep a decision journal for 30 trades or 30 research decisions; score the process, calibrate confidence and write a pre-mortem for the next drawdown.

## Financial interpretation

The market pays for discipline and charges for narrative. Process controls are cheaper than therapy after the loss.

## Evidence

- Project: [P10 · Production reliability and incident command](../projects/P10-reliability/README.md)
- Stack: Rust, Python, shell
- Definition of done:
  - Kill switch is reachable and tested.
  - Restart is deterministic from durable state.
  - Failover cannot split-brain.
  - Post-mortem separates trigger, root cause and contributing factors.

## Next step

Continue with [M18 · Market data engineering and lineage](m18-market-data-engineering-and-lineage.md).
