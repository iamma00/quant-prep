"""Deterministic market-data pipeline shared by the Python and C++23 writers.

The pipeline is deliberately small but complete enough to teach the parts that
break in production: schema checks, duplicate handling, late data, quarantine,
deterministic ordering, bar aggregation, manifests and reproducible output.

Input is a comma-separated tick tape with the header::

    event_id,event_time_ms,ingest_time_ms,symbol,price_e4,qty,side,venue

Prices are integer ten-thousandths (``price_e4``) and quantities are integers,
so the Python and C++ implementations can produce byte-identical output without
floating-point formatting differences.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

FNV_OFFSET = 14695981039346656037
FNV_PRIME = 1099511628211
MASK64 = (1 << 64) - 1

HEADER = "event_id,event_time_ms,ingest_time_ms,symbol,price_e4,qty,side,venue"
TICKS_HEADER = HEADER
BARS_HEADER = (
    "symbol,bar_start_ms,open_e4,high_e4,low_e4,close_e4,"
    "volume,notional_e4,vwap_e4,trade_count"
)
QUARANTINE_HEADER = "line_no,event_id,reason"


@dataclass(frozen=True)
class Config:
    """Pipeline policy. Defaults are the values used by the golden cases."""

    bar_ms: int = 60_000
    lateness_ms: int = 5_000
    max_skew_ms: int = 1_000
    symbols: tuple[str, ...] = ("BTCUSD", "ETHUSD", "SOLUSD")


@dataclass(frozen=True)
class Tick:
    event_id: str
    event_time_ms: int
    ingest_time_ms: int
    symbol: str
    price_e4: int
    qty: int
    side: str
    venue: str

    def payload(self) -> tuple[str, int, int, str, int, int, str, str]:
        return (
            self.event_id,
            self.event_time_ms,
            self.ingest_time_ms,
            self.symbol,
            self.price_e4,
            self.qty,
            self.side,
            self.venue,
        )


@dataclass(frozen=True)
class Quarantine:
    line_no: int
    event_id: str
    reason: str


@dataclass
class Bar:
    symbol: str
    bar_start_ms: int
    open_e4: int
    high_e4: int
    low_e4: int
    close_e4: int
    volume: int = 0
    notional_e4: int = 0
    trade_count: int = 0

    def add(self, tick: Tick) -> None:
        if self.trade_count == 0:
            self.open_e4 = tick.price_e4
            self.high_e4 = tick.price_e4
            self.low_e4 = tick.price_e4
        else:
            self.high_e4 = max(self.high_e4, tick.price_e4)
            self.low_e4 = min(self.low_e4, tick.price_e4)
        self.close_e4 = tick.price_e4
        self.volume += tick.qty
        self.notional_e4 += tick.price_e4 * tick.qty
        self.trade_count += 1

    @property
    def vwap_e4(self) -> int:
        if self.volume <= 0:
            return 0
        return (self.notional_e4 + self.volume // 2) // self.volume


@dataclass
class Result:
    ticks: list[Tick]
    bars: list[Bar]
    quarantine: list[Quarantine]
    input_rows: int
    max_event_time_ms: int
    reason_counts: dict[str, int] = field(default_factory=dict)


def fnv1a64(data: bytes, seed: int = FNV_OFFSET) -> int:
    value = seed
    for byte in data:
        value ^= byte
        value = (value * FNV_PRIME) & MASK64
    return value


def fingerprint(text: str) -> str:
    return f"{fnv1a64(text.encode('utf-8')):016x}"


def parse_int(value: str) -> int | None:
    """Parse a strict base-10 integer without whitespace or a leading plus."""
    if not value:
        return None
    body = value[1:] if value.startswith("-") else value
    if not body or not body.isascii() or not body.isdigit():
        return None
    try:
        return int(value)
    except ValueError:
        return None


def split_row(line: str) -> list[str]:
    # The tape has no quoted commas. Keeping the parser strict makes malformed
    # input a quarantine case rather than an accidental schema change.
    return line.split(",")


def run_pipeline(text: str, config: Config = Config()) -> Result:
    """Run all stages and return the accepted ticks, bars and quarantine."""
    ticks: list[Tick] = []
    quarantine: list[Quarantine] = []
    reason_counts: dict[str, int] = {}
    seen_payloads: dict[str, tuple[str, ...]] = {}
    input_rows = 0
    max_event_time_ms = 0
    header_seen = False

    def reject(line_no: int, event_id: str, reason: str) -> None:
        quarantine.append(Quarantine(line_no, event_id or "-", reason))
        reason_counts[reason] = reason_counts.get(reason, 0) + 1

    for line_no, raw in enumerate(text.splitlines(), start=1):
        line = raw.rstrip("\r")
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not header_seen and line.strip() == HEADER:
            header_seen = True
            continue
        header_seen = True
        input_rows += 1

        fields = split_row(line)
        event_id = fields[0].strip() if fields else ""
        if len(fields) != 8:
            reject(line_no, event_id, "MALFORMED_ROW")
            continue
        if not event_id:
            reject(line_no, "", "BAD_EVENT_ID")
            continue

        payload = tuple(field.strip() for field in fields)
        previous = seen_payloads.get(event_id)
        if previous is not None:
            reject(line_no, event_id, "DUPLICATE" if previous == payload else "DUPLICATE_CONFLICT")
            continue
        seen_payloads[event_id] = payload

        event_time_ms = parse_int(fields[1])
        ingest_time_ms = parse_int(fields[2])
        if event_time_ms is None or ingest_time_ms is None or event_time_ms < 0 or ingest_time_ms < 0:
            reject(line_no, event_id, "BAD_TIMESTAMP")
            continue
        if event_time_ms > ingest_time_ms + config.max_skew_ms:
            reject(line_no, event_id, "EVENT_AFTER_INGEST")
            continue

        symbol = fields[3].strip()
        if symbol not in config.symbols:
            reject(line_no, event_id, "UNKNOWN_SYMBOL")
            continue

        price_e4 = parse_int(fields[4])
        if price_e4 is None or price_e4 <= 0:
            reject(line_no, event_id, "BAD_PRICE")
            continue

        qty = parse_int(fields[5])
        if qty is None or qty <= 0:
            reject(line_no, event_id, "BAD_QTY")
            continue

        side = fields[6].strip()
        if side not in {"B", "S"}:
            reject(line_no, event_id, "BAD_SIDE")
            continue

        venue = fields[7].strip()
        if not venue:
            reject(line_no, event_id, "BAD_VENUE")
            continue

        if max_event_time_ms and event_time_ms < max_event_time_ms - config.lateness_ms:
            reject(line_no, event_id, "LATE_EVENT")
            continue

        ticks.append(
            Tick(
                event_id=event_id,
                event_time_ms=event_time_ms,
                ingest_time_ms=ingest_time_ms,
                symbol=symbol,
                price_e4=price_e4,
                qty=qty,
                side=side,
                venue=venue,
            )
        )
        max_event_time_ms = max(max_event_time_ms, event_time_ms)

    ticks.sort(key=lambda tick: (tick.event_time_ms, tick.event_id))
    bars_by_key: dict[tuple[str, int], Bar] = {}
    for tick in ticks:
        start = (tick.event_time_ms // config.bar_ms) * config.bar_ms
        key = (tick.symbol, start)
        bar = bars_by_key.get(key)
        if bar is None:
            bar = Bar(tick.symbol, start, tick.price_e4, tick.price_e4, tick.price_e4, tick.price_e4)
            bars_by_key[key] = bar
        bar.add(tick)
    bars = [bars_by_key[key] for key in sorted(bars_by_key)]
    return Result(ticks, bars, quarantine, input_rows, max_event_time_ms, reason_counts)


def run_file(path: str | Path, config: Config = Config()) -> Result:
    return run_pipeline(Path(path).read_text(encoding="utf-8"), config)


def render_ticks(result: Result) -> str:
    lines = [TICKS_HEADER]
    for tick in result.ticks:
        lines.append(
            f"{tick.event_id},{tick.event_time_ms},{tick.ingest_time_ms},"
            f"{tick.symbol},{tick.price_e4},{tick.qty},{tick.side},{tick.venue}"
        )
    return "\n".join(lines) + "\n"


def render_bars(result: Result) -> str:
    lines = [BARS_HEADER]
    for bar in result.bars:
        lines.append(
            f"{bar.symbol},{bar.bar_start_ms},{bar.open_e4},{bar.high_e4},"
            f"{bar.low_e4},{bar.close_e4},{bar.volume},{bar.notional_e4},"
            f"{bar.vwap_e4},{bar.trade_count}"
        )
    return "\n".join(lines) + "\n"


def render_quarantine(result: Result) -> str:
    lines = [QUARANTINE_HEADER]
    for item in result.quarantine:
        lines.append(f"{item.line_no},{item.event_id},{item.reason}")
    return "\n".join(lines) + "\n"


def duplicate_count(result: Result) -> int:
    return result.reason_counts.get("DUPLICATE", 0) + result.reason_counts.get(
        "DUPLICATE_CONFLICT", 0
    )


def render_manifest(result: Result, config: Config = Config()) -> str:
    import json

    ticks_text = render_ticks(result)
    bars_text = render_bars(result)
    quarantine_text = render_quarantine(result)
    payload = {
        "bar_ms": config.bar_ms,
        "counts": {
            "accepted": len(result.ticks),
            "bars": len(result.bars),
            "duplicates": duplicate_count(result),
            "input": result.input_rows,
            "quarantined": len(result.quarantine),
        },
        "hashes": {
            "bars_fnv1a64": fingerprint(bars_text),
            "quarantine_fnv1a64": fingerprint(quarantine_text),
            "ticks_fnv1a64": fingerprint(ticks_text),
        },
        "lateness_ms": config.lateness_ms,
        "max_event_time_ms": result.max_event_time_ms,
        "max_skew_ms": config.max_skew_ms,
        "symbols": list(config.symbols),
    }
    return json.dumps(payload, ensure_ascii=True, separators=(",", ":"), sort_keys=True)


def render_bundle(result: Result, config: Config = Config()) -> str:
    return (
        "TICKS\n"
        + render_ticks(result)
        + "BARS\n"
        + render_bars(result)
        + "QUARANTINE\n"
        + render_quarantine(result)
        + "MANIFEST\n"
        + render_manifest(result, config)
        + "\nEND\n"
    )


def check_invariants(result: Result, config: Config = Config()) -> list[str]:
    errors: list[str] = []
    if result.input_rows != len(result.ticks) + len(result.quarantine):
        errors.append(
            f"row conservation: input={result.input_rows} accepted={len(result.ticks)} "
            f"quarantined={len(result.quarantine)}"
        )
    ids = [tick.event_id for tick in result.ticks]
    if len(ids) != len(set(ids)):
        errors.append("duplicate event_id in accepted ticks")
    if result.ticks != sorted(result.ticks, key=lambda tick: (tick.event_time_ms, tick.event_id)):
        errors.append("accepted ticks are not sorted by (event_time_ms, event_id)")
    if result.ticks and result.max_event_time_ms < max(tick.event_time_ms for tick in result.ticks):
        errors.append("max_event_time_ms is below an accepted event")
    if result.bars != sorted(result.bars, key=lambda bar: (bar.symbol, bar.bar_start_ms)):
        errors.append("bars are not sorted by (symbol, bar_start_ms)")
    if sum(bar.volume for bar in result.bars) != sum(tick.qty for tick in result.ticks):
        errors.append("bar volume does not equal accepted tick volume")
    if sum(bar.trade_count for bar in result.bars) != len(result.ticks):
        errors.append("bar trade_count does not equal accepted tick count")
    for bar in result.bars:
        if bar.trade_count <= 0 or bar.volume <= 0:
            errors.append(f"empty bar {bar.symbol} {bar.bar_start_ms}")
            continue
        if not (bar.low_e4 <= min(bar.open_e4, bar.close_e4) <= max(bar.open_e4, bar.close_e4) <= bar.high_e4):
            errors.append(f"OHLC ordering broken for {bar.symbol} {bar.bar_start_ms}")
        if bar.vwap_e4 != (bar.notional_e4 + bar.volume // 2) // bar.volume:
            errors.append(f"VWAP mismatch for {bar.symbol} {bar.bar_start_ms}")
        if bar.bar_start_ms % config.bar_ms != 0:
            errors.append(f"bar start is not aligned for {bar.symbol} {bar.bar_start_ms}")
    for item in result.quarantine:
        if not item.reason:
            errors.append(f"quarantine row {item.line_no} has no reason")
    return errors


def generate_csv(rows: int = 10_000, seed: int = 42) -> str:
    """Generate a deterministic mixed clean/duplicate/late tape for benchmarks."""
    state = seed & MASK64
    lines = [HEADER]
    base = 1_700_000_040_000
    symbols = ("BTCUSD", "ETHUSD", "SOLUSD")
    previous = ""

    def rand() -> int:
        nonlocal state
        state = (state * 6364136223846793005 + 1442695040888963407) & MASK64
        return state >> 33

    for index in range(rows):
        event_id = f"g{index:08d}"
        event_time = base + index * 10
        if index and index % 193 == 0:
            event_time -= 20_000
        symbol = symbols[rand() % len(symbols)]
        price = 1_000_000 + (rand() % 5000) * 10
        qty = 1 + rand() % 100
        side = "B" if rand() % 2 == 0 else "S"
        row = f"{event_id},{event_time},{event_time + 5},{symbol},{price},{qty},{side},XASE"
        lines.append(row)
        previous = row
        if index and index % 97 == 0:
            lines.append(previous)
    return "\n".join(lines) + "\n"
