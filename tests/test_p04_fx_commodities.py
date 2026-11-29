from __future__ import annotations

import math
import unittest

from _paths import ROOT  # noqa: F401

from fxcm import (
    CarryPair,
    carry_table,
    fair_futures,
    fx_forward,
    hedged_carry,
    hedge_ratio,
    implied_basis_bp,
    implied_convenience,
    roll_yield,
    triangular_edge,
    unhedged_carry_scenarios,
)
from fxcm.report import build_report


class ForwardTests(unittest.TestCase):
    def test_covered_interest_parity(self) -> None:
        quote = fx_forward(1.0850, 0.045, 0.030, 1.0)
        self.assertAlmostEqual(quote.forward, 1.0850 * math.exp(0.015), places=15)
        self.assertGreater(quote.points, 0.0)

    def test_high_yield_currency_has_negative_forward_points(self) -> None:
        quote = fx_forward(5.40, 0.045, 0.11, 1.0)
        self.assertLess(quote.forward, quote.spot)
        self.assertLess(quote.points, 0.0)

    def test_implied_basis_roundtrip(self) -> None:
        quoted = fx_forward(1.0850, 0.045, 0.030, 1.0, basis_bp=27.5)
        implied = implied_basis_bp(1.0850, quoted.forward, 0.045, 0.030, 1.0)
        self.assertAlmostEqual(implied, 27.5, places=10)

    def test_hedged_carry_is_zero_under_cip(self) -> None:
        carry = hedged_carry(1.0850, 0.045, 0.030, 1.0)
        self.assertAlmostEqual(carry.hedged_return, 0.0, places=14)

    def test_positive_basis_reduces_hedged_return(self) -> None:
        zero = hedged_carry(1.0850, 0.045, 0.030, 1.0, basis_bp=0.0)
        positive = hedged_carry(1.0850, 0.045, 0.030, 1.0, basis_bp=25.0)
        negative = hedged_carry(1.0850, 0.045, 0.030, 1.0, basis_bp=-25.0)
        self.assertLess(positive.hedged_return, zero.hedged_return)
        self.assertGreater(negative.hedged_return, zero.hedged_return)

    def test_basis_is_approximately_the_hedged_return_cost(self) -> None:
        carry = hedged_carry(1.0850, 0.045, 0.030, 1.0, basis_bp=10.0)
        expected = math.exp(0.045) * (math.exp(-0.001) - 1.0)
        self.assertAlmostEqual(carry.hedged_return, expected, places=14)

    def test_validation(self) -> None:
        with self.assertRaises(ValueError):
            fx_forward(0.0, 0.04, 0.02, 1.0)
        with self.assertRaises(ValueError):
            fx_forward(1.0, 0.04, 0.02, 0.0)
        with self.assertRaises(ValueError):
            implied_basis_bp(1.0, -1.0, 0.04, 0.02, 1.0)


class CarryTests(unittest.TestCase):
    def test_unhedged_carry_zero_move(self) -> None:
        rows = unhedged_carry_scenarios(5.40, 0.045, 0.11, 1.0, moves=(0.0,))
        expected = math.exp(0.11) - math.exp(0.045)
        self.assertAlmostEqual(rows[0].pnl, expected, places=15)

    def test_unhedged_carry_monotone_in_spot(self) -> None:
        rows = unhedged_carry_scenarios(5.40, 0.045, 0.11, 1.0, moves=(-0.2, 0.0, 0.2))
        self.assertLess(rows[0].pnl, rows[1].pnl)
        self.assertLess(rows[1].pnl, rows[2].pnl)

    def test_hedged_brl_carry_with_negative_basis(self) -> None:
        carry = hedged_carry(5.40, 0.045, 0.11, 1.0, basis_bp=-50.0)
        self.assertGreater(carry.hedged_return, 0.0)
        self.assertAlmostEqual(carry.hedged_return, 0.00524, delta=2e-4)

    def test_triangular_rich_cross(self) -> None:
        edge = triangular_edge(1.0850, 150.00, 162.90, cost_bp=2.0)
        self.assertAlmostEqual(edge.implied_cross, 162.75, places=10)
        self.assertAlmostEqual(edge.edge_bp, (162.90 / 162.75 - 1.0) * 10_000.0, places=10)
        self.assertTrue(edge.profitable)
        self.assertIn("sell EUR/JPY", edge.action)

    def test_triangular_cheap_cross(self) -> None:
        edge = triangular_edge(1.0850, 150.00, 162.60, cost_bp=2.0)
        self.assertLess(edge.edge_bp, 0.0)
        self.assertTrue(edge.profitable)
        self.assertIn("buy EUR/JPY", edge.action)

    def test_costs_remove_the_edge(self) -> None:
        edge = triangular_edge(1.0850, 150.00, 162.90, cost_bp=20.0)
        self.assertFalse(edge.profitable)
        self.assertEqual(edge.profit_per_unit, 0.0)

    def test_carry_table(self) -> None:
        rows = carry_table([CarryPair("EUR/USD", 1.0850, 0.045, 0.030, 1.0, 0.0)])
        self.assertEqual(len(rows), 1)
        self.assertAlmostEqual(float(rows[0]["hedged_return"]), 0.0, places=14)
        self.assertAlmostEqual(float(rows[0]["rate_differential"]), -0.015, places=15)


