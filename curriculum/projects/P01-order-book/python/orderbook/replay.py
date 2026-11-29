"""Deterministic tape replay shared with the C++23 engine.

Tape format (one event per line, comments start with ``#``)::

    A,<order_id>,<B|S>,<price>,<qty>   add a limit order
    C,<order_id>                       cancel the remaining quantity
    M,<order_id>,<price>,<qty>         modify (cancel/replace or decrease)

Output format::

    TRADE,<trade_seq>,<maker_id>,<taker_id>,<price>,<qty>
    BOOK,<event>,<bid_px>,<bid_qty>,<ask_px>,<ask_qty>,<open_orders>,<open_qty>,<traded_qty>
    REJECT,<event>,<code>
    END,<events>,<trades>,<open_orders>,<open_qty>,<traded_qty>,<cancelled_qty>,<checksum>

The checksum is FNV-1a 64-bit over every output line before ``END``, including
the trailing newline. Prices and quantities are integers; no floating point is
allowed anywhere in the replay path.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .engine import BookError, OrderBook

FNV_OFFSET = 14695981039346656037
FNV_PRIME = 1099511628211
MASK64 = (1 << 64) - 1


@dataclass(frozen=True)
class ReplayResult:
    lines: list[str]
    events: int
    trades: int
    open_orders: int
    open_qty: int
    traded_qty: int
    cancelled_qty: int
    checksum: int

    def text(self) -> str:
        return "\n".join(self.lines) + "\n"


def fnv1a64(data: bytes, seed: int = FNV_OFFSET) -> int:
    value = seed
    for byte in data:
        value ^= byte
        value = (value * FNV_PRIME) & MASK64
    return value


def parse_event(line: str) -> tuple[str, list[str]]:
    fields = [field.strip() for field in line.strip().split(",")]
    command = fields[0].upper()
    if command == "A":
        if len(fields) != 5:
            raise BookError("BAD_ARITY", f"add expects 5 fields, got {len(fields)}")
        return "A", fields[1:]
    if command == "C":
        if len(fields) != 2:
            raise BookError("BAD_ARITY", f"cancel expects 2 fields, got {len(fields)}")
        return "C", fields[1:]
    if command == "M":
        if len(fields) != 4:
            raise BookError("BAD_ARITY", f"modify expects 4 fields, got {len(fields)}")
        return "M", fields[1:]
    raise BookError("BAD_COMMAND", fields[0])


def _int(value: str) -> int:
    try:
        return int(value)
    except ValueError as exc:
        raise BookError("BAD_NUMBER", value) from exc


def replay_lines(lines: list[str]) -> ReplayResult:
    book = OrderBook()
    output: list[str] = []
    events = 0
    trade_count = 0

    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        events += 1
        try:
            command, fields = parse_event(line)
            if command == "A":
                order_id = _int(fields[0])
                side = fields[1].upper()
                price = _int(fields[2])
                qty = _int(fields[3])
                trades = book.add(order_id, side, price, qty)
            elif command == "C":
                order_id = _int(fields[0])
                book.cancel(order_id)
                trades = []
            else:
                order_id = _int(fields[0])
                price = _int(fields[1])
                qty = _int(fields[2])
                trades = book.modify(order_id, price, qty)
        except BookError as exc:
            output.append(f"REJECT,{events},{exc.code}")
            trades = []
        else:
            for trade in trades:
                output.append(
                    f"TRADE,{trade.seq},{trade.maker},{trade.taker},{trade.price},{trade.qty}"
                )
                trade_count += 1

        snapshot = book.snapshot()
        output.append(
            "BOOK,"
            f"{events},{snapshot.best_bid},{snapshot.bid_qty},"
            f"{snapshot.best_ask},{snapshot.ask_qty},"
            f"{snapshot.open_orders},{snapshot.open_qty},{snapshot.traded_qty}"
        )
        book.check_invariants()

    checksum = fnv1a64(("\n".join(output) + "\n").encode("ascii") if output else b"")
    final = (
        f"END,{events},{trade_count},{book.open_orders},{book.open_qty},"
        f"{book.traded_qty},{book.cancelled_qty},{checksum:016x}"
    )
    return ReplayResult(
        lines=[*output, final],
        events=events,
        trades=trade_count,
        open_orders=book.open_orders,
        open_qty=book.open_qty,
        traded_qty=book.traded_qty,
        cancelled_qty=book.cancelled_qty,
        checksum=checksum,
    )


def replay_text(text: str) -> ReplayResult:
    return replay_lines(text.splitlines())


def replay_file(path: str | Path) -> ReplayResult:
    return replay_text(Path(path).read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Deterministic workload generator
# ---------------------------------------------------------------------------


def generate_tape(events: int = 2_000, seed: int = 42) -> list[str]:
    """Generate a deterministic mixed add/cancel/modify tape.

    The generator uses a local 64-bit LCG rather than Python's ``random`` so the
    C++ benchmark can reproduce the same event stream if needed.
    """
    state = seed & MASK64
    active: list[int] = []
    lines = ["# generated workload: events=%d seed=%d" % (events, seed)]
    next_id = 1

    def rand() -> int:
        nonlocal state
        state = (state * 6364136223846793005 + 1442695040888963407) & MASK64
        return state >> 33

    for _ in range(events):
        choice = rand() % 100
        if active and choice < 18:
            index = rand() % len(active)
            order_id = active.pop(index)
            lines.append(f"C,{order_id}")
            continue
        if active and choice < 36:
            index = rand() % len(active)
            order_id = active[index]
            price = 10_000 + (rand() % 101) - 50
            qty = 1 + (rand() % 100)
            lines.append(f"M,{order_id},{price},{qty}")
            continue
        side = "B" if rand() % 2 == 0 else "S"
        price = 10_000 + (rand() % 101) - 50
        qty = 1 + (rand() % 100)
        lines.append(f"A,{next_id},{side},{price},{qty}")
        active.append(next_id)
        next_id += 1
    return lines
