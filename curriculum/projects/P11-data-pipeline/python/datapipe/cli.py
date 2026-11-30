"""Command line entry points for the P11 data pipeline."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from .pipeline import (
    Config,
    check_invariants,
    fingerprint,
    generate_csv,
    render_bars,
    render_bundle,
    render_manifest,
    render_quarantine,
    render_ticks,
    run_file,
    run_pipeline,
)
from .report import build_report, write_report


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def command_bundle(args: argparse.Namespace) -> int:
    result = run_file(args.input)
    errors = check_invariants(result)
    if errors:
        for error in errors:
            print(f"INVARIANT {error}", file=sys.stderr)
        return 70
    text = render_bundle(result)
    if args.out:
        _write(Path(args.out), text)
    else:
        sys.stdout.write(text)
    print(
        f"input={result.input_rows} accepted={len(result.ticks)} "
        f"quarantined={len(result.quarantine)} bars={len(result.bars)} "
        f"fingerprint={fingerprint(text)}",
        file=sys.stderr,
    )
    return 0


def command_run(args: argparse.Namespace) -> int:
    result = run_file(args.input)
    errors = check_invariants(result)
    if errors:
        for error in errors:
            print(f"INVARIANT {error}", file=sys.stderr)
        return 70
    out = Path(args.out_dir)
    _write(out / "ticks.csv", render_ticks(result))
    _write(out / "bars.csv", render_bars(result))
    _write(out / "quarantine.csv", render_quarantine(result))
    _write(out / "manifest.json", render_manifest(result) + "\n")
    if args.bundle:
        _write(out / "bundle.txt", render_bundle(result))
    print(
        f"wrote {out} input={result.input_rows} accepted={len(result.ticks)} "
        f"quarantined={len(result.quarantine)} bars={len(result.bars)}"
    )
    return 0


def command_verify(args: argparse.Namespace) -> int:
    result = run_file(args.input)
    errors = check_invariants(result)
    if errors:
        for error in errors:
            print(f"ERROR {error}")
        return 70
    print(
        f"OK input={result.input_rows} accepted={len(result.ticks)} "
        f"quarantined={len(result.quarantine)} bars={len(result.bars)} "
        f"fingerprint={fingerprint(render_bundle(result))}"
    )
    return 0


def command_report(args: argparse.Namespace) -> int:
    report = build_report(args.cases)
    write_report(report, args.out, args.json)
    totals = report.payload["totals"]
    print(
        f"wrote {args.out} and {args.json}: cases={totals['cases']} "
        f"input={totals['input']} accepted={totals['accepted']} "
        f"quarantined={totals['quarantined']} bars={totals['bars']} "
        f"failures={totals['invariant_failures']}"
    )
    return 0


def command_bench(args: argparse.Namespace) -> int:
    text = generate_csv(args.rows, args.seed)
    timings: list[float] = []
    result = run_pipeline(text)
    for _ in range(args.iterations):
        started = time.perf_counter()
        result = run_pipeline(text)
        timings.append(time.perf_counter() - started)
    errors = check_invariants(result)
    if errors:
        for error in errors:
            print(f"INVARIANT {error}", file=sys.stderr)
        return 70
    timings.sort()
    median = timings[len(timings) // 2]
    payload = {
        "rows_generated": args.rows,
        "input_rows": result.input_rows,
        "accepted": len(result.ticks),
        "quarantined": len(result.quarantine),
        "bars": len(result.bars),
        "iterations": args.iterations,
        "median_seconds": round(median, 6),
        "rows_per_second": round(result.input_rows / median) if median else 0,
        "fingerprint": fingerprint(render_bundle(result)),
    }
    print(json.dumps(payload, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="datapipe", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    bundle = sub.add_parser("bundle", help="run a tape and print the canonical bundle")
    bundle.add_argument("input")
    bundle.add_argument("--out")
    bundle.set_defaults(func=command_bundle)

    run = sub.add_parser("run", help="write ticks, bars, quarantine and manifest files")
    run.add_argument("input")
    run.add_argument("--out-dir", default="out")
    run.add_argument("--bundle", action="store_true", help="also write bundle.txt")
    run.set_defaults(func=command_run)

    verify = sub.add_parser("verify", help="run a tape and check invariants")
    verify.add_argument("input")
    verify.set_defaults(func=command_verify)

    report = sub.add_parser("report", help="summarise every case in a directory")
    report.add_argument("--cases", default="cases")
    report.add_argument("--out", default="reports/pipeline-report.md")
    report.add_argument("--json", default="reports/pipeline-report.json")
    report.set_defaults(func=command_report)

    bench = sub.add_parser("bench", help="benchmark the Python pipeline")
    bench.add_argument("--rows", type=int, default=20_000)
    bench.add_argument("--seed", type=int, default=42)
    bench.add_argument("--iterations", type=int, default=3)
    bench.set_defaults(func=command_bench)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
