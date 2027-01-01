#!/usr/bin/env python3
"""Tests for agy_read.py with the pretend `agy` and GitHub of test_agy_worker.py. No network, no sign-in. Run: python3 00-hq/antigravity/test_agy_read.py"""
import json, os, subprocess, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_agy_worker as T  # noqa: E402  (it puts the worker's helpers on the path)
import agy_read as R  # noqa: E402

ID = "msg-20270101T092430Z-brain-cb4ba1"


class Reads(T.Worker):
    def setUp(self):
        super().setUp()
        self.hub.files.pop("J1.json")
        hub = f"{self.t}/hub.git"
        self.sha = subprocess.run(["git", "-C", hub, "rev-parse", "main"], capture_output=True, text=True, check=True).stdout.strip()
        subprocess.run(["git", "-C", hub, "update-ref", "refs/pull/407/head", "main"], check=True)
        self.changed, self.repo = ["08-microapps/a.py"], T.W.K.REPO
        plain = self.hub

        def hub_(token, method, path, body=None):
            if path.endswith("/pulls/407"):
                return 200, {"head": {"repo": {"full_name": self.repo}}}
            if "/pulls/407/files" in path:
                return 200, [{"filename": f, "status": "modified", "patch": "+x = 1"} for f in self.changed]
            if "/contents/bridge?" in path:
                return 200, [{"name": n.split("/")[1]} for n in plain.files if n.startswith("bridge/")]
            if "/contents?" in path:
                return 200, [{"name": n} for n in plain.files if "/" not in n]
            return plain(token, method, path, body)
        T.W.K.github = hub_   # the patch of T.Worker puts the old one back
        self.ask()

    def ask(self, **kw):
        m = {"id": ID, "thread": "read-407", "from": "brain", "to": "antigravity", "kind": "ask", "pr": 407, "commit": self.sha[:9], "body": "Read pull request 407.", **kw}
        self.hub.files[f"bridge/{ID}.json"] = json.dumps(m)

    def said(self):
        return [json.loads(v) for k, v in self.hub.files.items() if "-antigravity-" in k and k.startswith("bridge/msg-")]

    def test_the_answer_goes_into_the_inbox_by_itself_and_nothing_is_changed(self):
        self.run_it(write={"README.md": "mine now"}, says="Result: works\nRan: python3 a.py, 3 pass\nWorst fault: none found")
        m, = self.said()
        self.assertEqual((m["reply_to"], m["thread"], m["pr"], m["to"], m["kind"], m["commit"]), (ID, "read-407", 407, "brain", "reply", self.sha[:9]), self.out)
        self.assertIn("Result: works", m["body"])
        self.assertEqual(self.hub.prs, [])
        call, = self.calls()
        self.assertIn("CHANGE.diff", call["in"])
        self.assertIn("Read pull request 407.", call["a"][1])
        self.run_it()
        self.assertEqual(len(self.calls()), 1)      # answered: not read twice

    def test_a_read_goes_before_a_build_job_and_four_a_day(self):
        self.put()
        self.run_it(write=T.CODE, says="Result: fails\nRan: none\nWorst fault: a.py:1")
        self.assertEqual((len(self.said()), self.hub.prs), (1, []))
        self.run_it(write=T.CODE)
        self.assertEqual(len(self.hub.prs), 1)
        with open(f"{self.d}/s/state.json") as f:
            self.assertEqual((json.load(f)["reads"]), 1)

    def test_gold_a_strangers_change_and_an_old_commit_are_not_read(self):
        for kw, want in (({"changed": ["07-trading/x.py"]}, "blind"), ({"repo": "stranger/kalpa-labs"}, "our own repo"), ({"sha": "1234567890"}, "newer commit")):
            with self.subTest(want):
                self.tearDown(), self.doCleanups(), self.setUp()
                for k, v in kw.items():
                    setattr(self, k, v)
                self.ask()
                self.run_it()
                self.assertIn(want, self.said()[0]["body"], self.out)
                self.assertFalse(os.path.exists(f"{self.home}/calls.jsonl") and self.calls())

    def test_no_room_leaves_the_ask_waiting_and_a_broken_read_does_not_block(self):
        self.run_it(error="quota exceeded")
        self.assertEqual((self.said(), self.hub.door()["state"]), ([], "no_room"))
        boom = lambda *a: (_ for _ in ()).throw(RuntimeError("no space"))  # noqa: E731
        keep, R.change = R.change, boom
        self.addCleanup(setattr, R, "change", keep)
        self.run_it()
        self.assertIn("broke off", self.said()[0]["body"])

    def test_a_receipt_takes_an_ask_back(self):
        self.hub.files[f"bridge/ack-{ID}-claude.json"] = "{}"
        self.run_it()
        self.assertEqual(self.said(), [])


if __name__ == "__main__":
    s = unittest.TestSuite(Reads(m) for m in vars(Reads) if m.startswith("test_"))
    sys.exit(0 if unittest.TextTestRunner().run(s).wasSuccessful() else 1)
