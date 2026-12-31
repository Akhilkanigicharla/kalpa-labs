#!/usr/bin/env python3
"""What the brain does when a free model call fails (llm_errors.py). Run: python3 00-hq/brain/test_llm_errors.py
(also run by test_brain.py)."""
import unittest

import llm_errors as E
from testkit import Fake, make

OK = (200, {"choices": [{"message": {"content": "fine"}, "finish_reason": "stop"}]})
KEYS = {"GROQ_API_KEY": "g", "GEMINI_API_KEY": "m", "OPENROUTER_API_KEY": "o"}
MSG = [{"role": "user", "content": "x"}]


class ErrorClassTests(unittest.TestCase):
    def test_classes(self):
        table = {(503, ""): "retry", (0, "URLError"): "retry", (504, ""): "retry", (429, "Rate limit: 30 per minute"): "retry",
                 (429, "tokens per day (TPD): limit 200000"): "day", (429, "You exceeded your current quota, please check your plan and billing details"): "retry",
                 (429, "quotaId: GenerateRequestsPerDayPerProjectPerModel-FreeTier"): "day",
                 (402, "Insufficient credits"): "day", (401, "invalid api key"): "key", (403, ""): "key",
                 (404, "model not found"): "key", (400, "context length exceeded"): "skip", (413, ""): "skip", (418, ""): "cool"}
        for (st, err), want in table.items():
            self.assertEqual(E.classify(st, err), want, (st, err))

    def test_wait_backs_off_with_jitter(self):
        mid = lambda: 0.5
        self.assertEqual([E.wait(a, 503, rand=mid) for a in (1, 2, 3, 6)], [0.5, 1.0, 2.0, 10.0])
        self.assertEqual(E.wait(1, 429, rand=mid), 20.0)
        self.assertTrue(0.45 <= E.wait(1, 500, rand=lambda: 0.0) < 0.5 < E.wait(1, 500, rand=lambda: 0.999) <= 0.55)

    def test_empty_answer(self):
        self.assertTrue(E.empty_answer({"finish_reason": "stop"}, ""))
        self.assertFalse(E.empty_answer({"finish_reason": "length"}, ""))


class AskTests(unittest.TestCase):
    def brain(self, replies):
        seen, it = [], iter(replies)
        def answer(body):
            seen.append(body["model"])
            return next(it, OK)
        b, _, _ = make(env=KEYS, models_call=Fake([("POST", r".", answer)]))
        b.models.sleep = lambda s: seen.append(f"wait {s}")
        return b, seen

    def test_passing_server_error_keeps_the_first_choice(self):
        b, seen = self.brain([(503, {"error": "overloaded"})])
        self.assertEqual(b.models.ask(MSG, job="plan"), ("fine", "qwen/qwen3.8-27b"))
        self.assertEqual(seen[0], seen[2])
        self.assertTrue(seen[1].startswith("wait "))
        self.assertEqual(b.st.d["llm"]["cool"], {})

    def test_two_server_errors_cool_for_an_hour_and_move_on(self):
        b, seen = self.brain([(503, {}), (503, {})])
        text, model = b.models.ask(MSG, job="plan")
        self.assertEqual(text, "fine")
        self.assertNotEqual(model, "qwen/qwen3.8-27b")
        self.assertIn("qwen/qwen3.8-27b", b.st.d["llm"]["cool"])

    def test_refused_key_is_never_retried(self):
        b, seen = self.brain([(401, {"error": "invalid api key"})])
        b.models.ask(MSG, job="plan")
        self.assertEqual(sum(1 for s in seen if s == "qwen/qwen3.8-27b"), 1)
        self.assertNotIn("wait", " ".join(seen))

    def test_too_long_for_one_model_does_not_cool_it(self):
        b, _ = self.brain([(400, {"error": "context length exceeded"})])
        b.models.ask(MSG, job="plan")
        self.assertEqual(b.st.d["llm"]["cool"], {})

    def test_empty_answer_is_retried_once(self):
        empty = (200, {"choices": [{"message": {"content": ""}, "finish_reason": "stop"}]})
        b, seen = self.brain([empty])
        self.assertEqual(b.models.ask(MSG, job="plan"), ("fine", "qwen/qwen3.8-27b"))

    def test_daily_limit_still_cools_for_a_day(self):
        b, _ = self.brain([(429, {"error": "Rate limit reached: tokens per day (TPD)"})])
        b.models.ask(MSG, job="plan")
        self.assertIn("qwen/qwen3.8-27b", b.st.d["llm"]["cool"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
