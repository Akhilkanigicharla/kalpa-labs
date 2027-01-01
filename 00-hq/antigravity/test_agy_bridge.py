#!/usr/bin/env python3
"""Tests for agy_worker bridge handoffs, IP masking, and branch overwrite protection.
Run: python3 00-hq/antigravity/test_agy_bridge.py"""
import json, os, subprocess, sys, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import agy_worker as W  # noqa: E402
import test_agy_worker as T  # noqa: E402


class BridgeWorkerTests(T.Worker):
    def runTest(self):
        pass

    def test_bridge_handoff_and_signed_out_alert_are_sent(self):
        self.run_it(write=T.CODE, says="Done from 192.0.2.55")
        msgs = [json.loads(v) for k, v in self.hub.files.items() if k.startswith("bridge/msg-")]
        self.assertEqual(len(msgs), 1)
        self.assertEqual((msgs[0]["from"], msgs[0]["to"], msgs[0]["kind"], msgs[0]["job"]), ("antigravity", "claude", "handoff", "J1"))
        self.assertEqual(msgs[0]["body"], "J1: draft 501")
        self.assertIn("[ip]", self.hub.prs[0]["body"])
        self.assertNotIn("192.0.2.55", self.hub.prs[0]["body"])
        noon = W.dt.datetime(2027, 1, 2, 6, tzinfo=W.dt.timezone.utc)
        with mock.patch.object(W, "now", lambda: noon):
            self.run_it(signed_in=False)
        alerts = [json.loads(v) for k, v in self.hub.files.items() if k.startswith("bridge/msg-") and '"alert"' in v]
        self.assertEqual(len(alerts), 1)

    def test_refuses_to_overwrite_non_antigravity_branch_commits(self):
        self.hub.files.pop("J1.json", None)
        self.hub.files["J9.json"] = json.dumps({"id": "J9", "title": "t", "next": ["x"], "waits": "antigravity", "status": "open", "spec": T.SPEC, "at": "1"})
        other = f"{self.d}/other"
        subprocess.run(["git", "clone", "-q", f"file://{self.t}/hub.git", other], check=True)
        subprocess.run(["git", "-C", other, "checkout", "-qb", "agy/j9"], check=True)
        with open(f"{other}/note.txt", "w") as f:
            f.write("claude review commit\n")
        subprocess.run(["git", "-C", other, "add", "note.txt"], check=True)
        subprocess.run(["git", "-C", other, "-c", "user.name=claude", "-c", "user.email=c@localhost", "commit", "-qm", "review"], check=True)
        subprocess.run(["git", "-C", other, "push", "-q", "origin", "agy/j9"], check=True)
        self.run_it(write=T.CODE)
        self.assertEqual(self.hub.prs, [])
        self.assertIn("refusing overwrite", self.hub.job("J9")["last"])
        subprocess.run(["git", "-C", other, "push", "-q", "origin", "--delete", "agy/j9"], check=True)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(BridgeWorkerTests)
    sys.exit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
