#!/usr/bin/env python3
"""company.py: the brain takes work, closes it only with proof, checks marketing and money, and sends one morning message.
No network, no model. Run: python3 test_company.py"""
import base64, json, unittest

from testkit import R, make
import task_intake


def b64(d):
    return {"content": base64.b64encode(json.dumps(d).encode()).decode()}


JOBS = {"fix-buy-button": {"id": "fix-buy-button", "title": "Fix the buy button", "next": ["fix it"], "waits": "builder",
                           "status": "open", "pr": 401},
        "kit-faq": {"id": "kit-faq", "title": "Write the kit FAQ", "next": ["draft"], "waits": "team", "world": "b3", "status": "open"},
        "sign-gst": {"id": "sign-gst", "title": "GST form", "next": ["sign it"], "waits": "akhil", "status": "open"}}
MONEY = {"date": "2026-12-24", "money": {"n30": 0, "refunds30": 1}, "streams": [
    {"name": "Exam kits", "page": "closed"}, {"id": "ps", "name": "Photo Studio", "page": "open"}, {"name": "PinVeil", "page": "none"}]}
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
          ("GET", r"/contents/00-hq/status/money-loop\.json", (200, json.dumps({"streams": [{"id": "ps", "gates": ["deploy it"]}]}))),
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
        self.assertIn("Fix the buy button: done (PR 401 merged)", text)
        self.assertIn("1. Photo Studio: buy page is open; no sale yet, so it needs visitors; next: deploy it", text)  # closest to a first sale on top
        self.assertIn("Real payments, last 30 days: 0 (refunds 1)", text)
        self.assertIn("Sent back by the checks: hook", text)
        self.assertIn("GST form: sign it", text)  # what needs Akhil
        self.assertIn("Builder tried, not finished: Add a FAQ test (tests failed)", text)  # the night report, joined
        self.assertIn("Builder next: Next small job", text)
        self.assertEqual(out["finished"], 1)
        self.assertTrue(any("handed kit-faq" in a["what"] for a in b.st.d["activity"]))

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
        b.add_task("write a post about the TG TET hub")
        ins = self.dispatched(call)[-1]
        self.assertEqual((ins["cmd"], ins["waits"], ins["world"]), ("add", "team", "marketing"))
        self.assertIn("marketing team has it", tg.calls[-1][2]["text"])
        b.add_task("call 9876543210 about the stall")  # a phone number never reaches the public list
        self.assertEqual(len(self.dispatched(call)), 1)
        with self.assertRaises(B_PolicyError()):
            b.gh.dispatch("brain-task.yml", inputs={"cmd": "add", "id": "x1", "title": "mail me at a@b.co"})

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
