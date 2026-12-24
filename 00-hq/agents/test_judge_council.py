#!/usr/bin/env python3
"""judge_council.py: three judges from three families for legal, money and public copy; one judge for the rest."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import judge_council as jc  # noqa: E402
from runner import JUDGES, family, judges_for  # noqa: E402

ENV = {"GROQ_API_KEY": "g", "GEMINI_API_KEY": "m", "ZAI_API_KEY": "z", "OPENROUTER_API_KEY": "o"}
OK = "SCORES accuracy=4 usefulness=4 complete=4 rules=5\nPASS"


def fake(answers):
    calls = []

    def call(models, messages, env, post):
        calls.append([m[2] for m in models])
        return answers.get(models[0][2], OK), models[0][2]
    return call, calls


class JudgeCouncilTests(unittest.TestCase):
    def test_routine_work_keeps_one_judge(self):
        call, calls = fake({})
        jc.judge(call, judges_for("gemma-4-31b-it"), [], ENV, None, "code", family)
        self.assertEqual(len(calls), 1)

    def test_public_copy_gets_three_families_and_passes_by_majority(self):
        call, calls = fake({"qwen/qwen3.8-27b": "SCORES accuracy=2 usefulness=4 complete=4 rules=4\nFIX:\n- price not in facts"})
        text, label = jc.judge(call, judges_for("gemma-4-31b-it"), [], ENV, None, "copy", family)
        self.assertEqual(len(calls), 3)
        self.assertEqual(len({family(c[0]) for c in calls}), 3)
        self.assertNotIn("google", {family(c[0]) for c in calls})  # never the writer's family
        self.assertTrue(text.endswith("PASS"))
        self.assertIn("2 of 3 PASS", label)

    def test_one_rules_break_fails_even_a_majority(self):
        call, _ = fake({"glm-4.7-flash": "SCORES accuracy=4 usefulness=4 complete=4 rules=2\nFIX:\n- personal data in line 3"})
        text, _ = jc.judge(call, judges_for("gemma-4-31b-it"), [], ENV, None, "legal", family)
        self.assertTrue(text.split("\n")[1].startswith("FIX"))
        self.assertIn("personal data in line 3", text)

    def test_one_judge_free_falls_back_to_the_chain(self):
        call, calls = fake({})
        jc.judge(call, judges_for("gemma-4-31b-it"), [], {"OPENROUTER_API_KEY": "o"}, None, "advice", family)
        self.assertEqual(len(calls), 1)  # one family keyed: no council, the usual chain
        self.assertGreater(len(calls[0]), 1)

    def test_panel_order(self):
        seats = jc.panel(JUDGES, ENV, family)
        self.assertEqual([family(s[2]) for s in seats], ["openai", "qwen", "google"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
