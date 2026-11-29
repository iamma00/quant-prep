from __future__ import annotations

import unittest

from _paths import ROOT  # noqa: F401

from orderbook import BookError, OrderBook, generate_tape


class EngineTests(unittest.TestCase):
    def test_crossing_pair_trades_at_maker_price(self) -> None:
        book = OrderBook()
        self.assertEqual(book.add(1, "S", 100, 10), [])
        trades = book.add(2, "B", 101, 10)
        self.assertEqual(len(trades), 1)
        self.assertEqual((trades[0].maker, trades[0].taker, trades[0].price, trades[0].qty), (1, 2, 100, 10))
        self.assertEqual(book.open_orders, 0)
        self.assertEqual(book.traded_qty, 10)
        book.check_invariants()

    def test_price_time_priority(self) -> None:
        book = OrderBook()
        book.add(1, "S", 101, 5)
        book.add(2, "S", 101, 7)
        trades = book.add(3, "B", 101, 6)
        self.assertEqual([(trade.maker, trade.qty) for trade in trades], [(1, 5), (2, 1)])
        self.assertEqual(book.best_ask(), (101, 6))
        book.check_invariants()

    def test_partial_fill_and_remainder(self) -> None:
        book = OrderBook()
        book.add(1, "S", 100, 10)
        trades = book.add(2, "B", 100, 4)
        self.assertEqual(trades[0].qty, 4)
        self.assertEqual(book.best_ask(), (100, 6))
        book.check_invariants()

    def test_cancel_removes_quantity(self) -> None:
        book = OrderBook()
        book.add(1, "B", 99, 10)
        self.assertEqual(book.cancel(1), 10)
        self.assertIsNone(book.best_bid())
        self.assertEqual(book.cancelled_qty, 10)
        book.check_invariants()

    def test_modify_decrease_keeps_priority(self) -> None:
        book = OrderBook()
        book.add(1, "B", 99, 10)
        book.add(2, "B", 99, 5)
        book.modify(1, 99, 6)
        trades = book.add(3, "S", 99, 6)
        self.assertEqual(trades[0].maker, 1)
        book.check_invariants()

    def test_modify_increase_keeps_priority(self) -> None:
        book = OrderBook()
        book.add(1, "B", 99, 5)
        book.add(2, "B", 99, 5)
        book.modify(1, 99, 8)
        trades = book.add(3, "S", 99, 7)
        self.assertEqual(trades[0].maker, 1)
        self.assertEqual(trades[0].qty, 7)
        book.check_invariants()

    def test_modify_price_change_loses_priority_and_trades(self) -> None:
        book = OrderBook()
        book.add(1, "B", 100, 5)
        book.add(2, "S", 101, 4)
        trades = book.modify(1, 101, 4)
        self.assertEqual([(trade.maker, trade.taker, trade.price, trade.qty) for trade in trades], [(2, 1, 101, 4)])
        self.assertEqual(book.open_orders, 0)
        book.check_invariants()

    def test_rejections_leave_state_unchanged(self) -> None:
        book = OrderBook()
        book.add(1, "B", 100, 5)
        before = book.snapshot()
        for call in (
            lambda: book.add(1, "S", 101, 5),
            lambda: book.add(2, "X", 100, 5),
            lambda: book.add(3, "B", 0, 5),
            lambda: book.add(4, "B", 100, 0),
            lambda: book.cancel(99),
            lambda: book.modify(1, 100, 0),
        ):
            with self.assertRaises(BookError):
                call()
        after = book.snapshot()
        # The event counter advances with every attempted event; book state
        # must be otherwise identical.
        self.assertEqual(after.event, before.event + 6)
        self.assertEqual(
            (after.best_bid, after.bid_qty, after.best_ask, after.ask_qty,
             after.open_orders, after.open_qty, after.traded_qty),
            (before.best_bid, before.bid_qty, before.best_ask, before.ask_qty,
             before.open_orders, before.open_qty, before.traded_qty),
        )
        book.check_invariants()

    def test_quantity_conservation_counts_both_sides(self) -> None:
        book = OrderBook()
        book.add(1, "B", 100, 10)
        book.add(2, "S", 100, 6)
        book.check_invariants()
        self.assertEqual(book.submitted_qty, 16)
        self.assertEqual(book.traded_qty, 6)
        self.assertEqual(book.open_qty, 4)
        self.assertEqual(book.cancelled_qty, 0)
        self.assertEqual(book.submitted_qty, 2 * book.traded_qty + book.cancelled_qty + book.open_qty)

    def test_randomized_stress_preserves_invariants(self) -> None:
        book = OrderBook()
        rejected = 0
        for line in generate_tape(2_000, seed=7)[1:]:
            fields = line.split(",")
            try:
                if fields[0] == "A":
                    book.add(int(fields[1]), fields[2], int(fields[3]), int(fields[4]))
                elif fields[0] == "C":
                    book.cancel(int(fields[1]))
                else:
                    book.modify(int(fields[1]), int(fields[2]), int(fields[3]))
            except BookError:
                # The generator can reference orders that have already been
                # filled; replay treats these as REJECT events.
                rejected += 1
            book.check_invariants()
        self.assertGreater(book.traded_qty, 0)
        self.assertGreater(rejected, 0)


if __name__ == "__main__":
    unittest.main()
