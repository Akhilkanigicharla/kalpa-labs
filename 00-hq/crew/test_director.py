#!/usr/bin/env python3
"""Tests for 00-hq/crew/director.py: money-first scoring, capability routing, safety gates, simultaneous Claude <->
Antigravity dispatch, idempotency, auto cross-review, stall alerts, and privacy blocking. No network."""
import datetime as dt, os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import director as D  # noqa: E402


class FakeBridge:
    def __init__(self, initial=(), now="2027-01-01T12:00:00Z"):
        self.msgs = [dict(m) for m in initial]
        self.seq, self.now = 0, now

    def everything(self, root):
        return [dict(m) for m in self.msgs]

    def send(self, root, sender, to, kind, body, thread="general", reply_to="", job="", pr=0, branch="", commit="", next_steps=None, refs=None):
        self.seq += 1
        msg = {"id": f"msg-20270101T12000{self.seq:01d}Z-{sender}-{self.seq:06x}", "at": self.now,
               "from": sender, "to": to, "kind": kind, "body": body, "thread": thread, "reply_to": reply_to,
               "job": job, "pr": pr, "branch": branch, "commit": commit, "next": list(next_steps or []), "acked_by": []}
        self.msgs.append(msg)
        return msg, []

    def ack(self, root, msg_id, by, note=""):
        for m in self.msgs:
            if m["id"] == msg_id:
                m.setdefault("acked_by", []).append(by)
                return {"msg_id": msg_id, "by": by, "note": note}, []
        return None, ["missing"]


class FakeOpenWork:
    def __init__(self, initial=()):
        self.store = {j["id"] + ".json": dict(j) for j in initial}

    def items(self, root):
        return [dict(v) for v in self.store.values() if v.get("status") == "open"]

    def started(self, job, day=None):
        return str(job.get("start") or "") <= (day or "2027-01-01")

    def problems(self, item, root):
        return [] if item.get("id") and item.get("title") and item.get("next") else ["invalid"]

    def write(self, root, name, change, message):
        self.store[name] = change(self.store.get(name))
        return self.store[name]


class DirectorRoutingTests(unittest.TestCase):
    def test_money_score_ranks_revenue_first(self):
        rev, _ = D.money_score("Fix checkout buy button conversion", ["Verify pay flow"], world="b1", urgent=1)
        growth, _ = D.money_score("Launch Chrome Web Store listing", ["Update screenshots"], world="b4", urgent=2)
        chore, _ = D.money_score("Tidy internal README links", ["Check formatting"], world="hq", urgent=3)
        self.assertGreater(rev, growth)
        self.assertGreater(growth, chore)

    def test_capability_routing_and_safety_boundaries(self):
        # Restricted paths/worlds MUST NEVER assign antigravity as primary builder
        p_trade = D.classify("Audit gold bot entry filters", ["Run replay"], world="b7", files=["07-trading/bot.py"])
        self.assertEqual((p_trade["primary"], p_trade["partner"], p_trade["needs_akhil"]), ("claude", "antigravity", True))

        p_wf = D.classify("UI check workflow", ["Update CI"], files=[".github/workflows/quality.yml"])
        self.assertEqual((p_wf["primary"], p_wf["partner"], p_wf["needs_akhil"]), ("claude", "antigravity", True))

        p_paycode = D.classify("Fix Tab Lifeboat checkout button on mobile 390px", ["Verify Razorpay pay flow"], world="b4", urgent=1)
        self.assertEqual((p_paycode["primary"], p_paycode["partner"], p_paycode["needs_akhil"]), ("claude", "antigravity", True))

        # Human-only money/account/live-go gate
        p_gate = D.classify("Go live with Razorpay billing", ["Deploy live site"], world="b1")
        self.assertEqual((p_gate["primary"], p_gate["partner"], p_gate["needs_akhil"]), ("akhil", "claude", True))

        # UI / browser / audit -> Antigravity primary, Claude partner
        p_ui = D.classify("Mobile 390px tap sweep and UI-155 audit", ["Fix layout overlap"], world="b4", files=["04-extensions/src/popup.css"])
        self.assertEqual((p_ui["primary"], p_ui["partner"], p_ui["needs_akhil"]), ("antigravity", "claude", False))

        # Core backend -> Claude primary, Antigravity partner
        p_core = D.classify("Refactor SQLite queue lock", ["Add retry test"], world="hq", files=["00-hq/brain/knowledge.py"])
        self.assertEqual((p_core["primary"], p_core["partner"]), ("claude", "antigravity"))

        # Free builder (spec) & free agent team (drafts)
        p_spec = D.classify("Small helper", ["Run unit test"], has_spec=True)
        self.assertEqual((p_spec["primary"], p_spec["partner"]), ("builder", "antigravity"))

        p_team = D.classify("Write Telugu copy and outreach list", ["Save draft"], world="b1")
        self.assertEqual((p_team["primary"], p_team["partner"]), ("team", "claude"))


