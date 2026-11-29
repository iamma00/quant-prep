"""Command line entry points for the P01 reference engine."""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

from .engine import BookError, OrderBook
from .replay import generate_tape, replay_file, replay_lines, replay_text


def command_replay(args: argparse.Namespace) -> int:
    result = replay_file(args.tape)
    if args.out:
        Path(args.out).write_text(result.text(), encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(result.text())
    print(
        f"events={result.events} trades={result.trades} open={result.open_orders} "
        f"checksum={result.checksum:016x}",
        file=sys.stderr,
    )
    return 0


def command_generate(args: argparse.Namespace) -> int:
    lines = generate_tape(args.events, args.seed)
    path = Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {path} ({len(lines) - 1} events, seed {args.seed})")
    return 0


def command_bench(args: argparse.Namespace) -> int:
    lines = generate_tape(args.events, args.seed)
    timings: list[float] = []
    book = OrderBook()
    started = time.perf_counter()
    for line in lines[1:]:
        t0 = time.perf_counter()
        try:
            fields = line.split(",")
            if fields[0] == "A":
                book.add(int(fields[1]), fields[2], int(fields[3]), int(fields[4]))
            elif fields[0] == "C":
                book.cancel(int(fields[1]))
            else:
                book.modify(int(fields[1]), int(fields[2]), int(fields[3]))
        except BookError:
            pass
        timings.append(time.perf_counter() - t0)
    elapsed = time.perf_counter() - started
    book.check_invariants()
    timings.sort()
    result = {
        "events": len(timings),
        "trades": len(book.trades),
        "seconds": round(elapsed, 6),
        "events_per_second": round(len(timings) / elapsed) if elapsed else 0,
        "mean_us": round(statistics.fmean(timings) * 1e6, 3),
        "p50_us": round(timings[len(timings) // 2] * 1e6, 3),
        "p99_us": round(timings[min(len(timings) - 1, int(len(timings) * 0.99))] * 1e6, 3),
        "max_us": round(timings[-1] * 1e6, 3),
        "checksum": f"{replay_lines(lines).checksum:016x}",
    }
    print(json.dumps(result, indent=2))
    return 0


def command_selftest(_args: argparse.Namespace) -> int:
    result = replay_text("A,1,B,100,10\nA,2,S,100,10\n")
    assert result.trades == 1
    assert result.open_qty == 0
    print("selftest ok")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="orderbook", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    replay = sub.add_parser("replay", help="replay a tape and print canonical output")
    replay.add_argument("tape")
    replay.add_argument("--out")
    replay.set_defaults(func=command_replay)

    generate = sub.add_parser("generate", help="generate a deterministic stress tape")
    generate.add_argument("--events", type=int, default=2_000)
    generate.add_argument("--seed", type=int, default=42)
    generate.add_argument("--out", default="cases/generated.tape")
    generate.set_defaults(func=command_generate)

    bench = sub.add_parser("bench", help="benchmark the reference engine")
    bench.add_argument("--events", type=int, default=20_000)
    bench.add_argument("--seed", type=int, default=42)
    bench.set_defaults(func=command_bench)

    selftest = sub.add_parser("selftest", help="run a minimal smoke test")
    selftest.set_defaults(func=command_selftest)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
