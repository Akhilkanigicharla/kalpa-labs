#!/usr/bin/env python3
"""Offline tests for bridge.py using a real bare git repo (no network).
Run: python3 00-hq/crew/test_bridge.py"""
import json, os, subprocess, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bridge as B  # noqa: E402
import open_work as W  # noqa: E402


def sh(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


class BridgeTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        hub, self.a, self.b = (os.path.join(t.name, n) for n in ("hub.git", "a", "b"))
        sh(t.name, "init", "-q", "--bare", "-b", "main", hub)
        for c in (self.a, self.b):
            sh(t.name, "clone", "-q", hub, c)
        self.addCleanup(mock.patch.stopall)
        mock.patch.object(W.time, "sleep").start()

    def test_two_way_handoff_thread_and_ack(self):
        m1, bad = B.send(self.a, "claude", "antigravity", "ask", "Review checkout fix", thread="pay-fix", job="J1", pr=422, next_steps=["check tests"])
        self.assertEqual(bad, [])
        self.assertEqual(len(B.inbox(self.b, "antigravity", unread=True)), 1)
        self.assertEqual(B.inbox(self.b, "claude", unread=True), [])
        m2, bad = B.send(self.b, "antigravity", "claude", "reply", "Found CSP blob block", thread="pay-fix", reply_to=m1["id"], job="J1", pr=422)
        self.assertEqual(bad, [])
        _, bad = B.ack(self.b, m1["id"], "antigravity", "handled")
        self.assertEqual(bad, [])
        self.assertEqual(B.inbox(self.b, "antigravity", unread=True), [])
        self.assertEqual(len(B.inbox(self.b, "antigravity", unread=False)), 1)
        self.assertEqual([m["id"] for m in B.thread_view(self.a, "pay-fix")], [m1["id"], m2["id"]])
        self.assertEqual(B.inbox(self.a, "claude", unread=True)[0]["id"], m2["id"])

    def test_any_recipient_reaches_both_without_echoing_sender(self):
        m, bad = B.send(self.a, "brain", "any", "alert", "Main is green again", thread="ops")
        self.assertEqual(bad, [])
        self.assertEqual([x["id"] for x in B.inbox(self.b, "claude", unread=True)], [m["id"]])
        self.assertEqual([x["id"] for x in B.inbox(self.b, "antigravity", unread=True)], [m["id"]])
        self.assertEqual(B.inbox(self.b, "brain", unread=True), [])

    def test_refuses_secrets_emails_phones_tokens_and_ips(self):
        samples = [
            "token sk-1234567890abcdefghijklmnop",
            "write to founder@kalpatest.in",
            "call +91 98765 43210",
            "ssh ubuntu@192.0.2.10",
            "google key ya29" + ".a0AfH6SMBx1234567890",
        ]
        for body in samples:
            msg, bad = B.send(self.a, "antigravity", "claude", "handoff", body)
            self.assertIsNone(msg, body)
            self.assertTrue(bad, body)

    def test_nobody_can_speak_for_akhil(self):
        msg, bad = B.send(self.a, "akhil", "claude", "reply", "Yes, merge it")
        self.assertIsNone(msg)
        self.assertTrue(bad)

    def test_an_ack_in_akhils_name_is_refused_ignored_and_reported(self):
        m, _ = B.send(self.a, "claude", "akhil", "ask", "Merge the shared inbox?")
        rec, bad = B.ack(self.b, m["id"], "akhil", "yes")
        self.assertIsNone(rec)
        self.assertTrue(bad)
        with self.assertRaises(SystemExit), mock.patch("sys.stderr"):
            B.main(["ack", m["id"], "--by", "akhil"])
        fake = f"ack-{m['id']}-akhil.json"   # written past this tool, straight onto the branch
        W.write(self.b, f"{B.DIR}/{fake}", lambda old: {"v": 1, "msg_id": m["id"], "by": "akhil", "at": "1"}, "fake")
        self.assertEqual(B.inbox(self.a, "akhil", unread=True)[0]["acked_by"], [])
        self.assertTrue(any(fake in i for i in B.doctor(self.a)))

    def test_does_not_pollute_open_work_items(self):
        W.write(self.a, "J1.json", lambda old: {"id": "J1", "title": "x", "next": ["y"], "waits": "claude", "status": "open", "at": "1"}, "job")
        B.send(self.a, "antigravity", "claude", "handoff", "All clean")
        self.assertEqual([j["id"] for j in W.items(self.b)], ["J1"])

    def test_status_and_doctor_report_stale_or_healthy_door(self):
        B.send(self.a, "claude", "antigravity", "ask", "Run smoke check")
        self.assertTrue(any("missing" in i for i in B.doctor(self.b)))
        fresh = {"status": "door", "state": "open", "left": {"weekly": 0.8}, "at": B.now().isoformat(timespec="seconds")}
        W.write(self.a, B.DOOR_FILE, lambda old: fresh, "door")
        self.assertEqual(B.doctor(self.b), [])
        st = B.status(self.b)
        self.assertEqual(st["door"]["state"], "open")
        self.assertEqual(st["unread"]["antigravity"], 1)


if __name__ == "__main__":
    unittest.main()
