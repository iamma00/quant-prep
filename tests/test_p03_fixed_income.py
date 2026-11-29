from __future__ import annotations

import unittest

from _paths import ROOT  # noqa: F401

from fixedincome import (
    Bond,
    Curve,
    Deposit,
    Swap,
    bond_price,
    bootstrap,
    butterfly_curve,
    carry_and_roll_down,
    duration,
    hedge_ratio,
    key_rate_dv01,
    key_rate_profile,
    par_swap_rate,
    parallel_dv01,
    sample_instruments,
    swap_pv,
)
from fixedincome.report import build_report


class CurveTests(unittest.TestCase):
    def setUp(self) -> None:
        self.result = bootstrap(sample_instruments())
        self.curve = self.result.curve

    def test_bootstrap_reprices_every_input(self) -> None:
        self.assertLess(self.result.max_error_bps, 1e-9)
        self.assertEqual(len(self.result.reprices), len(sample_instruments()))

    def test_curve_starts_at_one_and_is_decreasing(self) -> None:
        self.assertEqual(self.curve.df(0.0), 1.0)
        for left, right in zip(self.curve.dfs, self.curve.dfs[1:]):
            self.assertGreater(left, right)
        for t in self.curve.times[1:]:
            self.assertGreater(self.curve.zero(t), 0.0)
            self.assertGreater(self.curve.forward(0.0, t), 0.0)

    def test_log_linear_interpolation(self) -> None:
        left, right = 3.0, 5.0
        middle = self.curve.df(4.0)
        expected = (self.curve.df(left) * self.curve.df(right)) ** 0.5
        self.assertAlmostEqual(middle, expected, places=12)

    def test_flat_forward_extrapolation(self) -> None:
        last = self.curve.times[-1]
        forward = self.curve.forward(self.curve.times[-2], last)
        projected = self.curve.df(last + 5.0)
        self.assertAlmostEqual(projected, self.curve.df(last) * __import__("math").exp(-forward * 5.0), places=12)

    def test_par_swap_has_zero_pv(self) -> None:
        swap = Swap(10.0, par_swap_rate(self.curve, 10.0, 1), 1)
        self.assertAlmostEqual(swap_pv(self.curve, swap, payer=True), 0.0, places=12)
        self.assertAlmostEqual(swap_pv(self.curve, swap, payer=False), 0.0, places=12)

    def test_par_bond_prices_at_par(self) -> None:
        bond = Bond(5.0, par_swap_rate(self.curve, 5.0, 1), 1)
        self.assertAlmostEqual(bond_price(self.curve, bond), 1.0, places=12)

    def test_deposit_bootstrap(self) -> None:
        result = bootstrap([Deposit(0.5, 0.04), Deposit(1.0, 0.05)])
        self.assertAlmostEqual(result.curve.df(0.5), 1.0 / 1.02, places=12)
        self.assertLess(result.max_error_bps, 1e-9)

    def test_bad_bootstrap_inputs(self) -> None:
        with self.assertRaises(ValueError):
            bootstrap([])
        with self.assertRaises(ValueError):
            bootstrap([Deposit(1.0, 0.04), Deposit(1.0, 0.05)])
        with self.assertRaises(ValueError):
            bootstrap([Swap(2.0, 0.04, 1)])  # coupon at 1y precedes the first pillar


