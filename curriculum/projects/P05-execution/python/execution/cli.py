"""Command line entry points for the execution project."""

from __future__ import annotations

import argparse

from .report import build_report, write_report
from .schedules import compare_schedules, twap_schedule, u_shape_volume, vwap_schedule
from .simulator import capacity_curve


def command_report(args: argparse.Namespace) -> int:
    report = build_report()
    write_report(report, args.out, args.json)
    best = min(report.payload["schedules"], key=lambda row: row["total"])
    print(f"best={best['name']} total_bps={best['total_bps']:+.2f}")
    print(f"wrote {args.out}" + (f" and {args.json}" if args.json else ""))
    return 0


def command_schedules(args: argparse.Namespace) -> int:
    schedules = [
        twap_schedule(args.target, args.slices),
        vwap_schedule(args.target, u_shape_volume(args.slices)),
    ]
    for row in compare_schedules(schedules):
        print(row)
    return 0


def command_capacity(args: argparse.Namespace) -> int:
    print("participation,cost_bps")
    for row in capacity_curve([0.01, 0.02, 0.05, 0.10, 0.20, 0.30, 0.50]):
        print(f"{row['participation']:.2f},{row['cost_bps']:.4f}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="execution", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    report = sub.add_parser("report", help="build the execution-cost report")
    report.add_argument("--out", default="reports/execution-report.md")
    report.add_argument("--json", default="reports/execution-report.json")
    report.set_defaults(func=command_report)

    schedules = sub.add_parser("schedules", help="print schedule summaries")
    schedules.add_argument("--target", type=float, default=1_000_000.0)
    schedules.add_argument("--slices", type=int, default=20)
    schedules.set_defaults(func=command_schedules)

    capacity = sub.add_parser("capacity", help="print the cost-participation curve")
    capacity.set_defaults(func=command_capacity)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
