#!/usr/bin/env python3
"""company.py: the brain takes work, closes it only with proof, checks marketing and money, and sends one morning message.
No network, no model. Run: python3 test_company.py"""
import base64, json, re, unittest

from testkit import R, make as make_brain


def make(t):
    b, call, tg = make_brain(t)
    b.page_now = lambda st: PAGES.get(st.get("buy_url"), "none")  # no network in tests
    return b, call, tg
import task_intake


def b64(d):
    return {"content": base64.b64encode(json.dumps(d).encode()).decode()}


JOBS = {"fix-buy-button": {"id": "fix-buy-button", "title": "Fix the buy button", "next": ["fix it"], "waits": "builder",
                           "status": "open", "pr": 401},
        "kit-faq": {"id": "kit-faq", "title": "Write the kit FAQ", "next": ["draft"], "waits": "team", "world": "b3", "status": "open"},
        "sign-gst": {"id": "sign-gst", "title": "GST form", "next": ["sign it"], "waits": "akhil", "status": "open"}}
MONEY = {"date": "2026-12-24", "money": {"n30": 0, "refunds30": 1}, "streams": [
    {"name": "Exam kits", "page": "closed"}, {"id": "ps", "name": "Photo Studio", "page": "open"}, {"name": "PinVeil", "page": "none"}]}
LOOP = [{"id": "kits", "name": "Exam kits (₹199)", "buy_url": "https://x/kits"}, {"id": "ps", "name": "Photo Studio", "buy_url": "https://x/ps"},
        {"id": "ms", "name": "Map Story and Chart Story (₹299)", "buy_url": "https://x/ms"}, {"id": "pinveil", "name": "PinVeil"}]
PAGES = {"https://x/kits": "closed", "https://x/ps": "open", "https://x/ms": "open"}
QUEUE = {"items": [{"status": "posted", "results": {"telegram": {"ok": True, "at": "2026-12-24T06:00"}}},
                   {"status": "dropped", "problems": ["hook: first line too long"]}, {"status": "expired"}]}


def table(team_status=None, merged=True):
    t = [("GET", rf"/contents\?ref=open-work$", (200, [{"name": f"{k}.json"} for k in JOBS] + [{"name": "state.json"}]))]
    t += [("GET", rf"/contents/{k}\.json\?ref=open-work$", (200, b64(v))) for k, v in JOBS.items()]
    t += [("GET", r"/pulls/401$", (200, {"merged_at": "2026-12-24T20:00:00Z" if merged else None})),
          ("GET", r"/pulls\?state=closed", (200, [])),
          ("GET", r"/contents/00-hq/tasks/b3\.json", (200, json.dumps(
              [{"id": "OW-kit-faq", "status": team_status, "output": "00-hq/knowledge/OW-kit-faq.md", "vigil_notes": "FIX: thin"}]
              if team_status else []))),
          ("GET", r"/contents/00-hq/status/money\.json", (200, json.dumps(MONEY))),
          ("GET", r"/contents/00-hq/status/money-loop\.json", (200, json.dumps({"streams": LOOP}))),
          ("GET", r"/contents/00-hq/marketing/autopilot/queue/", (200, json.dumps(QUEUE))),
          ("GET", r"/workflows/scorecard\.yml/runs", (200, {"workflow_runs": []})),
          ("GET", r"/contents/00-hq/autoship/queue\.json", (200, json.dumps({"items": [
              {"status": "failed", "title": "Add a FAQ test", "last_try": "2099-01-01T00:00:00Z", "why_status": "tests failed"},
              {"status": "ready", "title": "Next small job", "priority": "P1"}]}))),
          ("POST", r"/dispatches$", (204, {}))]
    return t


