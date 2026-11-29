# P10 · Production reliability and incident command

**Status: planned.** This is the project brief and the acceptance contract.

Every other project assumes the system is healthy. P10 is about the day it is not: the feed stops, the book is wrong, the kill switch is needed, the primary is gone and someone has to decide, communicate and recover.

## Why this project

M09 covers legal and regulatory constraints, M13 covers operating systems, M14 covers Rust and C++23, and M17 covers decision quality under stress. P10 combines them:

- A kill switch that is reachable, tested and independent of the strategy path.
- A restart that is deterministic from durable state.
- A failover that cannot create two active writers.
- An incident runbook with named roles and decision rights.
- A blame-free post-mortem that separates trigger, root cause and contributing factors.

## Scope

| Component | Requirement |
|---|---|
| Kill switch | Out-of-band, idempotent, audited, tested monthly |
| Durable state | Snapshot plus append-only log, checksummed |
| Restart | Recover to a known sequence, replay and reconcile |
| Failover | Lease with fencing token; single active writer |
| Health checks | Liveness, readiness, correctness invariants |
| Incident roles | Incident commander, operations lead, communications lead, scribe |
| Runbook | Detection, triage, containment, recovery, review |
| Post-mortem | Timeline, impact, trigger, root cause, actions with owners |

## Proposed layout

```
P10-reliability/
  rust/control/           kill switch, leases, health endpoints
  python/drill/           fault injection and drill harness
  state/                  snapshot and log format
  runbooks/               incident-specific runbooks
  drills/                 scheduled drill definitions and evidence
  postmortems/            templates and completed examples
```

## Kill switch

Requirements:

- Reachable without the strategy process, the order gateway or the primary network path.
- Idempotent: pressing it twice is safe.
- Audited: who, when, from where, with what effect.
- Tested on a schedule, with evidence.
- Two-key control for re-enabling, bound to the exact configuration.

The switch has three levels:

1. **Halt new orders** — existing orders may be cancelled.
2. **Cancel all** — cancel every working order and block new ones.
3. **Flatten** — cancel and liquidate according to a pre-agreed policy.

Each level is a separate control with a separate test.

## Restart and reconciliation

On restart:

1. Load the latest snapshot with its sequence.
2. Replay the retained log from that sequence.
3. Verify the state hash against the recorded hash.
4. Reconcile open orders and positions with the venue.
5. Refuse to trade if reconciliation does not match.

Determinism requires the same inputs, the same code and the same ordering. Wall-clock time and hash-map iteration order are banned from state transitions.

## Failover

The split-brain drill:

1. Leader holds a lease with token `n`.
2. Partition the leader from the lease service.
3. Elect a new leader with token `n+1`.
4. Heal the partition.
5. Assert the old leader's writes are rejected and its state is reconciled.

A failover that cannot demonstrate fencing is not a failover; it is a second writer waiting to happen.

## Incident command

Roles:

- **Incident commander** — owns the decision and the timeline; does not debug.
- **Operations lead** — executes recovery.
- **Communications lead** — internal and external updates on a fixed cadence.
- **Scribe** — timestamped record of decisions and evidence.

The first five minutes:

1. Declare the incident and open a channel.
2. State the impact in one sentence.
3. Contain: halt, cancel or flatten as appropriate.
4. Assign roles and a next update time.
5. Preserve evidence before changing state.

## Quick start (target)

```bash
cd curriculum/projects/P10-reliability
python -m drill run --scenario feed-stall --seed 7
python -m drill report --out reports/drill-report.md
```

## Tests and drills (target)

- Kill switch works with the strategy process stopped.
- Kill switch is idempotent and audited.
- Restart from a snapshot plus log reproduces the state hash.
- A truncated log recovers to the last complete record and reports the offset.
- Failover rejects stale writers.
- Reconciliation refuses to trade on a mismatch.
- Incident drill meets the response-time target.
- Post-mortem contains every required section.

## Definition of done

- [ ] Kill switch is reachable and tested.
- [ ] Restart is deterministic from durable state.
- [ ] Failover cannot split-brain.
- [ ] Post-mortem separates trigger, root cause and contributing factors.
- [ ] A full drill is run, timed and evidenced.
- [ ] Runbook reproduced from a clean checkout.

## What this project will not do

- No production exchange connectivity.
- No regulatory notification workflow.
- No 24/7 staffing model.
- No claim that a drill replaces a real incident review.

## Exercises

1. Run the feed-stall drill with the primary process killed and time the recovery.
2. Add a corrupted-log drill and verify the recovery offset.
3. Add a kill-switch drill with the control plane isolated from the strategy.
4. Add a communications drill with a 15-minute update cadence.
5. Write a post-mortem for a drill as if it were real, then red-team it.
6. Add a monthly evidence file that proves the switch was tested.

## Read next

- M09 for legal and regulatory constraints.
- M13 for operating systems and measurement.
- M14 for Rust and C++23 reliability mechanics.
- M17 for decision quality under stress.
- P07 for the protocol and failover mechanics.
