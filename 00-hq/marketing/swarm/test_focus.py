#!/usr/bin/env python3
"""Focus mode (focus.py): Akhil, 23 Dec 2026, "i want whole marketing to work on it". Uses test_swarm's sandbox."""
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_swarm as ts  # noqa: E402
from test_swarm import swarm  # noqa: E402


class Focus(ts.Base):
    def set_focus(self, ids):
        db = json.loads(swarm.autopilot.PRODUCTS.read_text())
        db["focus"] = ids
        swarm.autopilot.PRODUCTS.write_text(json.dumps(db))

    def test_focus_product_alone_starts_and_goes_first_in_the_queue(self):
        self.pass_product("b3-tracker")
        self.pass_product("b4-tab-lifeboat")
        self.set_focus(["b4-tab-lifeboat"])
        swarm.advance(self.day)
        firsts = self.first()
        self.assertEqual([t["campaign"] for t in firsts], ["M-b4-tab-lifeboat-2026w51"], "no tracker, no tips while in focus")
        self.assertEqual(firsts[0]["priority"], "P0")
        swarm.advance(self.day)
        self.assertEqual(len(self.first()), 1, "idempotent: one focus campaign a week")

    def test_focus_product_not_passed_starts_nothing(self):
        self.set_focus(["b4-tab-lifeboat"])
        swarm.advance(self.day)
        self.assertEqual(self.first(), [])

    def test_no_focus_keeps_the_old_rules_and_p1(self):
        swarm.advance(self.day)
        firsts = self.first()
        self.assertTrue(firsts[0]["campaign"].startswith("M-tips-"))
        self.assertEqual(firsts[0]["priority"], "P1")


if __name__ == "__main__":
    unittest.main()
