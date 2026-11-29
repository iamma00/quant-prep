from __future__ import annotations

import math
import unittest

from _paths import ROOT  # noqa: F401

from execution import (
    Schedule,
    Slice,
    almgren_chriss_schedule,
    capacity_curve,
    compare_schedules,
    expected_cost_bps,
    pov_schedule,
    schedule_summary,
    simulate,
    twap_schedule,
    u_shape_volume,
    vwap_schedule,
)
from execution.report import build_report, market_path


class ScheduleTests(unittest.TestCase):
    def test_twap_slices_sum_to_target(self) -> None:
        schedule = twap_schedule(1_000_000.0, 20)
        self.assertEqual(len(schedule.slices), 20)
        self.assertAlmostEqual(schedule.total, 1_000_000.0, places=6)
        self.assertAlmostEqual(schedule.slices[0].quantity, 50_000.0, places=6)
        self.assertEqual(schedule.unfilled, 0.0)

    def test_vwap_weights_are_proportional(self) -> None:
        schedule = vwap_schedule(100.0, [1, 2, 3, 4])
        self.assertAlmostEqual(schedule.slices[0].quantity, 10.0, places=9)
        self.assertAlmostEqual(schedule.slices[3].quantity, 40.0, places=9)
        self.assertAlmostEqual(schedule.total, 100.0, places=9)

    def test_pov_caps_at_participation_and_reports_unfilled(self) -> None:
        schedule = pov_schedule(100.0, [10, 10, 10], 0.10)
        self.assertAlmostEqual(schedule.total, 3.0, places=9)
        self.assertAlmostEqual(schedule.unfilled, 97.0, places=9)

    def test_pov_completes_when_capacity_is_sufficient(self) -> None:
        schedule = pov_schedule(10.0, [100, 100], 0.10)
        self.assertAlmostEqual(schedule.total, 10.0, places=9)
        self.assertEqual(schedule.unfilled, 0.0)

    def test_slice_times_are_strictly_increasing(self) -> None:
        schedule = twap_schedule(1.0, 5)
        times = [item.time_fraction for item in schedule.slices]
        self.assertEqual(times, sorted(times))
        self.assertTrue(all(b > a for a, b in zip(times, times[1:])))

    def test_invalid_inputs_raise(self) -> None:
        with self.assertRaises(ValueError):
            twap_schedule(0.0, 3)
        with self.assertRaises(ValueError):
            twap_schedule(1.0, 0)
        with self.assertRaises(ValueError):
            vwap_schedule(1.0, [])
        with self.assertRaises(ValueError):
            pov_schedule(1.0, [10.0], 0.0)
        with self.assertRaises(ValueError):
            pov_schedule(1.0, [-1.0], 0.10)
        with self.assertRaises(ValueError):
            almgren_chriss_schedule(1.0, 3, volatility=0.0, temporary_impact=1.0, risk_aversion=1.0)

    def test_schedule_rejects_overallocation(self) -> None:
        with self.assertRaises(ValueError):
            Schedule("bad", 10.0, (Slice(0, 0.5, 7.0), Slice(1, 1.0, 7.0)))

    def test_schedule_rejects_non_increasing_times(self) -> None:
        with self.assertRaises(ValueError):
            Schedule("bad", 10.0, (Slice(0, 0.5, 4.0), Slice(1, 0.5, 4.0)))

    def test_u_shape_is_busier_at_the_ends(self) -> None:
        profile = u_shape_volume(10)
        self.assertGreater(profile[0], profile[5])
        self.assertGreater(profile[-1], profile[5])
        self.assertGreater(profile[-1], profile[0])

    def test_almgren_chriss_front_loads(self) -> None:
        schedule = almgren_chriss_schedule(
            1000.0, 10, volatility=0.02, temporary_impact=0.5, risk_aversion=50.0
        )
        quantities = [item.quantity for item in schedule.slices]
        self.assertAlmostEqual(sum(quantities), 1000.0, places=6)
        self.assertGreater(quantities[0], quantities[-1])
        self.assertEqual(quantities, sorted(quantities, reverse=True))

    def test_almgren_chriss_approaches_twap_at_low_risk_aversion(self) -> None:
        schedule = almgren_chriss_schedule(
            1000.0, 10, volatility=0.02, temporary_impact=0.5, risk_aversion=1e-8
        )
        quantities = [item.quantity for item in schedule.slices]
        self.assertAlmostEqual(max(quantities) - min(quantities), 0.0, places=6)

    def test_summary_fields(self) -> None:
        summary = schedule_summary(twap_schedule(100.0, 4))
        self.assertEqual(summary["name"], "TWAP")
        self.assertAlmostEqual(summary["scheduled"], 100.0, places=9)
        self.assertEqual(summary["slices"], 4)
        self.assertAlmostEqual(summary["first_slice_fraction"], 0.25, places=9)

    def test_compare_preserves_order(self) -> None:
        rows = compare_schedules([twap_schedule(10.0, 2), vwap_schedule(10.0, [1, 3])])
        self.assertEqual([row["name"] for row in rows], ["TWAP", "VWAP"])


