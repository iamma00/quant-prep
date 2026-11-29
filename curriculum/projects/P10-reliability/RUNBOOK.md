# P10 runbook (planned)

The implementation is not yet in the repository. This runbook fixes setup, test, benchmark, profile, clean, reproduce, analyze, present and post-mortem for drills and real incidents.

## 0. Prerequisites (target)

- Rust stable and Python 3.12+.
- A disposable environment for destructive drills.
- A named incident commander for every drill.

## 1. Setup

```bash
cd curriculum/projects/P10-reliability
cargo build --release
export PYTHONPATH="$PWD/python"
python -m drill --help
```

## 2. Drill catalogue

| Drill | Injection | Pass condition |
|---|---|---|
| Feed stall | stop the feed process | detection < 60 s; containment < 5 min |
| Corrupted log | flip a byte | recovery to the prior record; offset reported |
| Kill switch | press with strategy down | all new orders blocked; audit entry present |
| Failover | partition the leader | stale writer rejected; state reconciled |
| Reconciliation | inject a position mismatch | trading refused until resolved |
| Restart | kill and restart | state hash matches; no duplicate orders |

## 3. Run a drill

```bash
python -m drill run --scenario feed-stall --seed 7
python -m drill report --out reports/drill-report.md --json reports/drill-report.json
```

Record: start time, detection time, containment time, recovery time, evidence hashes and the decision log.

## 4. Test

```bash
cargo test --release
python -m unittest discover -s tests -p "test_p10_*.py" -v
```

## 5. Benchmark

```bash
for seed in 1 2 3 4 5; do
  python -m drill run --scenario feed-stall --seed "$seed"
done
python -m drill report --out reports/benchmark.md --json reports/benchmark.json
```

Record detection, containment and recovery seconds for every run, then report the median and the worst case. A single drill is an anecdote; the worst case is the operating number.

## 6. Profile

```bash
python -m cProfile -s cumtime -m drill run --scenario feed-stall --seed 7
```

Profile the detector, the clock path and the state reconciliation. If report formatting dominates, the drill is measuring presentation rather than detection.

## 7. Clean

```bash
find . -name __pycache__ -type d -prune -exec rm -rf {} +
rm -rf artifacts/scratch reports/benchmark-* reports/profile-*
cargo clean
python -m drill report --out reports/drill-report.md --json reports/drill-report.json
```

Reset the disposable environment after every drill. Never reuse a dirty state for a failover or reconciliation test.

## 8. Analyze

- How long until detection? Until containment? Until recovery?
- Did the kill switch work without the strategy process?
- Did restart reproduce the state hash?
- Did failover produce exactly one writer?
- Was reconciliation authoritative before trading resumed?
- Which decision took longest, and why?
- What evidence was preserved, and what was lost?
- Which action item from the last post-mortem is still open?

## 9. Incident runbook

### First five minutes

1. Declare the incident and open the channel.
2. State impact in one sentence.
3. Contain: halt, cancel or flatten.
4. Assign incident commander, operations, communications and scribe.
5. Set the next update time.
6. Preserve evidence before changing state.

### Communication cadence

- Internal: every 15 minutes, even with no change.
- External: according to the regulatory and client timeline.
- Status format: impact, action, next update, owner.

### Recovery

1. Reconcile positions and open orders.
2. Verify the state hash.
3. Confirm the kill-switch state and the re-enable approvals.
4. Resume in stages: read-only, passive, full.
5. Monitor the first hour against the pre-incident baseline.

## 10. Post-mortem template

```markdown
## Summary
One paragraph: what broke, for how long, and the impact.

## Timeline (UTC)
- HH:MM — event
- HH:MM — detection
- HH:MM — containment
- HH:MM — recovery

## Impact
P&L, risk, clients, regulatory, duration.

## Trigger
The event that started the failure.

## Root cause
The control or invariant that failed.

## Contributing factors
Design, tests, monitoring, staffing, incentives.

## What went well
Detection, containment, communication.

## What was luck
Anything that worked without a control.

## Actions
| Action | Owner | Date | Test that proves it |
|---|---|---|---|

## Evidence
Commit, logs, hashes, replay command.
```

Blame-free does not mean consequence-free. Separate the decision process from the outcome, then hold the actions to a date.

## 11. Ready criteria

- [ ] Every drill in the catalogue has been run and evidenced.
- [ ] Kill switch is reachable with the strategy process stopped.
- [ ] Restart reproduces the state hash.
- [ ] Failover rejects the stale writer.
- [ ] Reconciliation gates trading.
- [ ] Post-mortem contains every required section.
- [ ] Open actions have owners and dates.
