#!/usr/bin/env python3
"""Tests for carry_on.py, with the real times of the 24 Dec 2026 stop. No network. Run: python3 00-hq/tools/test_carry_on.py"""
import datetime as dt, os, sys, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carry_on as C  # noqa: E402


def at(s):
    return dt.datetime.fromisoformat(f"2026-12-24T{s}:00+00:00")


def event(s, who="Akhil", kind="PushEvent"):
    return {"created_at": f"2026-12-24T{s}:39Z", "type": kind, "actor": {"login": who}}


JOBS = [{"id": "J1", "title": "Finish the checkout.", "waits": "claude"}, {"id": "J2", "title": "x", "waits": "team"}, {"id": "J3", "title": "y", "waits": "akhil"}]
POL = C.A.load(C.A.POLICY)
READY = {"id": "T-1", "kind": "task", "status": "ready", "priority": "P1", "title": "Fix list from reviews.", "files": ["04-extensions/x.py"], "tries": 0}


class Stop(unittest.TestCase):
    def test_the_free_jobs_do_not_count_as_claude(self):
        got = C.last_sign([event("14:38"), event("15:20", "github-actions[bot]"), event("14:20")], "Akhil")
        self.assertEqual(got.strftime("%H:%M"), "14:38")
        self.assertIsNone(C.last_sign([event("15:20", "github-actions[bot]")], "Akhil"))

    def test_todays_real_stop_is_caught_once_and_normal_work_is_not(self):
        last = at("14:38")
        self.assertEqual(C.decide(at("15:20"), last, JOBS, {}), (True, True))
        self.assertEqual(C.decide(at("15:50"), last, JOBS, {"started_for": last.isoformat(), "told_for": last.isoformat()}), (False, False))
        self.assertEqual(C.decide(at("13:20"), at("12:56"), JOBS, {}), (False, False))     # the longest gap while it was working
        self.assertEqual(C.decide(at("15:20"), last, JOBS[1:], {}), (False, False))        # finished is not stopped
        self.assertEqual(C.decide(at("15:20"), None, JOBS, {}), (False, False))

    def test_no_message_at_night_but_the_builder_still_starts(self):
        self.assertEqual(C.decide(at("20:00"), at("19:10"), JOBS, {}), (True, False))      # 1:30 AM in India
        self.assertEqual(C.decide(at("23:50"), at("19:10"), JOBS, {}), (False, False))     # old news

    def test_the_note_says_what_goes_on_and_what_waits(self):
        text = C.note(at("14:38"), JOBS, {"items": [READY, {**READY, "id": "T-2"}]}, POL, "2026-12-24")
        for s in ("🤖 Claude has stopped. Nothing from it since 8:08 PM.", "Free builder: Fix list from reviews, then 1 more", "with 1 of Claude's jobs",
                  "Saved for Claude: 1 job, each", "• Finish the checkout", "Waiting for you: 1"):
            self.assertIn(s, text)
        self.assertIn("planning its next task", C.note(at("14:38"), JOBS, {"items": []}, POL, "2026-12-24"))

    def run_main(self, runs, control=False, clock="15:20"):
        """The whole run at a fixed time of 24 Dec: with the real clock this test changed its answer every night at 10 PM."""
        calls, writes = [], []

        class Clock(dt.datetime):
            @classmethod
            def now(cls, tz=None):
                return cls.fromisoformat(at(clock).isoformat()).astimezone(tz)

        def api(path, token, body=None):
            calls.append((path.split("?")[0], body))
            if path.startswith("events"):
                return [{"created_at": (at(clock) - dt.timedelta(minutes=50)).strftime("%Y-%m-%dT%H:%M:%SZ"), "type": "PushEvent",
                         "actor": {"login": C.REPO.split("/")[0]}}]
            return {"workflow_runs": runs}
        with mock.patch.object(C.dt, "datetime", Clock), mock.patch.object(C, "api", api), mock.patch.object(C.open_work, "items", lambda r: JOBS), mock.patch.object(C, "send", lambda t: True), \
                mock.patch.object(C.open_work, "fetch", lambda r: ""), mock.patch.object(C.A, "control", lambda: {"paused": control}), \
                mock.patch.object(C.open_work, "write", lambda r, n, change, m: writes.append((n, change({"x": 1})))):
            self.assertEqual(C.main([]), 0)
        return [b for p, b in calls if p.endswith("dispatches")], writes

    def test_the_builder_is_started_unless_it_is_busy_or_paused(self):
        self.assertEqual(self.run_main([])[0], [{"ref": "main", "inputs": {"mode": "build"}}])
        self.assertEqual(self.run_main([{"id": 1}])[0], [])
        self.assertEqual(self.run_main([], control=True)[0], [])
        writes = dict(self.run_main([])[1])
        self.assertIn("started_for", writes[C.open_work.STATE])
        self.assertTrue([n for n in writes if n.startswith("bridge/msg-")])           # the day's R&D ask went out in the same run
        self.assertEqual(list(dict(self.run_main([], control=True)[1])), [C.open_work.STATE])   # paused: only that Akhil was told
        self.assertEqual(self.run_main([], control=True, clock="19:20")[1], [])   # paused at 12:50 AM in India: nothing at all


if __name__ == "__main__":
    unittest.main()