class SimulatorTests(unittest.TestCase):
    def test_buy_cost_is_positive_and_fill_price_above_mid(self) -> None:
        result = simulate(
            twap_schedule(1000.0, 4),
            side="buy",
            arrival_price=100.0,
            price_path=[100.0, 100.1, 100.2, 100.3],
            interval_volume=[10_000.0] * 4,
        )
        self.assertGreater(result.total_cost, 0.0)
        self.assertGreater(result.average_price, 100.0)
        self.assertTrue(all(fill.price > fill.mid for fill in result.fills))
        self.assertAlmostEqual(result.filled, 1000.0, places=9)

    def test_sell_cost_is_positive_when_price_falls(self) -> None:
        result = simulate(
            twap_schedule(1000.0, 4),
            side="sell",
            arrival_price=100.0,
            price_path=[100.0, 99.9, 99.8, 99.7],
            interval_volume=[10_000.0] * 4,
        )
        self.assertGreater(result.total_cost, 0.0)
        self.assertLess(result.average_price, 100.0)
        self.assertTrue(all(fill.price < fill.mid for fill in result.fills))

    def test_selling_into_a_rising_market_is_a_gain(self) -> None:
        result = simulate(
            twap_schedule(1000.0, 4),
            side="sell",
            arrival_price=100.0,
            price_path=[100.0, 100.1, 100.2, 100.3],
            interval_volume=[10_000.0] * 4,
        )
        # Waiting to sell into a rising market earns more than the spread and
        # impact cost, so the signed implementation shortfall is negative.
        self.assertLess(result.execution_cost, 0.0)
        self.assertLess(result.total_cost, 0.0)

    def test_decomposition_sums_to_total(self) -> None:
        result = simulate(
            twap_schedule(1000.0, 4),
            side="buy",
            arrival_price=99.5,
            price_path=[100.0, 100.1, 100.2, 100.3],
            interval_volume=[5_000.0] * 4,
        )
        components = result.components
        self.assertAlmostEqual(
            components["delay"] + components["execution"] + components["opportunity"] + components["fees"],
            components["total"],
            places=9,
        )

    def test_zero_impact_and_zero_spread_cost_is_delay_plus_fees(self) -> None:
        schedule = twap_schedule(100.0, 2)
        result = simulate(
            schedule,
            side="buy",
            arrival_price=100.0,
            price_path=[100.0, 100.0],
            interval_volume=[1_000.0, 1_000.0],
            spread_bps=0.0,
            volatility_bps=0.0,
            impact_coefficient=0.0,
            fee_bps=0.0,
        )
        self.assertAlmostEqual(result.total_cost, 0.0, places=12)

    def test_opportunity_cost_when_unfilled(self) -> None:
        schedule = pov_schedule(1000.0, [100.0, 100.0], 0.10)
        result = simulate(
            schedule,
            side="buy",
            arrival_price=100.0,
            price_path=[100.0, 101.0],
            interval_volume=[100.0, 100.0],
            spread_bps=0.0,
            volatility_bps=0.0,
            impact_coefficient=0.0,
            fee_bps=0.0,
        )
        self.assertAlmostEqual(result.filled, 20.0, places=9)
        self.assertAlmostEqual(result.unfilled, 980.0, places=9)
        # The first fill is at 100, the final mid is 101, so the 980 unfilled
        # shares cost 980 currency units of opportunity.
        self.assertAlmostEqual(result.opportunity_cost, 980.0, places=9)

    def test_participation_above_one_hundred_percent_raises(self) -> None:
        with self.assertRaises(ValueError):
            simulate(
                twap_schedule(1000.0, 1),
                side="buy",
                arrival_price=100.0,
                price_path=[100.0],
                interval_volume=[100.0],
            )

    def test_mismatched_path_lengths_raise(self) -> None:
        with self.assertRaises(ValueError):
            simulate(
                twap_schedule(100.0, 2),
                side="buy",
                arrival_price=100.0,
                price_path=[100.0, 101.0],
                interval_volume=[1000.0],
            )

    def test_expected_cost_rises_with_participation(self) -> None:
        costs = [expected_cost_bps(p) for p in (0.01, 0.05, 0.10, 0.25)]
        self.assertEqual(costs, sorted(costs))
        self.assertAlmostEqual(costs[0], 1.0 + 0.10 * math.sqrt(0.01) * 150.0 + 0.5, places=9)

    def test_capacity_curve_is_monotone(self) -> None:
        rows = capacity_curve([0.01, 0.05, 0.10, 0.20])
        costs = [row["cost_bps"] for row in rows]
        self.assertEqual(costs, sorted(costs))


class ReportTests(unittest.TestCase):
    def test_report_is_deterministic(self) -> None:
        first = build_report()
        second = build_report()
        self.assertEqual(first.to_json(), second.to_json())
        self.assertEqual(first.markdown, second.markdown)

    def test_report_contains_all_schedules(self) -> None:
        report = build_report()
        names = [row["name"] for row in report.payload["schedules"]]
        self.assertEqual(names, ["TWAP", "VWAP", "POV 10%", "Almgren-Chriss"])

    def test_report_has_visible_opportunity_cost(self) -> None:
        report = build_report()
        pov = next(row for row in report.payload["schedules"] if row["name"].startswith("POV"))
        self.assertGreater(pov["unfilled"], 0.0)
        self.assertGreater(pov["opportunity"], 0.0)

    def test_market_path_starts_near_arrival(self) -> None:
        path = market_path(20, arrival=100.0)
        self.assertGreater(path[0], 100.0)
        self.assertLess(path[0], 100.5)
        self.assertGreater(path[-1], path[0])


if __name__ == "__main__":
    unittest.main()
