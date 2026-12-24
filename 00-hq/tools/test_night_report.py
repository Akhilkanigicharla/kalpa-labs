#!/usr/bin/env python3
"""night_report.py counts finished work only, and says so plainly when there is none."""
import datetime as dt, os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import night_report as N  # noqa: E402

END = dt.datetime(2026, 12, 25, 8, 15, tzinfo=N.IST)
START = N.window(END)[0]
ITEMS = [{"title": "Gate", "product": "b1", "status": "merged", "merged_at": "2026-12-25 02:10 IST"},
         {"title": "Old", "product": "b1", "status": "merged", "merged_at": "2026-12-24 12:00 IST"},
         {"title": "List", "product": "b4", "status": "ready", "priority": "P1", "last_try": "2026-12-24T20:00:00Z", "why_status": "tests failed: x"}]


class Night(unittest.TestCase):
    def test_window_is_nine_pm_to_now(self):
        self.assertEqual((START.day, START.hour), (24, 21))

    def test_counts_only_last_night(self):
        m, t, w = N.builder(ITEMS, START, END)
        self.assertEqual(([i["title"] for i in m], [i["title"] for i in t], len(w)), (["Gate"], ["List"], 1))
        text = N.report(m, t, w, 3, 2, ["smoke"], END)
        self.assertTrue(text.startswith("🌅 1 task finished overnight"))
        for s in ("✅ Gate (BotBhai)", "its tests did not pass", "3 passed the checks, 2 thrown out", "smoke", "Next: List"):
            self.assertIn(s, text)

    def test_an_empty_night_says_so_first(self):
        text = N.report([], [], [], 0, 0, [], END)
        self.assertTrue(text.startswith("🌅 No build task was finished overnight"))
        self.assertIn("work list was empty", text)

    def test_drafts_and_red_jobs(self):
        self.assertEqual(N.drafts({"a": {"status": "todo"}, "b": {"status": "review"}}, {"a": {"status": "review"}, "b": {"status": "rejected"}, "c": {"status": "todo"}}), (1, 1))
        run = lambda n, c, t, b="main": {"name": n, "conclusion": c, "created_at": t, "head_branch": b}
        self.assertEqual(N.failed_jobs([run("x", "failure", "1"), run("x", "success", "2"), run("y", "failure", "3"), run("z", "failure", "4", "pr")]), ["y"])

    def test_a_busy_queue_is_not_called_a_failed_check(self):
        self.assertIn("no free machine", N.plain_reason("no free machine ran the checks in time; gates: checks failure"))

    def test_bad_times_are_ignored(self):
        self.assertIsNone(N.when("yesterday"))
        self.assertIsNone(N.when(None))


if __name__ == "__main__":
    unittest.main()