class CompanyTests(unittest.TestCase):
    def dispatched(self, call):
        return [c[2]["inputs"] for c in call.calls if c[1].endswith("/dispatches")]

    def test_one_morning_cycle(self):
        b, call, tg = make(table())
        out = b.company()
        ins = self.dispatched(call)
        self.assertIn({"cmd": "done", "id": "fix-buy-button", "proof": "PR 401 merged"}, ins)  # proof: the merged PR
        self.assertIn({"cmd": "team", "id": "kit-faq"}, ins)  # handed to its team, not marked done
        self.assertFalse(any(i.get("cmd") == "done" and i["id"] == "kit-faq" for i in ins))
        text = [c[2]["text"] for c in tg.calls if c[1].endswith("/sendMessage")][-1]
        self.assertTrue(text.startswith("🧠 Morning, Sir. 1 thing needs you.\n1. GST form: sign it"))  # what needs him first
        self.assertLessEqual(len(text.splitlines()), 12)
        self.assertNotIn("PR 401", text)  # PR numbers stay behind /more
        self.assertIn("Taking payments now: Photo Studio, Map Story and Chart Story.", text)  # each page looked at now
        self.assertIn("0 real sales in 30 days (sales ledger, 2026-12-24)", text)
        b.more()
        more = tg.calls[-1][2]["text"]
        self.assertIn("Fix the buy button: done (PR 401 merged)", more)
        self.assertIn("Sent back by the checks: hook", more)
        self.assertIn("Builder tried, not finished: Add a FAQ test (tests failed)", more)  # the night report, joined
        self.assertRegex(more, r"- Exam kits: buy page closed \(\d\d \w+ check\)")
        self.assertEqual(out["finished"], 1)
        self.assertTrue(any("handed kit-faq" in a["what"] for a in b.st.d["activity"]))

    def test_start_and_due_dates(self):
        old = JOBS["kit-faq"]
        try:
            JOBS["kit-faq"] = {**old, "start": "2099-01-01"}
            b, call, _ = make(table())
            b.run_work()
            self.assertNotIn({"cmd": "team", "id": "kit-faq"}, self.dispatched(call))  # not before its day
            JOBS["kit-faq"] = {**old, "start": "2026-01-01", "due": "2026-01-02"}
            b, call, _ = make(table())
            self.assertIn("LATE (was due 2026-01-02): Write the kit FAQ", b.run_work()[3])
            self.assertIn({"cmd": "team", "id": "kit-faq"}, self.dispatched(call))
        finally:
            JOBS["kit-faq"] = old

    def test_team_output_is_the_proof_and_two_failures_stop(self):
        b, call, _ = make(table("review"))
        b.company()
        self.assertIn({"cmd": "done", "id": "kit-faq", "proof": "file 00-hq/knowledge/OW-kit-faq.md (judges passed it)"},
                      self.dispatched(call))
        b, call, tg = make(table("rejected", merged=False))
        b.st.d["company"] = {"jobs": {"kit-faq": {"tries": 1, "handed": "x"}}}
        b.company()
        text = [c[2]["text"] for c in tg.calls if c[1].endswith("/sendMessage")][-1]
        self.assertIn("failed it twice", text)
        self.assertNotIn({"cmd": "team", "id": "kit-faq"}, self.dispatched(call))

    def test_task_from_telegram_and_the_policy(self):
        b, call, tg = make(table())
        words = "write a post about the TG TET hub; call 98 765 43210"
        b.add_task(words)
        ins = self.dispatched(call)[-1]
        self.assertEqual(set(ins), {"cmd", "id", "waits"})  # his words never reach the public run, even refused ones
        self.assertRegex(ins["id"], r"^akhil-\d{4}-\d{6}$")
        self.assertNotIn("TET", json.dumps(self.dispatched(call)))
        self.assertEqual(b.st.d["private_jobs"][ins["id"]]["words"], words)
        self.assertIn("marketing team", tg.calls[-1][2]["text"])
        b.add_task("list")
        self.assertIn("TG TET hub", tg.calls[-1][2]["text"])
        for bad in ({"title": "anything"}, {"next": "anything"}):
            with self.assertRaises(B_PolicyError()):
                b.gh.dispatch("brain-task.yml", inputs={"cmd": "add", "id": "akhil-1225-180000", **bad})

    def test_his_decisions_and_a_tenfold_jump(self):
        b, _, tg = make(table())
        b.cfg["company"] = {"decisions": {"ps": "you took it off sale (your word, 24 Dec)"}}
        head, rows = b.money_board()
        self.assertRegex(dict(rows)["Photo Studio"], r"still takes payments \(\d\d \w+\), though you took it off sale .*please check$")
        self.assertEqual(rows[0][0], "Map Story and Chart Story")  # the one that really sells comes first
        log = "##[group]Run python3 test_scorecard.py\nTab Lifeboat users (Chrome Web Store): 1234\n##[group]Run python3 scorecard.py --send\nTab Lifeboat users (Chrome Web Store): 4\n"
        b.gh.get = lambda path, raw=False: log if path.endswith("/logs") else {"workflow_runs": [{"id": 1, "created_at": "2026-12-24T16:00:00Z"}], "jobs": [{"id": 2}]}
        self.assertEqual(b.marketing_scorecard()["nums"]["Tab Lifeboat users"], "4")  # the test step's fixture is never read
        log = log.replace("): 4", "): 400")
        self.assertIn("not trusted, checking", b.marketing_scorecard()["nums"]["Tab Lifeboat users"])

    def test_ceo_money_note_goes_behind_more(self):
        from money_note import ceo_note
        log = "# CEO autopilot\n\n```\n💰 Kalpa money · Fri 25 Dec\nSales: today ₹0\n🟢 Taking money: Photo Studio\n👉 Your part: tap\n🧭 Today's CEO picks (rules): b8 Sutra: FAQ\nRuns on free tools; no Claude needed.\n```\n"
        def read(path):
            if re.search(r"/log/ceo/\d{4}-\d\d-\d\d\.md$", path):  # any day: the note is looked up by today's date
                return log
            raise RuntimeError("404")
        out = ceo_note(read)
        self.assertRegex(out[0], r"^CEO job's money note \(\d{4}-\d\d-\d\d, 09:10\):$")
        self.assertIn("🧭 Today's CEO picks (rules): b8 Sutra: FAQ", out)
        self.assertFalse(any("Runs on free tools" in x or "Taking money" in x or "Your part" in x for x in out))
        self.assertEqual(ceo_note(lambda p: (_ for _ in ()).throw(RuntimeError("404"))), [])

    def test_paused_does_nothing(self):
        b, call, _ = make(table())
        b.st.set_paused(True)
        self.assertEqual(b.company(), {"paused": True})
        self.assertEqual(self.dispatched(call), [])

    def test_intake_refuses_private_text(self):
        bad = task_intake.problems({"id": "a1", "title": "ring +91 98765 43210", "next": ["x"], "waits": "builder"})
        self.assertTrue(bad)
        self.assertEqual(task_intake.problems({"id": "a1", "title": "kit FAQ", "next": ["x"], "waits": "team", "world": "b3"}), [])


def B_PolicyError():
    from testkit import B
    return B.PolicyError


if __name__ == "__main__":
    unittest.main(verbosity=1)
