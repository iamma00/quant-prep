"""Command line entry points for the validation harness."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .evidence import NegativeResultLog
from .report import build_report, write_report


def command_report(args: argparse.Namespace) -> int:
    report = build_report(
        trials=args.trials,
        observations=args.observations,
        seed=args.seed,
    )
    write_report(report, args.out, args.json)
    print(f"decision={report.decision} deflated_psr={report.deflated.psr:.4f}")
    print(f"wrote {args.out}" + (f" and {args.json}" if args.json else ""))
    return 0


def command_evidence(args: argparse.Namespace) -> int:
    log = NegativeResultLog(args.log)
    if args.validate:
        errors = log.validate()
        if errors:
            for error in errors:
                print(f"ERROR {error}")
            return 1
        print(f"OK: {args.log} is valid")
        return 0
    summary = log.summary()
    print(json.dumps(summary, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="validation", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    report = sub.add_parser("report", help="build a reproducible validation report")
    report.add_argument("--trials", type=int, default=200)
    report.add_argument("--observations", type=int, default=1_000)
    report.add_argument("--seed", type=int, default=12345)
    report.add_argument("--out", default="reports/validation-report.md")
    report.add_argument("--json", default="reports/validation-report.json")
    report.set_defaults(func=command_report)

    evidence = sub.add_parser("evidence", help="inspect or validate a negative-result log")
    evidence.add_argument("--log", required=True)
    evidence.add_argument("--validate", action="store_true")
    evidence.set_defaults(func=command_evidence)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
