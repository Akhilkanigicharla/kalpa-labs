#!/usr/bin/env python3
"""Akhil's yes without Claude, the undo side (merge_card.py, 25 Dec 2026): when main is red after a change merged on his
Yes, he gets an Undo card and nothing is reverted without his tap; a cancelled run is "not known", never fine; main that
was already red before the merge offers no undo; two cards never share an id."""
import json, os, re, unittest
from datetime import timedelta

import merge_card as M
from testkit import OWNER, R, make

HEAD, MERGE = "a" * 40, "b" * 40


class Undo(unittest.TestCase):
    PARENT, NEWEST = "c" * 40, "d" * 40

    def brain(self, merge_checks, parent_checks=(), newest_checks=()):
        b, gh, tg = make([("GET", rf"/repos/{R}/commits/{MERGE}/check-runs", (200, {"check_runs": merge_checks})),
                          ("GET", rf"/repos/{R}/commits/{self.PARENT}/check-runs", (200, {"check_runs": list(parent_checks)})),
                          ("GET", rf"/repos/{R}/commits/{self.NEWEST}/check-runs", (200, {"check_runs": list(newest_checks)})),
                          ("GET", rf"/repos/{R}/commits/{MERGE}$", (200, {"parents": [{"sha": self.PARENT}]})),
                          ("GET", rf"/repos/{R}/actions/runs\?branch=main", (200, {"workflow_runs": [{"head_sha": self.NEWEST}]})),
                          ("POST", rf"/repos/{R}/actions/workflows/brain-undo\.yml/dispatches", (204, {}))])
        b.st.d["merged"] = {"346": {"sha": MERGE, "head": HEAD, "green": ["test", "gate"], "at": M.iso(M.now_utc()),
                                    "state": "watching"}}
        return b, gh, tg

    def c(self, name, conclusion, status="completed"):
        return {"name": name, "status": status, "conclusion": conclusion}

    def test_main_red_after_the_merge_asks_him_and_reverts_only_on_his_tap(self):
        b, gh, tg = self.brain([self.c("test", "failure"), self.c("gate", "success")])
        self.assertEqual(M.undo_check(b), ["346"])
        self.assertFalse([c for c in gh.calls if c[0] == "POST"])  # nothing reverted on its own
        (aid, a), = b.st.d["approvals"].items()
        self.assertIn("Main is red after PR 346", [c for c in tg.calls if c[1].endswith("/sendMessage")][-1][2]["text"])
        a.update(status="approved", by=OWNER)
        b.execute(a)
        post = [c for c in gh.calls if c[0] == "POST"][-1]
        self.assertEqual(post[2]["inputs"], {"pr": "346", "sha": MERGE})

    def test_two_undo_cards_never_share_an_id(self):
        b, gh, tg = self.brain([self.c("test", "failure")])
        b.st.d["merged"]["350"] = dict(b.st.d["merged"]["346"])
        M.undo_check(b)
        cards = [c[2] for c in tg.calls if c[1].endswith("/sendMessage")]
        ids = [re.findall(r"bk:y:([^\"]+)\"", json.dumps(c))[0] for c in cards]
        self.assertEqual(len(set(ids)), 2)
        self.assertEqual(b.st.d["approvals"][ids[0]]["inputs"]["pr"], "346")

    def test_main_already_red_before_the_merge_offers_no_undo(self):
        b, gh, tg = self.brain([self.c("test", "failure")], parent_checks=[self.c("test", "failure")])
        self.assertEqual(M.undo_check(b), [])
        self.assertEqual(b.st.d["approvals"], {})
        self.assertIn("already red before PR 346", [c for c in tg.calls if c[1].endswith("/sendMessage")][-1][2]["text"])

    def test_red_only_on_a_later_commit_says_the_cause_is_unknown_and_offers_no_undo(self):
        b, gh, tg = self.brain([self.c("test", "cancelled"), self.c("gate", "cancelled")],
                               parent_checks=[self.c("test", "cancelled")], newest_checks=[self.c("test", "failure")])
        self.assertEqual(M.undo_check(b), [])
        self.assertEqual(b.st.d["approvals"], {})
        self.assertIn("cause is not known", [c for c in tg.calls if c[1].endswith("/sendMessage")][-1][2]["text"])

    def test_an_older_add_never_undoes_a_newer_remove(self):
        import subprocess, sys, tempfile, yaml
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        y = yaml.safe_load(open(os.path.join(root, ".github/workflows/brain-ready.yml"), encoding="utf-8"))
        run = y["jobs"]["ready"]["steps"][0]["run"]
        code = run.split('sudo python3 -c "', 1)[1].rsplit("\"'", 1)[0].replace('\\"', '"')
        path = os.path.join(tempfile.mkdtemp(), "ready.json")
        code = code.replace("/var/lib/kalpa-brain/ready.json", path).replace('os.system("chown kalpabrain:kalpabrain " + t); ', "")
        for action, run_id in (("add", 3), ("remove", 5), ("add", 4)):  # the add of run 4 lands last
            subprocess.run([sys.executable, "-c", code], check=True, capture_output=True, text=True, input=json.dumps(
                {"action": action, "pr": "346", "sha": HEAD, "words": "w" * 30, "by": "x", "at": "t", "run": run_id}))
        self.assertNotIn("346", json.load(open(path, encoding="utf-8")))

    def test_cancelled_checks_are_not_proof_main_is_fine(self):
        b, _, _ = self.brain([self.c("test", "cancelled"), self.c("gate", "cancelled")])
        M.undo_check(b)
        self.assertEqual(b.st.d["merged"]["346"]["state"], "watching")

    def test_a_check_that_was_not_green_on_the_change_asks_nothing(self):
        b, gh, _ = self.brain([self.c("tab-lifeboat", "failure"), self.c("test", "success"), self.c("gate", "success")])
        self.assertEqual(M.undo_check(b), [])
        self.assertEqual(b.st.d["approvals"], {})

    def test_an_unreadable_answer_or_a_paused_brain_does_not_crash_the_watch(self):
        b, gh, _ = self.brain([])
        gh.table[0] = ("GET", rf"/repos/{R}/commits/{MERGE}/check-runs", (502, {}))
        self.assertEqual(M.undo_check(b), [])
        b, _, _ = self.brain([self.c("test", "failure")])
        b.st.set_paused(True)
        M.undo_check(b)

    def test_after_24_hours_the_watch_ends(self):
        b, _, _ = self.brain([])
        M.undo_check(b, now=M.now_utc() + timedelta(hours=25))
        self.assertEqual(b.st.d["merged"]["346"]["state"], "watch ended")

    def test_the_undo_and_ready_workflows_hold_their_lines(self):
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        undo = open(os.path.join(root, ".github/workflows/brain-undo.yml"), encoding="utf-8").read()
        for guard in ("not among main's last 600 commits", "is not the merge of PR", "does not apply cleanly; nothing pushed"):
            self.assertIn(guard, undo)
        cfg = json.load(open(os.path.join(root, "00-hq/brain/config.json"), encoding="utf-8"))
        self.assertIn("brain-ready.yml", cfg["never_touch"])        # the brain cannot add to its own list
        self.assertIn("brain-undo.yml", cfg["gated_dispatch"])      # an undo needs his Yes
        self.assertNotIn("brain-undo.yml", cfg["hands"])


if __name__ == "__main__":
    unittest.main()
