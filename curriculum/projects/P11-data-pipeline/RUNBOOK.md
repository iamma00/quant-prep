# P11 runbook

Setup, test, benchmark, profile, clean, reproduce, analyze, present and
post-mortem for the deterministic data pipeline.

## 0. Prerequisites

- Python 3.12+ (stdlib only).
- C++23 compiler, CMake 3.25+ and CTest for the second implementation.
- No network access is required.

## 1. Setup

```bash
cd curriculum/projects/P11-data-pipeline
export PYTHONPATH="$PWD/python"
python -m datapipe --help
```

For C++:

```bash
cmake -S cpp -B ../../../build/p11 -DCMAKE_BUILD_TYPE=Release
cmake --build ../../../build/p11 --parallel 4
```

The build directory is ignored by Git. Adjust the relative path if you build
from the repository root.

## 2. Test

Python:

```bash
cd curriculum/projects/P11-data-pipeline
PYTHONPATH=python python -m unittest discover -s ../../../tests -p "test_p11*.py" -v
```

C++:

```bash
ctest --test-dir ../../../build/p11 --output-on-failure
```

The two suites must agree on every `expected/*.out` bundle. A failure means the
two implementations diverged or the golden output changed without a policy
decision.

## 3. Benchmark

Use a generated tape rather than a toy case:

```bash
cd curriculum/projects/P11-data-pipeline
PYTHONPATH=python python -m datapipe bench --rows 200000 --iterations 3
python -c "from datapipe import generate_csv; open('cases/generated-200k.csv','w',newline='\\n').write(generate_csv(200000))"
../../../build/p11/bin/p11_bench cases/generated-200k.csv 5
```

Record rows, accepted/quarantined counts, median seconds and rows/second. Run
three times. The Python number is a reference, not a target; the C++ number is
the one to compare across commits.

## 4. Profile

Python:

```bash
python -m cProfile -s cumtime -m datapipe bundle cases/generated-200k.csv > /dev/null
```

Most time should sit in parsing, duplicate lookup, sorting and bar updates. If
report or Markdown code dominates, the benchmark is measuring the wrong path.

C++:

```bash
perf record -g ../../../build/p11/bin/p11_pipeline verify cases/generated-200k.csv
perf report
```

On Windows use Visual Studio's profiler or `perf` from the platform toolchain.
Look for allocation in the row splitter and map lookups before optimizing.

## 5. Clean

```bash
cd curriculum/projects/P11-data-pipeline
rm -rf out
rm -f cases/generated-200k.csv
find . -name __pycache__ -type d -prune -exec rm -rf {} +
rm -rf ../../../build/p11
```

Never hand-edit `expected/*.out`. Regenerate them only after a documented policy
change, and review the diff line by line.

## 6. Reproduce

```bash
cd curriculum/projects/P11-data-pipeline
PYTHONPATH=python python -m datapipe report --cases cases \
  --out reports/pipeline-report.md \
  --json reports/pipeline-report.json
```

Run the report twice and compare hashes. The expected totals are:

| Metric | Value |
| --- | ---: |
| Cases | 4 |
| Input rows | 32 |
| Accepted ticks | 18 |
| Quarantined rows | 14 |
| Bars | 9 |

If a count changes, identify whether the input, the policy or the code changed.
"Do not know yet" is not an acceptable explanation for a data-count change.

## 7. Analyze

For each case, inspect:

- the quarantine reasons and the line numbers;
- the accepted tick ordering around late and out-of-order events;
- bar volume and trade-count reconciliation;
- the manifest fingerprint and max event time;
- duplicate rate and conflict rate as data-quality metrics.

A useful exercise: add one new case with a time-zone or session boundary and
explain why the pipeline does or does not need calendar-aware bars. The current
contract is event-time UTC milliseconds; calendar logic belongs in a later
stage, not in this tape parser.

## 8. Present

Deliver a five-minute explanation:

1. The input contract and why prices are integers.
2. The three failure classes: malformed, duplicate, late.
3. How row conservation and bar reconciliation are proven.
4. The manifest and why a fingerprint is part of lineage.
5. What would change for a partitioned, exactly-once production pipeline.

Show the same bundle from Python and C++ and point at the matching fingerprint.

## 9. Post-mortem

When a run fails, answer:

- **Trigger:** which input row or policy change surfaced the failure?
- **Root cause:** parser, duplicate policy, watermark, bar aggregation or
  manifest writing?
- **Detection:** which invariant or golden test caught it, and how quickly?
- **Impact:** which downstream bars or research results are invalid?
- **Containment:** quarantine the affected partition and freeze downstream use.
- **Prevention:** add a case, an invariant and a CI check, not just a patch.
- **Owner and review date:** who signs off on re-enabling the pipeline?

A data pipeline post-mortem is blameless about people and ruthless about
contracts. If a silent drop was possible, the contract was underspecified.
