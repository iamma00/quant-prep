"""Command line entry points for the fixed-income project."""

from __future__ import annotations

import argparse

from .curve import bootstrap, sample_instruments
from .report import build_report, write_report


def command_report(args: argparse.Namespace) -> int:
    report = build_report()
    write_report(report, args.out, args.json)
    print(f"max_reprice_error_bps={report.payload['max_reprice_error_bps']:.3e}")
    print(f"wrote {args.out}" + (f" and {args.json}" if args.json else ""))
    return 0


def command_curve(args: argparse.Namespace) -> int:
    result = bootstrap(sample_instruments())
    print("tenor,df,zero,forward_1y")
    for row in result.curve.table():
        print(f"{row['tenor']:.6f},{row['df']:.8f},{row['zero']:.6f},{row['forward']:.6f}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fixedincome", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    report = sub.add_parser("report", help="build the curve and risk report")
    report.add_argument("--out", default="reports/curve-report.md")
    report.add_argument("--json", default="reports/curve-report.json")
    report.set_defaults(func=command_report)

    curve = sub.add_parser("curve", help="print the bootstrapped curve")
    curve.set_defaults(func=command_curve)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
