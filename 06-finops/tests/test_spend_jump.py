"""Tests for 06-finops/src/insight/spend_jump.py

Plain-script test:  python3 06-finops/tests/test_spend_jump.py
"""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "src", "insight"))

import spend_jump  # noqa: E402


class TestSpendJump(unittest.TestCase):

    def _rows(self, entries):
        return [{"day": d, "model": m, "team": t, "usd": u}
                for d, m, t, u in entries]

    def test_rise_names_model_and_team(self):
        rows = self._rows([
            ("2026-12-17", "gpt-4o", "Support", 10),
            ("2026-12-17", "gpt-3.5", "Engineering", 20),
            ("2026-12-18", "gpt-4o", "Support", 10),
            ("2026-12-18", "gpt-3.5", "Engineering", 20),
            ("2026-12-19", "gpt-4o", "Support", 10),
            ("2026-12-19", "gpt-3.5", "Engineering", 20),
            ("2026-12-20", "gpt-4o", "Support", 10),
            ("2026-12-20", "gpt-3.5", "Engineering", 20),
            ("2026-12-21", "gpt-4o", "Support", 10),
            ("2026-12-21", "gpt-3.5", "Engineering", 20),
            ("2026-12-22", "gpt-4o", "Support", 10),
            ("2026-12-22", "gpt-3.5", "Engineering", 20),
            ("2026-12-23", "gpt-4o", "Support", 10),
            ("2026-12-23", "gpt-3.5", "Engineering", 20),
            ("2026-12-24", "gpt-4o", "Support", 19.5),
            ("2026-12-24", "gpt-3.5", "Engineering", 22.5),
        ])
        res = spend_jump.explain(rows, "2026-12-24")
        self.assertEqual(res["total"], 42.0)
        self.assertEqual(res["usual"], 30.0)
        self.assertEqual(res["change_pct"], 40)
        self.assertEqual(res["skipped"], 0)
        self.assertEqual(res["driver"],
                         {"model": "gpt-4o", "team": "Support", "extra": 9.5})
        self.assertEqual(res["sentence"],
                         "2026-12-24 cost 42.00, 40% above the usual 30.00. "
                         "Most of the rise is gpt-4o in Support (+9.50).")

    def test_drop(self):
        rows = self._rows([
            ("2026-12-17", "gpt-4o", "Support", 25),
            ("2026-12-18", "gpt-4o", "Support", 25),
            ("2026-12-19", "gpt-4o", "Support", 25),
            ("2026-12-20", "gpt-4o", "Support", 25),
            ("2026-12-21", "gpt-4o", "Support", 25),
            ("2026-12-22", "gpt-4o", "Support", 25),
            ("2026-12-23", "gpt-4o", "Support", 25),
            ("2026-12-24", "gpt-4o", "Support", 17.5),
        ])
        res = spend_jump.explain(rows, "2026-12-24")
        self.assertEqual(res["total"], 17.5)
        self.assertEqual(res["usual"], 25.0)
        self.assertEqual(res["change_pct"], -30)
        self.assertEqual(res["driver"]["extra"], -7.5)
        self.assertEqual(res["sentence"],
                         "2026-12-24 cost 17.50, 30% below the usual 25.00. "
                         "Most of the drop is gpt-4o in Support (-7.50).")

    def test_flat_within_ten_percent(self):
        rows = self._rows([
            ("2026-12-17", "gpt-4o", "Support", 30),
            ("2026-12-18", "gpt-4o", "Support", 30),
            ("2026-12-19", "gpt-4o", "Support", 30),
            ("2026-12-20", "gpt-4o", "Support", 30),
            ("2026-12-21", "gpt-4o", "Support", 30),
            ("2026-12-22", "gpt-4o", "Support", 30),
            ("2026-12-23", "gpt-4o", "Support", 30),
            ("2026-12-24", "gpt-4o", "Support", 30.5),
        ])
        res = spend_jump.explain(rows, "2026-12-24")
        self.assertEqual(res["total"], 30.5)
        self.assertEqual(res["usual"], 30.0)
        self.assertEqual(res["change_pct"], 2)
        self.assertEqual(res["sentence"],
                         "2026-12-24 cost 30.50, about the usual 30.00.")

    def test_no_history(self):
        rows = self._rows([("2026-12-24", "gpt-4o", "Support", 42)])
        res = spend_jump.explain(rows, "2026-12-24")
        self.assertEqual(res["total"], 42.0)
        self.assertEqual(res["usual"], 0)
        self.assertIsNone(res["change_pct"])
        self.assertIsNone(res["driver"])
        self.assertEqual(res["sentence"],
                         "Not enough history yet to say if 2026-12-24 "
                         "is unusual.")

    def test_bad_rows_are_ignored_and_counted(self):
        rows = self._rows([
            ("2026-12-17", "gpt-4o", "Support", 30),
            ("2026-12-18", "gpt-4o", "Support", 30),
            ("2026-12-19", "gpt-4o", "Support", 30),
            ("2026-12-20", "gpt-4o", "Support", 30),
            ("2026-12-21", "gpt-4o", "Support", 30),
            ("2026-12-22", "gpt-4o", "Support", 30),
            ("2026-12-23", "gpt-4o", "Support", 30),
            ("2026-12-24", "gpt-4o", "Support", -5),   # negative -> skipped
            ("2026-12-24", "gpt-4o", "Support", None),  # missing -> skipped
            ("2026-12-24", "gpt-4o", "Support", True),  # bool -> skipped
            ("2026-12-24", "gpt-4o", "Support", "ten"), # non-number -> skipped
            ("2026-12-24", "gpt-4o", "Support", 30.5),  # valid
        ])
        res = spend_jump.explain(rows, "2026-12-24")
        self.assertEqual(res["skipped"], 4)
        self.assertEqual(res["total"], 30.5)
        self.assertEqual(res["change_pct"], 2)

    def test_bad_date_raises(self):
        for bad in ["2026-13-01", "2026-02-30", "not-a-date", "2026-1-1",
                    "", None, 20261224]:
            with self.assertRaises(ValueError):
                spend_jump.explain([], bad)

    def test_up_to_seven_earlier_days_only(self):
        # 10 earlier days; only the latest 7 count toward 'usual'.
        rows = [{"day": f"2026-12-{d:02d}", "model": "gpt-4o", "team": "S",
                 "usd": 10} for d in range(15, 25)]  # 15..24
        rows.append({"day": "2026-12-25", "model": "gpt-4o", "team": "S",
                     "usd": 20})
        res = spend_jump.explain(rows, "2026-12-25")
        self.assertEqual(res["usual"], 10.0)
        self.assertEqual(res["change_pct"], 100)


if __name__ == "__main__":
    unittest.main()
