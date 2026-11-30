from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from _paths import ROOT

from datapipe import (
    Config,
    build_report,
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
    write_report,
)

P11 = ROOT / "curriculum" / "projects" / "P11-data-pipeline"


class GoldenBundleTests(unittest.TestCase):
    def test_expected_bundles(self) -> None:
        cases = sorted((P11 / "cases").glob("*.csv"))
        self.assertGreaterEqual(len(cases), 4)
        for case in cases:
            expected = P11 / "expected" / (case.stem + ".out")
            self.assertTrue(expected.exists(), f"missing expected bundle for {case.name}")
            with self.subTest(case=case.name):
                result = run_file(case)
                self.assertEqual(check_invariants(result), [])
                self.assertEqual(render_bundle(result), expected.read_text(encoding="utf-8"))

    def test_row_conservation_and_bar_reconciliation(self) -> None:
        for case in sorted((P11 / "cases").glob("*.csv")):
            with self.subTest(case=case.name):
                result = run_file(case)
                self.assertEqual(result.input_rows, len(result.ticks) + len(result.quarantine))
                self.assertEqual(sum(bar.volume for bar in result.bars), sum(t.qty for t in result.ticks))
                self.assertEqual(
                    sum(bar.trade_count for bar in result.bars), len(result.ticks)
                )

    def test_duplicate_policy(self) -> None:
        result = run_file(P11 / "cases" / "02-duplicates.csv")
        self.assertEqual(result.input_rows, 6)
        self.assertEqual(len(result.ticks), 3)
        self.assertEqual(result.reason_counts["DUPLICATE"], 1)
        self.assertEqual(result.reason_counts["DUPLICATE_CONFLICT"], 2)
        self.assertEqual([item.reason for item in result.quarantine], [
            "DUPLICATE",
            "DUPLICATE_CONFLICT",
            "DUPLICATE_CONFLICT",
        ])

    def test_late_policy_and_deterministic_sort(self) -> None:
        result = run_file(P11 / "cases" / "03-late.csv")
        self.assertEqual(len(result.ticks), 4)
        self.assertEqual(result.reason_counts["LATE_EVENT"], 2)
        self.assertEqual([tick.event_id for tick in result.ticks], ["e201", "e202", "e204", "e205"])
        self.assertEqual(
            result.ticks,
            sorted(result.ticks, key=lambda tick: (tick.event_time_ms, tick.event_id)),
        )

    def test_invalid_reasons(self) -> None:
        result = run_file(P11 / "cases" / "04-invalid.csv")
        self.assertEqual(result.input_rows, 12)
        self.assertEqual(len(result.ticks), 3)
        self.assertEqual(len(result.quarantine), 9)
        self.assertEqual(
            result.reason_counts,
            {
                "BAD_PRICE": 1,
                "BAD_QTY": 1,
                "BAD_SIDE": 1,
                "BAD_TIMESTAMP": 1,
                "BAD_VENUE": 1,
                "EVENT_AFTER_INGEST": 1,
                "LATE_EVENT": 1,
                "MALFORMED_ROW": 1,
                "UNKNOWN_SYMBOL": 1,
            },
        )

    def test_empty_tape(self) -> None:
        result = run_pipeline(
            "event_id,event_time_ms,ingest_time_ms,symbol,price_e4,qty,side,venue\n"
        )
        self.assertEqual(result.input_rows, 0)
        self.assertEqual(result.ticks, [])
        self.assertEqual(result.bars, [])
        self.assertEqual(check_invariants(result), [])
        self.assertTrue(render_bundle(result).endswith("END\n"))

    def test_generator_is_deterministic(self) -> None:
        first = generate_csv(300, seed=7)
        second = generate_csv(300, seed=7)
        self.assertEqual(first, second)
        self.assertNotEqual(first, generate_csv(300, seed=8))
        result = run_pipeline(first)
        self.assertEqual(check_invariants(result), [])
        self.assertGreater(result.input_rows, 300)
        self.assertGreaterEqual(result.reason_counts["DUPLICATE"], 2)
        self.assertGreaterEqual(result.reason_counts["LATE_EVENT"], 1)

    def test_manifest_hashes_match_sections(self) -> None:
        result = run_file(P11 / "cases" / "01-clean.csv")
        manifest = json.loads(render_manifest(result))
        self.assertEqual(manifest["hashes"]["ticks_fnv1a64"], fingerprint(render_ticks(result)))
        self.assertEqual(manifest["hashes"]["bars_fnv1a64"], fingerprint(render_bars(result)))
        self.assertEqual(
            manifest["hashes"]["quarantine_fnv1a64"], fingerprint(render_quarantine(result))
        )
        self.assertEqual(manifest["counts"]["input"], result.input_rows)

    def test_custom_policy_changes_bars(self) -> None:
        text = (P11 / "cases" / "01-clean.csv").read_text(encoding="utf-8")
        default = run_pipeline(text)
        coarse = run_pipeline(text, Config(bar_ms=120_000))
        self.assertLess(len(coarse.bars), len(default.bars))
        self.assertEqual(sum(bar.volume for bar in coarse.bars), sum(t.qty for t in coarse.ticks))

    def test_run_outputs_round_trip(self) -> None:
        result = run_file(P11 / "cases" / "03-late.csv")
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "ticks.csv").write_text(render_ticks(result), encoding="utf-8", newline="\n")
            (directory / "bars.csv").write_text(render_bars(result), encoding="utf-8", newline="\n")
            (directory / "quarantine.csv").write_text(
                render_quarantine(result), encoding="utf-8", newline="\n"
            )
            (directory / "manifest.json").write_text(
                render_manifest(result) + "\n", encoding="utf-8", newline="\n"
            )
            manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(
                manifest["hashes"]["ticks_fnv1a64"],
                fingerprint((directory / "ticks.csv").read_text(encoding="utf-8")),
            )

    def test_report_is_deterministic(self) -> None:
        report = build_report(P11 / "cases")
        self.assertEqual(report.payload["totals"]["invariant_failures"], 0)
        self.assertEqual(report.payload["totals"]["nondeterministic"], 0)
        self.assertEqual(report.payload["totals"]["cases"], 4)
        self.assertIn("P11 data pipeline report", report.markdown)
        with tempfile.TemporaryDirectory() as tmp:
            markdown = Path(tmp) / "report.md"
            payload = Path(tmp) / "report.json"
            write_report(report, markdown, payload)
            first = markdown.read_bytes()
            second_payload = json.loads(payload.read_text(encoding="utf-8"))
            self.assertEqual(second_payload["totals"]["accepted"], report.payload["totals"]["accepted"])
            write_report(build_report(P11 / "cases"), markdown, payload)
            self.assertEqual(markdown.read_bytes(), first)


if __name__ == "__main__":
    unittest.main()
