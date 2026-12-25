#!/usr/bin/env python3
"""day_record.py counts a job as finished only with its proof, and only on the day it happened."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import day_record as D  # noqa: E402

START, END = D.day("2026-12-24")
IN, OUT = "2026-12-24T10:00:00Z", "2026-12-24T19:00:00Z"   # the second one is already 25 December in India
T = {i: {"title": i, **t} for i, t in {
    "accepted": {"status": "done", "updated": IN, "reviewed": IN, "review_note": "editor accepted", "role": "cs-kb-writer"},
    "done, nobody read it": {"status": "done", "updated": IN},
    "next day": {"status": "done", "updated": OUT, "reviewed": OUT, "review_note": "ok"},
    "waits": {"status": "review", "updated": IN, "role": "cs-kb-writer"},
    "bad": {"status": "rejected", "updated": IN},
    "again": {"status": "todo", "tries": 1, "updated": IN},
    "untouched": {"status": "todo"}}.items()}
BUILD = [{"title": "Gate", "status": "merged", "merged_at": "2026-12-24 12:00 IST", "role": "eng-extension"},
         {"title": "List", "status": "ready", "last_try": IN, "why_status": "tests failed: x"}]


class Day(unittest.TestCase):
    def test_counts(self):
        r = D.record(T, BUILD, START, END, lambda t: t.get("role"))
        self.assertEqual((r["finished"], r["waits_for_a_reader"], r["thrown_out"], r["goes_again"]), (["accepted", "Gate"], ["waits"], ["bad"], ["again"]))
        self.assertEqual(r["blocked"], ["List: its tests did not pass"])
        self.assertEqual(r["agents"], {"cs-kb-writer": 2, "eng-extension": 1, "free builder": 1})
        self.assertIn("2 jobs finished with proof, out of 6 worked on by 3 agents", D.text(r))

    def test_an_empty_day_says_nothing_was_finished(self):
        self.assertIn("0 jobs finished with proof, out of 0", D.text(D.record({}, [], START, END, str)))


if __name__ == "__main__":
    unittest.main()