class DirectorLoopTests(unittest.TestCase):
    def test_simultaneous_intake_preserves_fields_and_is_idempotent(self):
        br = FakeBridge()
        ow = FakeOpenWork([{"id": "M-UI", "title": "old", "next": ["old"], "status": "open", "start": "2027-01-01", "due": "2027-01-05", "owner": "akhil"}])
        now = dt.datetime(2027, 1, 1, 12, 0, tzinfo=dt.timezone.utc)
        res, bad = D.intake(".", br, ow, "M-UI", "Mobile 390px UI-155 audit", ["Check popup", "Fix overlap"],
                            world="b4", files=["04-extensions/src/popup.css"], check_claims=False, now=now)
        self.assertEqual(bad, [])
        self.assertEqual((res["plan"]["primary"], res["plan"]["partner"]), ("antigravity", "claude"))
        self.assertEqual({m["to"] for m in br.msgs}, {"antigravity", "claude"})
        self.assertIn("[PRIMARY]", br.msgs[0]["body"])
        self.assertIn("[PARTNER]", br.msgs[1]["body"])
        saved = ow.store["M-UI.json"]
        self.assertEqual((saved["start"], saved["due"], saved["owner"]), ("2027-01-01", "2027-01-05", "akhil"))
        # Running intake twice never duplicates bridge messages
        res2, bad2 = D.intake(".", br, ow, "M-UI", "Mobile 390px UI-155 audit", ["Check popup"], world="b4", check_claims=False, now=now)
        self.assertEqual((bad2, res2["sent"], len(br.msgs)), ([], [], 2))

    def test_refuses_private_data_and_path_traversal(self):
        br, ow = FakeBridge(), FakeOpenWork()
        res, bad = D.intake(".", br, ow, "BAD-1", "Email test@gmail.com with key", ["step"], check_claims=False)
        self.assertIsNone(res)
        self.assertTrue(any("private data" in b for b in bad))
        res2, bad2 = D.intake(".", br, ow, "BAD-2", "Fix file", ["step"], files=["../secrets.env"], check_claims=False)
        self.assertIsNone(res2)
        self.assertTrue(any("unsafe file path" in b for b in bad2))
        self.assertEqual(len(br.msgs), 0)

    def test_run_auto_intake_cross_review_stall_and_pause(self):
        now = dt.datetime(2027, 1, 1, 12, 0, tzinfo=dt.timezone.utc)
        br = FakeBridge([{"id": "msg-in-1", "at": "2027-01-01T11:55:00Z", "from": "claude", "to": "brain", "kind": "ask",
                          "thread": "mission-REV-1", "acked_by": [],
                          "body": "Title: Fix checkout conversion bug\nNext: Patch handler; Add edge test\nWorld: b1\nUrgent: 1"}],
                        now=now.isoformat().replace("+00:00", "Z"))
        ow = FakeOpenWork()
        self.assertEqual(D.run(".", br, ow, now, paused=True), [])
        self.assertEqual(len(br.msgs), 1)
        did = D.run(".", br, ow, now, pulls={"workflow_runs": []}, paused=False)
        self.assertTrue(any("intake REV-1: claude + antigravity" in x for x in did))
        self.assertIn("brain", br.msgs[0]["acked_by"])
        self.assertEqual({m["to"] for m in br.msgs[1:]}, {"claude", "antigravity"})
        self.assertEqual(D.run(".", br, ow, now, pulls=[], paused=False), [])
        # Plain word "defaced" does NOT trigger false commit cross-review
        br.send(".", "claude", "brain", "status", "Checked defaced markup, still coding", thread="mission-REV-1")
        self.assertEqual(D.run(".", br, ow, now, pulls=[], paused=False), [])
        # Primary reports PR #499 -> Brain automatically triggers cross-review to Antigravity (once!)
        br.send(".", "claude", "brain", "reply", "Opened PR #499 at commit abc1234", thread="mission-REV-1", pr=499, commit="abc1234")
        did_rev = D.run(".", br, ow, now, pulls=[], paused=False)
        self.assertTrue(any("cross-review REV-1 -> antigravity (PR 499)" in x for x in did_rev))
        self.assertEqual(D.run(".", br, ow, now, pulls=[], paused=False), [])
        # After 25h quiet on high-money mission -> single stall alert, throttled for next 24h
        later = now + dt.timedelta(hours=25)
        br.now = later.isoformat().replace("+00:00", "Z")
        did_stall = D.run(".", br, ow, later, pulls=[], paused=False)
        self.assertTrue(any("stalled alert REV-1" in x for x in did_stall))
        br.now = (later + dt.timedelta(minutes=30)).isoformat().replace("+00:00", "Z")
        self.assertEqual(D.run(".", br, ow, later + dt.timedelta(minutes=30), pulls=[], paused=False), [])

    def test_active_cap_limits_simultaneous_open_missions(self):
        now = dt.datetime(2027, 1, 1, 12, 0, tzinfo=dt.timezone.utc)
        jobs = [{"id": f"M-{i}", "title": f"Backend cache fix {i}", "next": ["Write test"], "waits": "claude",
                 "status": "open", "world": "b1", "at": f"2027-01-01T10:0{i}:00Z"} for i in range(5)]
        br, ow = FakeBridge(), FakeOpenWork(jobs)
        did1 = D.run(".", br, ow, now, pulls=[])
        self.assertEqual(sum(x.startswith("dispatched ") for x in did1), D.AT_ONCE)
        self.assertEqual(D.run(".", br, ow, now, pulls=[]), [])

    def test_a_job_keeps_its_holder_and_held_or_gold_jobs_stay_out(self):
        """2 Jan 2027, Claude's attack on the first version, run on the real list: it moved a job from Claude to Antigravity, picked
        two jobs marked HELD first, and would have sent gold work (blind check) into the public inbox."""
        now = dt.datetime(2027, 1, 1, 12, 0, tzinfo=dt.timezone.utc)
        job = lambda i, title: {"id": i, "title": title, "next": ["write it"], "waits": "claude", "status": "open", "world": "b5", "at": "2027-01-01T10:00:00Z"}
        ow = FakeOpenWork([job("book-6", "HELD. Book 6 of 22: launch on the store"), job("gold-all", "Gold: audit the sales of every rule"),
                           job("faq", "Map Story FAQ: research what a buyer asks before the checkout page")])
        br = FakeBridge()
        did = D.run(".", br, ow, now, pulls=[])
        self.assertEqual([x.split(":")[0] for x in did], ["dispatched faq"])
        self.assertEqual(ow.store["faq.json"]["waits"], "claude")
        self.assertEqual({m["thread"] for m in br.msgs}, {"mission-faq"})

    def test_his_steps_are_always_marked(self):
        his = ("Buy a domain for BotBhai", "Post the launch on Telegram", "Publish 2.8.1 to the Chrome Web Store", "Email the 20 prospects",
               "Merge pull request 423", "Create the Dodo products", "Put 10,000 rupees on the account", "Delete the old database",
               "Message 5 buyers on WhatsApp", "Raise the video to $49", "Deploy the site", "Open a Workana account", "Cold email 5 YouTube channels")
        for t in his:
            self.assertTrue(D.classify(t, ["do it"], world="b1")["needs_akhil"], t)
        for t in ("Refactor the queue lock", "Fix a merge conflict in the queue", "Write five help answers", "Check the buy button on a phone"):
            self.assertFalse(D.classify(t, ["add a test"], world="b1")["needs_akhil"], t)


if __name__ == "__main__":
    unittest.main()