class CommodityTests(unittest.TestCase):
    def test_fair_futures_cost_of_carry(self) -> None:
        quote = fair_futures(2400.0, 0.045, 0.003, 0.005, 1.0)
        self.assertAlmostEqual(quote.futures, 2400.0 * math.exp(0.043), places=12)
        self.assertEqual(quote.structure, "contango")
        self.assertGreater(quote.basis, 0.0)

    def test_backwardation(self) -> None:
        quote = fair_futures(78.0, 0.045, 0.010, 0.080, 1.0)
        self.assertLess(quote.futures, quote.spot)
        self.assertEqual(quote.structure, "backwardation")

    def test_implied_convenience_roundtrip(self) -> None:
        quote = fair_futures(2400.0, 0.045, 0.003, 0.025, 1.0)
        implied = implied_convenience(quote.spot, quote.futures, quote.domestic_rate, quote.storage, quote.tenor)
        self.assertAlmostEqual(implied, quote.convenience, places=12)

    def test_roll_yield_signs(self) -> None:
        contango = roll_yield(100.0, 104.0, 12.0)
        backwardation = roll_yield(104.0, 100.0, 12.0)
        self.assertLess(contango.roll, 0.0)
        self.assertEqual(contango.structure, "contango")
        self.assertGreater(backwardation.roll, 0.0)
        self.assertEqual(backwardation.structure, "backwardation")

    def test_roll_yield_annualization(self) -> None:
        row = roll_yield(100.0, 102.0, 6.0)
        self.assertAlmostEqual(row.annualized, (100.0 / 102.0) ** 2 - 1.0, places=12)

    def test_hedge_ratio(self) -> None:
        contracts = hedge_ratio(240_000_000.0, 2505.45, 100.0)
        self.assertAlmostEqual(contracts, -240_000_000.0 / (2505.45 * 100.0), places=12)

    def test_validation(self) -> None:
        with self.assertRaises(ValueError):
            fair_futures(0.0, 0.04, 0.0, 0.0, 1.0)
        with self.assertRaises(ValueError):
            fair_futures(100.0, 0.04, -0.01, 0.0, 1.0)
        with self.assertRaises(ValueError):
            roll_yield(100.0, 0.0, 12.0)


class ReportTests(unittest.TestCase):
    def test_report_is_deterministic(self) -> None:
        first = build_report()
        second = build_report()
        self.assertEqual(first.to_json(), second.to_json())
        self.assertTrue(first.payload["triangle"]["profitable"])
        self.assertGreater(first.payload["eur_basis"]["implied_basis_bp"], 0.0)
        self.assertLess(first.payload["commodities"]["gold"]["roll"], 0.0)
        self.assertGreater(first.payload["commodities"]["oil"]["roll"], 0.0)
        self.assertIn("# FX and commodity carry report", first.markdown)


if __name__ == "__main__":
    unittest.main()
