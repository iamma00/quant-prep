"""Deterministic Markdown and JSON report for the P11 data pipeline."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .pipeline import Config, check_invariants, fingerprint, render_bundle, run_file


@dataclass(frozen=True)
class PipelineReport:
    payload: dict[str, Any]
    markdown: str

    def to_json(self) -> str:
        return json.dumps(self.payload, ensure_ascii=True, indent=1, sort_keys=True)


def _case_rows(cases_dir: Path, config: Config) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in sorted(cases_dir.glob("*.csv")):
        result = run_file(path, config)
        errors = check_invariants(result, config)
        first = render_bundle(result, config)
        second = render_bundle(run_file(path, config), config)
        rows.append(
            {
                "case": path.stem,
                "input": result.input_rows,
                "accepted": len(result.ticks),
                "quarantined": len(result.quarantine),
                "bars": len(result.bars),
                "reasons": dict(sorted(result.reason_counts.items())),
                "fingerprint": fingerprint(first),
                "deterministic": first == second,
                "invariants": "pass" if not errors else "fail",
                "errors": errors,
            }
        )
    return rows


def build_report(cases_dir: str | Path, config: Config = Config()) -> PipelineReport:
    directory = Path(cases_dir)
    rows = _case_rows(directory, config)
    totals = {
        "cases": len(rows),
        "input": sum(row["input"] for row in rows),
        "accepted": sum(row["accepted"] for row in rows),
        "quarantined": sum(row["quarantined"] for row in rows),
        "bars": sum(row["bars"] for row in rows),
        "invariant_failures": sum(1 for row in rows if row["invariants"] != "pass"),
        "nondeterministic": sum(1 for row in rows if not row["deterministic"]),
    }
    reasons: dict[str, int] = {}
    for row in rows:
        for reason, count in row["reasons"].items():
            reasons[reason] = reasons.get(reason, 0) + count
    payload = {
        "config": {
            "bar_ms": config.bar_ms,
            "lateness_ms": config.lateness_ms,
            "max_skew_ms": config.max_skew_ms,
            "symbols": list(config.symbols),
        },
        "totals": totals,
        "reasons": dict(sorted(reasons.items())),
        "cases": rows,
    }

    lines = [
        "# P11 data pipeline report",
        "",
        "Deterministic tick ingestion, validation, deduplication, late-data quarantine",
        "and one-minute bar construction. The same cases are replayed by the Python",
        "reference and the C++23 implementation.",
        "",
        "## Configuration",
        "",
        f"- Bar size: {config.bar_ms} ms",
        f"- Allowed lateness: {config.lateness_ms} ms",
        f"- Maximum event/ingest skew: {config.max_skew_ms} ms",
        f"- Symbols: {', '.join(config.symbols)}",
        "",
        "## Totals",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Cases | {totals['cases']} |",
        f"| Input rows | {totals['input']} |",
        f"| Accepted ticks | {totals['accepted']} |",
        f"| Quarantined rows | {totals['quarantined']} |",
        f"| Bars | {totals['bars']} |",
        f"| Invariant failures | {totals['invariant_failures']} |",
        f"| Nondeterministic cases | {totals['nondeterministic']} |",
        "",
        "## Cases",
        "",
        "| Case | Input | Accepted | Quarantined | Bars | Fingerprint | Checks |",
        "| --- | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for row in rows:
        lines.append(
            f"| {row['case']} | {row['input']} | {row['accepted']} | "
            f"{row['quarantined']} | {row['bars']} | `{row['fingerprint']}` | "
            f"{row['invariants']} / {'deterministic' if row['deterministic'] else 'DRIFT'} |"
        )
    lines += [
        "",
        "## Quarantine reasons",
        "",
        "| Reason | Count |",
        "| --- | ---: |",
    ]
    for reason, count in sorted(reasons.items()):
        lines.append(f"| {reason} | {count} |")
    lines += [
        "",
        "## Invariants checked",
        "",
        "- `input = accepted + quarantined` after every run.",
        "- Accepted event IDs are unique and sorted by `(event_time_ms, event_id)`.",
        "- Bar volume and trade count reconcile to accepted ticks.",
        "- OHLC ordering holds; VWAP is the integer rounded notional/volume.",
        "- Every bar start is aligned to the configured bar size.",
        "- Re-running the same input produces the same fingerprint.",
        "",
    ]
    return PipelineReport(payload, "\n".join(lines))


def write_report(
    report: PipelineReport, markdown_path: str | Path, json_path: str | Path
) -> None:
    markdown = Path(markdown_path)
    payload = Path(json_path)
    markdown.parent.mkdir(parents=True, exist_ok=True)
    payload.parent.mkdir(parents=True, exist_ok=True)
    markdown.write_text(report.markdown, encoding="utf-8", newline="\n")
    payload.write_text(report.to_json() + "\n", encoding="utf-8", newline="\n")
