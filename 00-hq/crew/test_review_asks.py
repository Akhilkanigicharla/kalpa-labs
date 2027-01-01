#!/usr/bin/env python3
"""Tests for review_asks.py with a real git inbox and made-up pull requests, no network. Run: python3 00-hq/crew/test_review_asks.py"""
import datetime as dt, os, sys, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bridge as B  # noqa: E402
import review  # noqa: E402
import review_asks as R  # noqa: E402
from test_bridge import BridgeTests  # noqa: E402

FILES = {1: ["00-hq/site/pay.js"], 2: ["docs/readme.md"], 3: ["00-hq/site/privacy/index.html"], 4: ["00-hq/site/webhook_pay.js"], 5: ["00-hq/site/checkout.js"],
         6: ["00-hq/x/refund.py"], 7: ["a/billing.ts"], 8: ["b/licence.ts"], 9: ["b/token.ts"],
         11: ["docs/a.md"], 12: ["docs/b.md"], 13: ["docs/c.md"], 10: ["00-hq/site/pay.js", "07-trading/reports/x.json"]}


def pull(no, ref="claude/x", title="A change", sha=None, days=0):
    at = (B.now() - dt.timedelta(days=days)).isoformat()
    return {"number": no, "title": title, "head": {"ref": ref, "sha": (sha or f"{no}" * 9) + "0" * 31}, "updated_at": at}


class Asks(BridgeTests):
    def go(self, pulls, now=None, paused=False):
        def api(path):
            self.calls.append(path)
            return pulls if path.startswith("pulls?") else [{"filename": f} for f in FILES[int(path.split("/")[1])]]
        self.calls = []
        return R.run(self.a, B, api, review.risk, now or B.now(), paused)

    def asked(self):
        return [m["pr"] for m in B.inbox(self.b, "antigravity")]

    def test_riskiest_first_four_at_once_and_plain_text_changes_never(self):
        self.go([pull(n) for n in (2, 3, 1, 4, 5, 6)])
        self.assertEqual(self.asked(), [1, 4, 5, 6])          # money before the legal page; words only is no job
        self.assertEqual(self.go([pull(7)]), [])               # four wait already
        self.go([pull(11, ref="ag/a"), pull(12, ref="ag/b")])
        self.go([pull(7)])
        self.assertEqual(self.calls, [])                       # both inboxes full: GitHub isn't even asked

    def test_an_answer_makes_room_and_the_same_commit_is_never_asked_twice(self):
        self.go([pull(1), pull(4), pull(5), pull(6)])
        first = B.inbox(self.b, "antigravity")[0]
        B.send(self.b, "antigravity", "claude", "reply", "works: ran the tests", thread="read-1", reply_to=first["id"], pr=1)
        B.ack(self.b, B.inbox(self.b, "antigravity")[1]["id"], "claude", "read by Claude")
        self.go([pull(1), pull(4), pull(7), pull(8), pull(9)])
        self.assertEqual(self.asked(), [1, 4, 5, 6, 7, 8])

    def test_a_new_commit_is_asked_again_but_at_most_once_a_day(self):
        self.go([pull(1)])
        self.assertEqual(self.go([pull(1, sha="abcdef123")]), [])
        self.assertEqual(len(self.go([pull(1, sha="abcdef123")], now=B.now() + dt.timedelta(hours=25))), 1)

    def test_its_own_work_old_and_not_for_merging_are_left_out(self):
        self.go([pull(1, ref="ag/x"), pull(5, ref="agy/j1"), pull(6, title="Test bench (do not merge)"), pull(7, days=20)])
        self.assertEqual(self.asked(), [])
        self.assertEqual(self.go([pull(1)], paused=True), [])

    def test_claude_reads_everything_antigravity_changes_two_at_a_time(self):
        self.go([pull(11, ref="ag/a"), pull(12, ref="ag/b"), pull(13, ref="ag/c"), pull(10, ref="ag/gold"), pull(1)])
        mine = B.inbox(self.b, "claude")
        self.assertEqual([m["pr"] for m in mine], [11, 12])
        self.assertEqual(self.asked(), [1])
        for m in mine:
            self.assertIn("Improve:", m["body"])
            self.assertIn("loopholes", m["body"])

    def test_gold_is_never_asked_here_because_its_check_is_blind(self):
        self.assertEqual(self.go([pull(10)]), [])
        self.go([pull(10), pull(1)])
        self.assertEqual(self.asked(), [1])

    def test_unanswered_asks_stop_holding_the_line_after_three_days(self):
        self.go([pull(1), pull(4), pull(5), pull(6)])
        self.assertEqual(len(self.go([pull(7, days=-4)], now=B.now() + dt.timedelta(days=4))), 1)

    def test_a_title_the_public_inbox_refuses_is_left_out_not_the_ask(self):
        self.go([pull(1, title="Mail to founder@kalpatest.in")])
        body = B.inbox(self.b, "antigravity")[0]["body"]
        self.assertNotIn("kalpatest", body)
        self.assertIn("pull request 1 at commit 111111111", body)


class Wired(unittest.TestCase):
    def test_the_heartbeat_calls_it_and_a_failure_stops_nothing(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
        import carry_on as C
        with mock.patch.object(C, "api", lambda p, *a, **k: []), mock.patch.object(C.open_work, "items", lambda r: []), \
                mock.patch.object(C.open_work, "fetch", lambda r: ""), mock.patch.object(C.agy_jobs, "run_route", lambda *a: []), \
                mock.patch.object(C.review_asks, "run", side_effect=OSError("down")) as run, \
                mock.patch.object(C.research_desk, "run", side_effect=SystemExit("down")) as desk, mock.patch.object(C.A, "control", lambda: {"paused": False}):
            self.assertEqual(C.main([]), 0)
        run.assert_called_once()
        desk.assert_called_once()


if __name__ == "__main__":
    s = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n, sys.modules[__name__]) for n in
                           [f"Asks.{m}" for m in vars(Asks) if m.startswith("test_")] + ["Wired"])
    sys.exit(0 if unittest.TextTestRunner().run(s).wasSuccessful() else 1)
