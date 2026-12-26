#!/usr/bin/env python3
"""Tests for open_work.py: a real git server in a temporary folder, no network. Run: python3 00-hq/crew/test_open_work.py"""
import json, os, subprocess, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import open_work as W  # noqa: E402


def sh(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def job(i, **kw):
    return {"id": i, "title": "Finish the checkout", "next": ["run the tests"], "waits": "claude", "status": "open",
            "touched": f"2026-12-24T1{len(i)}:00:00+00:00", **kw}


class Shared(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        hub, self.a, self.b = (os.path.join(t.name, n) for n in ("hub.git", "a", "b"))
        sh(t.name, "init", "-q", "--bare", "-b", "main", hub)
        for c in (self.a, self.b):
            sh(t.name, "clone", "-q", hub, c)
        self.addCleanup(mock.patch.stopall)
        mock.patch.object(W.time, "sleep").start()

    def test_dates_hold_a_job_back_and_say_when_it_is_late(self):
        with mock.patch.object(W, "today", lambda: "2027-01-10"):
            self.assertTrue(W.started(job("J1")) and W.started(job("J1", start="2027-01-10")))
            self.assertFalse(W.started(job("J1", start="2027-01-11")))
            text = W.show([job("J1", start="2027-01-11"), job("J2", due="2027-01-09"), job("J3", due="2027-01-10")])
        self.assertIn("J1: Finish the checkout (starts 2027-01-11)", text)
        self.assertIn("J2: Finish the checkout (LATE, was due 2027-01-09)", text)
        self.assertEqual(text.count("LATE"), 1)
        self.assertTrue(W.problems(job("J1", due="17 Jan"), self.a))
        self.assertFalse(W.problems(job("J1", start="2027-01-03", due="2027-01-17"), self.a))

    def test_what_one_session_saves_another_reads_and_closes(self):
        self.assertEqual(W.items(self.b), [])   # nothing saved yet is not an error
        W.save(self.a, job("J1", pr=298))
        W.save(self.b, job("J22", waits="akhil"))
        self.assertEqual([i["id"] for i in W.items(self.a)], ["J1", "J22"])
        text = W.show(W.items(self.a))
        self.assertIn("Waiting for Claude:\n  J1: Finish the checkout (pull request 298)\n    next: run the tests", text)
        self.assertIn("Waiting for you:", text)
        W.save(self.a, {**job("J1"), "next": ["merge it"], "touched": "2026-12-24T19:00:00+00:00"})
        first = W.items(self.b)[0]
        self.assertEqual((first["next"], first["at"]), (["merge it"], "2026-12-24T12:00:00+00:00"))   # updated, first date kept
        W.done(self.b, "J1")
        self.assertEqual([i["id"] for i in W.items(self.a)], ["J22"])
        with self.assertRaises(SystemExit):
            W.done(self.a, "J9")

    def test_two_saves_at_the_same_moment_both_stay(self):
        W.save(self.a, job("J1"))
        real, raced = W.fetch, []

        def fetch(root):
            sha = real(root)
            if not raced:
                raced.append(1)
                W.save(self.b, job("J2"))   # b saves after a's look and before a's push
            return sha
        with mock.patch.object(W, "fetch", fetch):
            W.save(self.a, job("J3"))
        self.assertEqual({i["id"] for i in W.items(self.b)}, {"J1", "J2", "J3"})

    def test_nothing_private_and_nothing_empty_goes_on_a_public_branch(self):
        ok = job("J1")
        self.assertEqual(W.problems(ok, W.HERE), [])
        self.assertEqual(W.problems({**ok, "next": ["see run 51621804918 and pull request 298"], "pr": 298}, W.HERE), [])
        for text in ("mail " + "someone" + "@" + "shop.in", "call +91 98" + "765 43210", "call 98765" + "43210", "key gsk_" + "a" * 30):
            self.assertIn("public", W.problems({**ok, "next": [text]}, W.HERE)[0], text)
        self.assertTrue(W.problems({**ok, "next": [" "]}, W.HERE))
        self.assertTrue(W.problems({**ok, "id": "../x"}, W.HERE))
        self.assertIn("which team", W.problems({**ok, "waits": "team"}, W.HERE)[0])

    def test_a_task_the_builder_may_not_do_is_refused_with_the_reason(self):
        root = os.path.dirname(os.path.dirname(W.HERE))
        spec = {"title": "t", "why": "w", "change": "c", "new_files": ["04-extensions/feedback-loop/zz.py", "04-extensions/feedback-loop/test_zz.py"],
                "check": ["python3 04-extensions/feedback-loop/test_zz.py"]}
        self.assertEqual(W.problems({**job("J1"), "spec": spec}, root), [])
        bad = W.problems({**job("J1"), "spec": {**spec, "new_files": ["00-hq/brain/zz.py"]}}, root)
        self.assertTrue(any("out of scope" in b for b in bad), bad)

    def test_the_command_line(self):
        os.chdir(self.a)
        with mock.patch("builtins.print") as out:
            self.assertEqual(W.main(["save", "J1", "--title", "t", "--next", "a", "b"]), 0)
            self.assertEqual(W.main(["save", "J2", "--title", ""]), 1)
            self.assertEqual(W.main(["list", "--json"]), 0)
            self.assertEqual(json.loads(out.call_args[0][0])[0]["next"], ["a", "b"])
            self.assertEqual(W.main(["done", "J1"]), 0)


if __name__ == "__main__":
    unittest.main()
