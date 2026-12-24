#!/usr/bin/env python3
"""Brain v2: one free model route per job and the second-model plan check. Run all brain tests: python3 test_brain.py"""
import json, unittest

from testkit import Fake, make


class MultiModelTests(unittest.TestCase):
    """23 Dec 2026, Akhil: 'Use multi model company brain'."""
    def ok(self, text):
        return lambda body: (200, {"choices": [{"message": {"content": text(body) if callable(text) else text}, "finish_reason": "stop"}]})

    def test_each_job_uses_its_own_route(self):
        seen = []
        def answer(body):
            seen.append(body["model"])
            return 200, {"choices": [{"message": {"content": "hi"}, "finish_reason": "stop"}]}
        call = Fake([("POST", r".", answer)])
        b, _, _ = make(env={"GROQ_API_KEY": "g", "GEMINI_API_KEY": "m", "OPENROUTER_API_KEY": "o"}, models_call=call)
        b.models.ask([{"role": "user", "content": "x"}], job="plan")
        b.models.ask([{"role": "user", "content": "x"}], job="ask")
        b.models.ask([{"role": "user", "content": "x"}], job="check")
        self.assertEqual(seen, ["qwen/qwen3.8-27b", "gemini-3.8-flash", "gemma-4-31b-it"])

    def test_checker_is_another_family(self):
        seen = []
        def answer(body):
            seen.append(body["model"])
            return 200, {"choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}]}
        b, _, _ = make(env={"GROQ_API_KEY": "g", "GEMINI_API_KEY": "m"}, models_call=Fake([("POST", r".", answer)]))
        b.models.ask([{"role": "user", "content": "x"}], job="check", avoid=b.models.family("gemma-4-31b-it"))
        self.assertEqual(seen, ["openai/gpt-oss-120b"])  # Gemma is Google like the planner, so the check goes to another family

    def test_small_context_models_skipped_or_trimmed(self):
        seen = []
        def answer(body):
            seen.append((body["model"], sum(len(m["content"]) for m in body["messages"])))
            return 200, {"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}]}
        b, _, _ = make(env={"GROQ_API_KEY": "g"}, models_call=Fake([("POST", r".", answer)]))
        big = [{"role": "user", "content": "q" + "x" * 30000}]
        self.assertEqual(b.models.ask(big, job="ask"), (None, None))  # Groq's free 8K tokens a minute: too big
        self.assertEqual(b.models.ask(big, job="ask", trim=True)[0], "ok")
        self.assertLessEqual(seen[-1][1], 14000 + 10)

    def test_plan_check_may_only_remove(self):
        def answer(body):
            sysmsg = body["messages"][0]["content"]
            if "check another model" in sysmsg:
                return 200, {"choices": [{"message": {"content": json.dumps(
                    {"drop_top": ["stream:kits", "pr:999"], "drop_run": ["kit-links.yml"], "why": "kits page is live already",
                     "add": ["deals-poster.yml"]})}, "finish_reason": "stop"}]}
            return 200, {"choices": [{"message": {"content": json.dumps(
                {"top": [{"id": "pr:1"}, {"id": "stream:kits"}], "run": [{"workflow": "smoke.yml"}, {"workflow": "kit-links.yml"}]})},
                "finish_reason": "stop"}]}
        t = [("POST", r"/dispatches$", (204, {}))]
        b, call, _ = make(t, env={"GROQ_API_KEY": "g", "OPENROUTER_API_KEY": "o"}, models_call=Fake([("POST", r".", answer)]))
        b.watch = lambda: ({}, [], {}, [{"id": "pr:1", "text": "PR 1 waits", "score": 9},
                                        {"id": "stream:kits", "text": "kits closed", "score": 5}])
        b.st.d["money_now"] = {}
        p = b.plan(force=True)
        self.assertEqual([x["id"] for x in p["top"]], ["pr:1"])
        self.assertEqual([r["workflow"] for r in p["run"]], ["smoke.yml"])
        self.assertEqual(p["checked_by"], "openai/gpt-oss-120b")  # 24 Dec: Nemotron 3 Ultra :free left OpenRouter (404)
        started = [c[1] for c in call.calls if c[0] == "POST"]
        self.assertTrue(all("kit-links" not in u and "deals-poster" not in u for u in started))

    def test_checker_cannot_empty_the_plan(self):
        b, _, _ = make()
        b.models.ask = lambda *a, **k: ('{"drop_top": ["pr:1"], "drop_run": []}', "x")
        plan = {"model": "qwen/qwen3.8-27b", "top": [{"id": "pr:1", "why": "w"}], "run": []}
        b.check_plan(plan, [{"id": "pr:1", "text": "t"}])
        self.assertEqual([x["id"] for x in plan["top"]], ["pr:1"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
