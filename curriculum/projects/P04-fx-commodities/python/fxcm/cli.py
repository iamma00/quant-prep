"""Command line entry points for the FX and commodity project."""

from __future__ import annotations

import argparse

from .fx import carry_table, CarryPair
from .report import build_report, write_report


def command_report(args: argparse.Namespace) -> int:
    report = build_report()
    write_report(report, args.out, args.json)
    print(f"eur_basis_bp={report.payload['eur_basis']['implied_basis_bp']:+.3f}")
    print(f"wrote {args.out}" + (f" and {args.json}" if args.json else ""))
    return 0


def command_cip(args: argparse.Namespace) -> int:
    rows = carry_table(
        [
            CarryPair("EUR/USD", 1.0850, 0.045, 0.030, 1.0, 0.0),
            CarryPair("USD/JPY", 150.00, 0.045, 0.005, 1.0, 0.0),
            CarryPair("USD/BRL", 5.4000, 0.045, 0.110, 1.0, -50.0),
        ]
    )
    print("pair,spot,forward,hedged_return")
    for row in rows:
        print(f"{row['name']},{row['spot']},{row['forward']:.6f},{row['hedged_return']:.8f}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fxcm", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    report = sub.add_parser("report", help="build the FX and commodity report")
    report.add_argument("--out", default="reports/fx-report.md")
    report.add_argument("--json", default="reports/fx-report.json")
    report.set_defaults(func=command_report)

    cip = sub.add_parser("cip", help="print covered-interest-parity forwards")
    cip.set_defaults(func=command_cip)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
