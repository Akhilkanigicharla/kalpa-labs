#!/usr/bin/env python3
"""Tests for research_desk.py with a real git inbox, no network and no model. Run: python3 00-hq/crew/test_research_desk.py"""
import datetime as dt, json, os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bridge as B  # noqa: E402
import open_work as W  # noqa: E402
import research_desk as D  # noqa: E402
from test_bridge import BridgeTests  # noqa: E402

LINKS = "https://a.example.org/x https://b.example.net/y https://www.c.example.com/z"
GOOD = f"PROPOSAL | A trip template picker | travel makers, 5 dollars a video, seen on a rival's price page | 2 days | 3 of 20 visitors press it | {LINKS}"


class Desk(BridgeTests):
    def setUp(self):
        super().setUp()
        with open(D.DESK, encoding="utf-8") as f:
            self.desk = json.load(f)["desk"]

    def go(self, hours=0, opens=lambda u: True, paused=False):
        return D.run(self.a, B, W, B.now() + dt.timedelta(hours=hours), paused, opens)

    def answer(self, body):
        q = B.inbox(self.b, "antigravity")[-1]
        B.send(self.b, "antigravity", "brain", "reply", body, thread=q["thread"], reply_to=q["id"])

    def test_one_product_a_day_in_the_desks_order_and_round_again(self):
        self.assertEqual(self.go(), ["research asked: Map Story"])
        self.assertEqual(self.go(), [])
        self.assertEqual(self.go(hours=30), [])                                     # still waiting for that answer
        self.assertEqual(self.go(hours=80), ["research asked: BotBhai"])            # three silent days don't stop the lane
        self.assertEqual(self.go(paused=True), [])

    def test_a_good_proposal_becomes_a_team_job_never_a_build_job(self):
        self.go()
        self.answer("Looked at five rivals.\n" + GOOD + "\nCouldn't check one price.")
        self.assertEqual(self.go(), ["Map Story research: 1 to check"])
        job, = W.items(self.a)
        self.assertEqual((job["waits"], job["world"], job["role"], job["checker"]), ("team", "b8", "rnd-market-validator", "rnd-gate"))
        self.assertIn("https://b.example.net/y", " ".join(job["next"]))
        self.assertNotIn("spec", job)
        self.assertEqual(self.go(), [])                                              # read once

    def test_refused_with_the_reason(self):
        for line, why in ((GOOD.replace("2 days", "90 days"), "more than 10"), (GOOD.replace("3 of 20", "many"), "no number"),
                          (GOOD.replace("https://b.example.net/y", "https://a.example.org/other"), "only 2 of 3"),
                          (GOOD.replace("| 2 days ", ""), "not in the agreed form"), (GOOD.replace("https://a", "http://a"), "only 2 of 3")):
            got, no = D.read(D.LINE.findall(line)[0], lambda u: True)
            self.assertIsNone(got)
            self.assertIn(why, no)
        self.assertIn("only 0 of 3", D.read(D.LINE.findall(GOOD)[0], lambda u: False)[1])

    def test_an_answer_without_the_form_or_with_private_words_makes_no_job(self):
        self.go()
        self.answer("Great product, sell more.")
        self.assertEqual(self.go(), ["Map Story research: 0 to check"])
        self.assertEqual(W.items(self.a), [])

    def test_only_antigravitys_own_answer_counts_and_at_most_three(self):
        self.go()
        q = B.inbox(self.b, "antigravity")[-1]
        B.send(self.b, "claude", "brain", "reply", GOOD, thread=q["thread"], reply_to=q["id"])
        self.assertEqual(self.go(), [])
        self.answer("\n".join(GOOD.replace("trip", f"trip{i}") for i in range(5)))
        self.assertEqual(self.go(), ["Map Story research: 3 to check"])
        self.assertEqual(len(W.items(self.a)), 3)

    def test_every_ask_is_allowed_in_the_public_inbox_and_its_files_exist(self):
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
        for p in self.desk:
            self.assertLessEqual(len(D.words(p)), B.MAX_BODY)
            self.assertTrue(all(os.path.exists(os.path.join(root, f)) for f in p["read"]), p["id"])
        with open(os.path.join(root, "00-hq/agents/org/roles.json"), encoding="utf-8") as f:
            roles = {r["id"] for r in json.load(f)["roles"]}
        self.assertLessEqual({"rnd-market-validator", "rnd-gate"}, roles)


if __name__ == "__main__":
    s = unittest.TestSuite(Desk(m) for m in vars(Desk) if m.startswith("test_"))
    sys.exit(0 if unittest.TextTestRunner().run(s).wasSuccessful() else 1)
