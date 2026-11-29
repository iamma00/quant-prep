from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from _paths import ROOT  # noqa: F401

from validation import (
    EvidenceEntry,
    NegativeResultLog,
    all_corrections,
    assert_no_leakage,
    benjamini_hochberg,
    bonferroni,
    break_even_cost_bps,
    capacity_scenarios,
    cost_sensitivity,
    deflated_sharpe_ratio,
    expected_max_sharpe,
    holm,
    min_track_record_length,
    net_returns,
    periodic_sharpe,
    probabilistic_sharpe_ratio,
    purged_walk_forward,
    sharpe_ratio,
)
from validation.report import build_report


class SplitTests(unittest.TestCase):
    def test_rolling_walk_forward_has_purge_gap(self) -> None:
        folds = purged_walk_forward(500, 100, 50, purge=5, embargo=5, test_step=50)
        self.assertGreater(len(folds), 0)
        assert_no_leakage(folds, 5, 5)
        for fold in folds:
            self.assertGreaterEqual(fold.test_start - fold.train_end, 5)
            self.assertLess(fold.train_end, fold.test_start)

    def test_expanding_window_is_contiguous(self) -> None:
        folds = purged_walk_forward(300, 10, 30, purge=2, embargo=3, expanding=True, test_step=40)
        assert_no_leakage(folds, 2, 3)
        self.assertEqual(folds[0].train_start, 0)

    def test_embargo_removes_post_test_samples(self) -> None:
        folds = purged_walk_forward(200, 10, 10, purge=0, embargo=4, expanding=True, test_step=20)
        assert_no_leakage(folds, 0, 4)
        for previous, current in zip(folds, folds[1:]):
            blocked = set(range(previous.test_end + 1, previous.test_end + 1 + 4))
            self.assertFalse(blocked & set(current.train))

    def test_invalid_parameters(self) -> None:
        with self.assertRaises(ValueError):
            purged_walk_forward(10, 5, 5, purge=-1)
        with self.assertRaises(ValueError):
            purged_walk_forward(10, 5, 6, test_step=5)
        with self.assertRaises(ValueError):
            purged_walk_forward(10, 20, 5)


class MultipleTestingTests(unittest.TestCase):
    P = [0.01, 0.02, 0.03, 0.04, 0.05]

    def test_bonferroni(self) -> None:
        result = bonferroni(self.P, 0.05)
        for actual, expected in zip(result.adjusted, (0.05, 0.1, 0.15, 0.2, 0.25)):
            self.assertAlmostEqual(actual, expected)
        self.assertEqual(result.rejected, (True, False, False, False, False))

    def test_holm(self) -> None:
        result = holm(self.P, 0.05)
        self.assertEqual(result.adjusted[0], 0.05)
        self.assertEqual(result.rejected[0], True)
        self.assertEqual(result.rejected[1:], (False, False, False, False))

    def test_benjamini_hochberg(self) -> None:
        result = benjamini_hochberg(self.P, 0.05)
        for actual in result.adjusted:
            self.assertAlmostEqual(actual, 0.05)
        self.assertTrue(all(result.rejected))

    def test_corrections_reject_fewer_than_uncorrected(self) -> None:
        pvalues = [0.04, 0.04, 0.04, 0.04, 0.04]
        uncorrected = sum(value <= 0.05 for value in pvalues)
        for correction in all_corrections(pvalues, 0.05):
            self.assertLessEqual(correction.rejected_count, uncorrected)

    def test_validation(self) -> None:
        with self.assertRaises(ValueError):
            bonferroni([], 0.05)
        with self.assertRaises(ValueError):
            bonferroni([1.2], 0.05)


class SharpeTests(unittest.TestCase):
    def test_sharpe_annualisation(self) -> None:
        returns = [0.01, -0.005, 0.002, 0.004, 0.001]
        daily = sharpe_ratio(returns)
        self.assertAlmostEqual(daily / (252 ** 0.5), periodic_sharpe(returns), places=10)

    def test_probabilistic_sharpe_increases_with_sample(self) -> None:
        short = probabilistic_sharpe_ratio(0.1, 100)
        long = probabilistic_sharpe_ratio(0.1, 1_000)
        self.assertLess(short, long)

    def test_deflated_sharpe_falls_with_more_trials(self) -> None:
        trial_sharpes = [(-0.1 + 0.01 * index) for index in range(50)]
        small = deflated_sharpe_ratio(0.12, 1_000, 2, trial_sharpes=trial_sharpes)
        large = deflated_sharpe_ratio(0.12, 1_000, 1_000, trial_sharpes=trial_sharpes)
        self.assertLess(large.psr, small.psr)
        self.assertGreater(large.benchmark_sr, small.benchmark_sr)

    def test_expected_max_sharpe(self) -> None:
        self.assertEqual(expected_max_sharpe(1, 0.1), 0.0)
        self.assertGreater(expected_max_sharpe(100, 0.1), expected_max_sharpe(10, 0.1))

    def test_min_track_record(self) -> None:
        self.assertGreater(min_track_record_length(0.1), 2)


