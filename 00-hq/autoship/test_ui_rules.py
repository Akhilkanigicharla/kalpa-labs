#!/usr/bin/env python3
import json, os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "agents"))
import build_tasks as B, ui_rules as U  # noqa: E402

CSS = "04-extensions/src/entrypoints/options/options.css"


class UiRules(unittest.TestCase):
    def test_only_a_screen_change_gets_the_phone_gate(self):
        self.assertEqual(U.gates(["quality.yml"], {"files": [CSS]}), ["quality.yml", "ui-155.yml"])
        self.assertEqual(U.gates(["quality.yml", "ui-155.yml"], {"files": [CSS]}), ["quality.yml", "ui-155.yml"])
        for files in ([], None, ["01-botbhai/botbhai/core/minor.js"], ["04-extensions/src/tests/test_x.css"], ["04-extensions/README.md"]):
            self.assertEqual(U.gates(["quality.yml"], {"files": files}), ["quality.yml"])
        self.assertEqual(U.gates(["quality.yml"], None), ["quality.yml"])

    def test_the_coder_and_the_reviewer_get_the_rule_text(self):
        t = U.text({"files": [CSS], "ui_rules": ["line-length"]})
        self.assertIn("line-length", {r["id"] for r in U._load("rules.json", U.ROOT)["rules"]})
        first = t.split("\n")[1]
        self.assertTrue(first.startswith(next(f"{r['n']}. " for r in U._load("rules.json", U.ROOT)["rules"] if r["id"] == "line-length")), first)
        self.assertIn("nothing he called good is removed", t)
        self.assertEqual(U.text({"files": ["01-botbhai/botbhai/core/minor.js"]}), "")
        item = {"title": "t", "why": "w", "change": "c", "files": [CSS], "new_files": [], "check": ["x"], "role": "design-ui"}
        ask = B.prompt(item, B.ROOT, 110000)[1]["content"]
        self.assertIn("UI RULES THIS CHANGE MUST MEET", ask)
        self.assertIn("YOUR JOB HERE: Product and UI", ask)

    def test_the_named_agent_and_rules_reach_the_queue(self):
        q = {"items": []}
        with open(os.path.join(HERE, "policy.json"), encoding="utf-8") as f:
            pol = json.load(f)
        B.add_specs(q, pol, "now", [{"id": "T-x", "title": "t", "files": [CSS], "role": "design-ui", "checker": "design-critic", "ui_rules": ["ux-18"]}])
        self.assertEqual([q["items"][0][k] for k in ("role", "checker", "ui_rules")], ["design-ui", "design-critic", ["ux-18"]])

    def test_every_core_rule_exists(self):
        self.assertFalse(set(U.CORE) - {r["id"] for r in U._load("rules.json", U.ROOT)["rules"]})


if __name__ == "__main__":
    unittest.main()
