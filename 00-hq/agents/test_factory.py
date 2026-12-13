"""Tests for the App Factory tool (A482). Run: python3 00-hq/agents/test_factory.py"""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(__file__))
import factory as F  # noqa: E402
import memory as M  # noqa: E402


class FactoryTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(); os.makedirs(os.path.join(self.root, "00-hq/tasks"))

    def test_queues_count_and_survive_bad_files(self):
        json.dump([{"status": "review"}, {"status": "review"}, {"status": "done"}, {"status": "weird"}, "junk"], open(os.path.join(self.root, "00-hq/tasks/b1.json"), "w"))
        open(os.path.join(self.root, "00-hq/tasks/b2.json"), "w").write("{not json")
        M.store("b1", "A1", "Check the price file for contract rolls before a replay.", self.root)
        q = F.queues(self.root)
        self.assertEqual((q["b1"]["review"], q["b1"]["done"], q["b1"]["lessons"]), (2, 1, 1))
        self.assertEqual(q["b2"], {"todo": 0, "doing": 0, "review": 0, "done": 0, "rejected": 0, "lessons": 0})
        self.assertEqual(sorted(q), sorted(F.WORLDS))

    def test_red_takes_only_the_latest_finished_run_per_workflow(self):
        runs = [dict(name="Kalpa quality", status="in_progress", conclusion=None),
                dict(name="Kalpa quality", status="completed", conclusion="failure", head_sha="abcdef1234", updated_at="2026-12-11T10:00:00Z", html_url="https://x"),
                dict(name="Kalpa quality", status="completed", conclusion="success"),
                dict(name="Smoke", status="completed", conclusion="success"), dict(name="Smoke", status="completed", conclusion="failure"),
                dict(name="Fetch", status="completed", conclusion="cancelled"), dict(name="Fetch", status="completed", conclusion="timed_out"),
                dict(name="", status="completed", conclusion="failure"), dict(status="completed", conclusion="failure")]
        got = F.red(runs)
        self.assertEqual([x["workflow"] for x in got], ["Kalpa quality", "Fetch"]); self.assertEqual(got[0]["sha"], "abcdef1")
        self.assertEqual(F.red(None), []); self.assertEqual(F.red([]), [])

    def test_board_text(self):
        q = {w: dict(todo=0, doing=0, review=1, done=2, rejected=0, lessons=3) for w in F.WORLDS}
        self.assertIn(f"waiting at the review gate: {len(F.WORLDS)}", F.board(q, []))  # A491: + legal, advisory; self.assertIn("red workflows: none", F.board(q, []))
        self.assertIn("unknown", F.board(q, None)); self.assertIn("fix these before new items", F.board(q, [dict(workflow="W", sha="1", at="t", url="u")]))

    def test_cli_refuses_bad_input(self):
        with redirect_stdout(io.StringIO()):
            for bad in (["f"], ["f", "learn", "zz", "A1", "a lesson that is long enough to save"], ["f", "learn", "b7", "A1; rm -rf", "a lesson that is long enough to save"],
                        ["f", "learn", "b7", "A1", "short"], ["f", "recall", "../etc", "x"], ["f", "nope"]):
                self.assertEqual(F.main(bad), 2, bad)
            self.assertEqual(F.main(["f", "status", "--offline"]), 0)

    def test_learn_then_recall_and_scrub(self):
        old = F.ROOT; F.ROOT = self.root
        try:
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(F.main(["f", "learn", "b7", "A472", "Futures minus spot jumps at a contract roll; measure the gap per day. mail me a@b.co"]), 0)
                self.assertEqual(F.main(["f", "recall", "b7", "replay with futures prices and the spot gap"]), 0)
                self.assertEqual(F.main(["f", "recall", "b3", "anything"]), 0)
            out = buf.getvalue(); self.assertIn("contract roll", out); self.assertIn("[email]", out); self.assertNotIn("a@b.co", out); self.assertIn("(no matching lesson yet)", out)
        finally:
            F.ROOT = old

    def test_review_lists_oldest_and_close_moves_one_task(self):
        path = os.path.join(self.root, "00-hq/tasks/b7.json")
        json.dump([dict(id="K2", status="review", updated="2026-12-02", title="Second ✓"), dict(id="K1", status="review", updated="2026-11-01", title="First draft"),
                   dict(id="K3", status="done", updated="2026-10-01", title="Old")], open(path, "w"))
        self.assertEqual([t["id"] for t in F.waiting("b7", 5, self.root)], ["K1", "K2"]); self.assertEqual(len(F.waiting("b7", 1, self.root)), 1)
        self.assertFalse(F.close("b7", "K3", "done", "already closed, must not change", self.root)); self.assertFalse(F.close("b7", "nope", "done", "no such task here", self.root))
        self.assertTrue(F.close("b7", "K1", "rejected", "Invented numbers, none are in the repo. mail a@b.co", self.root))
        self.assertTrue(F.close("b7", "K2", "done", "Clear and correct, used as is.", self.root))
        q = {t["id"]: t for t in json.load(open(path, encoding="utf-8"))}
        self.assertEqual((q["K1"]["status"], q["K2"]["status"], q["K3"]["status"]), ("rejected", "done", "done"))
        self.assertIn("[email]", q["K1"]["review_note"]); self.assertTrue(q["K1"]["reviewed"].endswith("Z")); self.assertEqual(q["K2"]["title"], "Second ✓")
        self.assertEqual(F.queues(self.root)["b7"]["lessons"], 1)                     # only the rejection left a lesson
        self.assertIn("Invented numbers", M.recall("b7", "invented numbers in a draft", root=self.root)[0])
        with redirect_stdout(io.StringIO()):
            for bad in (["f", "close", "b7", "K2", "maybe", "a reason that is long enough"], ["f", "close", "b7", "K2", "done", "short"], ["f", "review", "zz"], ["f", "review", "b7", "x"]):
                self.assertEqual(F.main(bad), 2, bad)


if __name__ == "__main__":
    unittest.main()