class RiskTests(unittest.TestCase):
    def setUp(self) -> None:
        self.curve = bootstrap(sample_instruments()).curve
        self.par10 = Swap(10.0, par_swap_rate(self.curve, 10.0, 1), 1)
        self.bond5 = Bond(5.0, par_swap_rate(self.curve, 5.0, 1), 1)

    def test_bond_dv01_is_negative_and_swap_dv01_positive(self) -> None:
        self.assertLess(parallel_dv01(self.curve, self.bond5), 0.0)
        self.assertGreater(parallel_dv01(self.curve, self.par10, payer=True), 0.0)
        self.assertLess(parallel_dv01(self.curve, self.par10, payer=False), 0.0)

    def test_dv01_is_stable_under_bump_size(self) -> None:
        one = parallel_dv01(self.curve, self.par10, basis_points=1.0)
        two = parallel_dv01(self.curve, self.par10, basis_points=2.0)
        self.assertAlmostEqual(one, two, delta=1e-9)

    def test_key_rates_sum_to_parallel(self) -> None:
        profile = key_rate_profile(self.curve, self.par10)
        total = sum(row.dv01 for row in profile)
        self.assertAlmostEqual(total, parallel_dv01(self.curve, self.par10), delta=1e-10)
        for row in profile:
            self.assertAlmostEqual(row.dv01, key_rate_dv01(self.curve, self.par10, row.tenor), places=15)

    def test_key_rate_profile_shares(self) -> None:
        profile = key_rate_profile(self.curve, self.bond5)
        self.assertAlmostEqual(sum(row.share for row in profile), 1.0, places=12)
        largest = max(profile, key=lambda row: abs(row.dv01))
        self.assertEqual(largest.tenor, 5.0)

    def test_hedge_neutralises_dv01(self) -> None:
        hedge = Swap(5.0, par_swap_rate(self.curve, 5.0, 1), 1)
        ratio = hedge_ratio(self.curve, self.par10, hedge)
        net = parallel_dv01(self.curve, self.par10) + ratio * parallel_dv01(self.curve, hedge)
        self.assertAlmostEqual(net, 0.0, places=14)
        self.assertLess(ratio, 0.0)  # a payer is hedged with a receiver

    def test_butterfly_leaves_neighbouring_pillars_alone(self) -> None:
        shocked = butterfly_curve(self.curve, 2.0, 10.0, 30.0, belly_bp=25.0)
        self.assertAlmostEqual(shocked.df(1.0), self.curve.df(1.0), places=15)
        self.assertAlmostEqual(shocked.df(3.25), self.curve.df(3.25), places=15)
        self.assertNotAlmostEqual(shocked.df(10.0), self.curve.df(10.0), places=6)
        self.assertNotAlmostEqual(shocked.df(30.0), self.curve.df(30.0), places=6)
        # The 30y bump is zero at 20y, its left neighbour.
        self.assertAlmostEqual(shocked.df(20.0), self.curve.df(20.0), places=15)

    def test_duration_is_in_a_plausible_range(self) -> None:
        self.assertGreater(duration(self.curve, self.bond5), 4.0)
        self.assertLess(duration(self.curve, self.bond5), 5.0)

    def test_carry_and_roll(self) -> None:
        carry = carry_and_roll_down(self.curve, self.bond5, horizon=1.0)
        self.assertAlmostEqual(carry.current_price, 1.0, places=10)
        self.assertAlmostEqual(carry.coupon_income, self.bond5.coupon, places=12)
        self.assertAlmostEqual(carry.total_pnl, carry.coupon_income + carry.roll_down, places=12)
        self.assertGreater(carry.total_return, 0.0)

    def test_bad_bumps(self) -> None:
        with self.assertRaises(ValueError):
            self.curve.bumped_key(4.0, 1.0)
        with self.assertRaises(ValueError):
            butterfly_curve(self.curve, 10.0, 2.0, 30.0)
        with self.assertRaises(ValueError):
            carry_and_roll_down(self.curve, self.bond5, horizon=0.0)


class ReportTests(unittest.TestCase):
    def test_report_is_deterministic(self) -> None:
        first = build_report()
        second = build_report()
        self.assertEqual(first.to_json(), second.to_json())
        self.assertLess(first.payload["max_reprice_error_bps"], 1e-9)
        self.assertGreater(first.payload["swap10"]["dv01"], 0.0)
        self.assertLess(first.payload["bond5"]["dv01"], 0.0)
        self.assertIn("# Fixed-income curve and risk report", first.markdown)


if __name__ == "__main__":
    unittest.main()