class CostTests(unittest.TestCase):
    def test_zero_cost_is_identity(self) -> None:
        gross = [0.01, -0.005, 0.003]
        turnover = [0.2, 0.1, 0.3]
        self.assertEqual(net_returns(gross, turnover, 0.0), gross)

    def test_higher_cost_lowers_net(self) -> None:
        gross = [0.01, -0.005, 0.003]
        turnover = [0.2, 0.1, 0.3]
        low = cost_sensitivity(gross, turnover, [1.0])[0]
        high = cost_sensitivity(gross, turnover, [10.0])[0]
        self.assertLess(high["annual_return"], low["annual_return"])
        self.assertLess(high["net_sharpe"], low["net_sharpe"])

    def test_break_even_cost(self) -> None:
        gross = [0.001] * 10
        turnover = [0.5] * 10
        self.assertAlmostEqual(break_even_cost_bps(gross, turnover), 20.0)

    def test_capacity_declines_with_aum(self) -> None:
        gross = [0.001, -0.0004, 0.0012, -0.0002, 0.0008, -0.0003, 0.0011, 0.0002, -0.0001, 0.0009]
        turnover = [0.5] * 10
        rows = capacity_scenarios(gross, turnover, [1.0, 100.0], impact_bps_per_million=1.0)
        self.assertLess(rows[1].net_sharpe, rows[0].net_sharpe)


class EvidenceTests(unittest.TestCase):
    def entry(self, identifier: str = "neg-001") -> EvidenceEntry:
        return EvidenceEntry(
            id=identifier,
            date="2026-11-25",
            owner="research",
            title="Momentum variant failed after costs",
            claim="A 20-day momentum variant has a positive net Sharpe.",
            data_snapshot="prices-2026-11-24",
            code_revision="abc1234",
            method="Purged walk-forward, 5-day purge, 10 bps cost",
            result="Net Sharpe 0.12 with a 95% interval crossing zero",
            decision="reject",
            reason="No out-of-sample evidence after costs and turnover",
            tags=("momentum", "costs"),
            metrics={"net_sharpe": 0.12, "turnover": 0.4},
        )

    def test_roundtrip_and_validation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "evidence.jsonl"
            log = NegativeResultLog(path)
            written = log.append(self.entry())
            self.assertEqual(written.id, "neg-001")
            loaded = log.load()
            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0].metrics["net_sharpe"], 0.12)
            self.assertEqual(log.validate(), [])

    def test_duplicate_id_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            log = NegativeResultLog(Path(directory) / "evidence.jsonl")
            log.append(self.entry())
            with self.assertRaises(ValueError):
                log.append(self.entry())

    def test_tampering_breaks_hash(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "evidence.jsonl"
            log = NegativeResultLog(path)
            log.append(self.entry())
            raw = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
            raw["result"] = "Net Sharpe 1.50"
            path.write_text(json.dumps(raw) + "\n", encoding="utf-8")
            errors = log.validate()
            self.assertTrue(any("hash mismatch" in error for error in errors))

    def test_missing_field_and_bad_date(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            log = NegativeResultLog(Path(directory) / "evidence.jsonl")
            payload = self.entry().to_dict()
            payload.pop("data_snapshot")
            payload["hash"] = ""
            with self.assertRaises(ValueError):
                EvidenceEntry.from_dict(payload)
            payload = self.entry().to_dict()
            payload["date"] = "25/11/2026"
            with self.assertRaises(ValueError):
                EvidenceEntry.from_dict(payload)


class ReportTests(unittest.TestCase):
    def test_report_is_deterministic_and_rejects_noise(self) -> None:
        first = build_report(trials=60, observations=500, seed=7)
        second = build_report(trials=60, observations=500, seed=7)
        self.assertEqual(first.to_json(), second.to_json())
        self.assertEqual(first.decision, "reject")
        self.assertLess(first.deflated.psr, 0.95)
        self.assertGreater(first.psr, first.deflated.psr)
        self.assertGreater(first.folds["folds"], 2)
        self.assertLess(first.capacity_rows[-1]["net_sharpe"], first.capacity_rows[0]["net_sharpe"])


if __name__ == "__main__":
    unittest.main()
