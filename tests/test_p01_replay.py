from __future__ import annotations

import unittest
from pathlib import Path

from _paths import ROOT

from orderbook import generate_tape, replay_file, replay_text

P01 = ROOT / "curriculum" / "projects" / "P01-order-book"


class ReplayTests(unittest.TestCase):
    def test_expected_outputs(self) -> None:
        tapes = sorted((P01 / "cases").glob("*.tape"))
        self.assertGreaterEqual(len(tapes), 6)
        for tape in tapes:
            expected = P01 / "expected" / (tape.stem + ".out")
            self.assertTrue(expected.exists(), f"missing expected output for {tape.name}")
            with self.subTest(tape=tape.name):
                self.assertEqual(replay_file(tape).text(), expected.read_text(encoding="utf-8"))

    def test_checksum_changes_with_an_event(self) -> None:
        base = replay_text("A,1,B,100,10\n")
        changed = replay_text("A,1,B,101,10\n")
        self.assertNotEqual(base.checksum, changed.checksum)

    def test_rejected_event_is_reported_and_state_is_unchanged(self) -> None:
        result = replay_text("A,1,B,100,10\nA,1,B,101,5\n")
        self.assertIn("REJECT,2,DUP_ID", result.lines)
        self.assertEqual(result.open_orders, 1)
        self.assertEqual(result.open_qty, 10)

    def test_generator_is_deterministic(self) -> None:
        first = generate_tape(50, seed=9)
        second = generate_tape(50, seed=9)
        self.assertEqual(first, second)
        self.assertNotEqual(first, generate_tape(50, seed=10))

    def test_empty_tape(self) -> None:
        result = replay_text("# only a comment\n\n")
        self.assertEqual(result.events, 0)
        self.assertEqual(result.trades, 0)
        self.assertTrue(result.lines[0].startswith("END,0,0,0,0,0,0,"))


if __name__ == "__main__":
    unittest.main()
