#!/usr/bin/env python3
"""Tests for the free builder (build_tasks.py, plan_tasks.py): a fake model, a real git repo, real test runs, no network."""
import json, os, subprocess, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autoship as A  # noqa: E402
import build_tasks as B  # noqa: E402
import plan_tasks as P  # noqa: E402

POL = A.load(A.POLICY)
CODE = "01-botbhai/botbhai/leadfinder/adder.py"
TEST = "01-botbhai/botbhai/leadfinder/test_adder.py"
OLD = "01-botbhai/botbhai/leadfinder/old.py"
GOOD = f"""=== NEW {CODE}
def add(a, b):
    return a + b
=== NEW {TEST}
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from adder import add
class T(unittest.TestCase):
    def test_add(self):
        self.assertEqual(add(2, 3), 5)
        self.assertNotIn("SECRET_KEY", os.environ)
        self.assertFalse(os.path.exists(".git"))
unittest.main()
=== EDIT {OLD}
<<<<<<< SEARCH
X = 1
=======
X = 2
>>>>>>> REPLACE
=== END"""


def spec(**kw):
    return {"id": "T-1", "world": "b1", "title": "Adder", "why": "w", "change": "c", "source": "s", "files": [OLD],
            "new_files": [CODE, TEST], "check": [f"python3 {TEST}"], **kw}


class Builder(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.root, os.path.dirname(OLD)))
        with open(os.path.join(self.root, OLD), "w") as f:
            f.write("X = 1\nY = 1\n")
        for c in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"]):
            subprocess.run(["git", *c], cwd=self.root, check=True)
        self.q = {"items": []}
        B.add_specs(self.q, POL, "2026-12-24T00:00:00Z", [spec()], self.root)
        self.item = self.q["items"][0]

    def build(self, *answers):
        left = list(answers)
        self.asked = []
        def call(entry, msg):
            self.asked.append(msg)
            return (left.pop(0), entry[2]) if left else (None, None)
        return B.code(self.item, B.profile(POL, self.item), {"SECRET_KEY": "x", "PATH": os.environ["PATH"]},
                      root=self.root, call=call, route=[("K", "u", "m1"), ("K", "u", "m2")])

    def clean(self):
        return subprocess.run(["git", "status", "--porcelain"], cwd=self.root, capture_output=True, text=True).stdout == ""

    def test_library_docs_reach_the_draft_and_the_repair_and_never_push_the_task_out(self):
        class Docs:  # stands in for 00-hq/libdocs/lib_docs.py: no network here
            asked = []
            @classmethod
            def for_files(cls, texts, question, chars):
                cls.asked.append((texts, question, chars))
                return "REFERENCE: use ffill()"
        sys.modules["lib_docs"] = Docs
        try:
            self.build(GOOD.replace("a + b", "a - b"), GOOD)
        finally:
            del sys.modules["lib_docs"]
        self.assertTrue(self.asked[0][1]["content"].endswith("LIBRARY DOCS\nREFERENCE: use ffill()"))
        self.assertIn("TASK: Adder", self.asked[0][1]["content"])
        self.assertIn("REFERENCE: use ffill()", self.asked[1][-1]["content"])
        self.assertIn("a - b", Docs.asked[-1][0][-1])  # and sees the code that failed, to name its old calls
        self.assertIn("AssertionError", Docs.asked[-1][1])  # the repair asks the docs about the error itself
        self.assertLessEqual(len(B.prompt(self.item, self.root, 900)[1]["content"]), 900)

    def test_good_answer_is_written_tested_without_keys_and_kept(self):
        self.assertEqual(self.build(GOOD), (True, [], "m1"))
        self.assertIn("X = 2", open(os.path.join(self.root, OLD)).read())

    def test_a_failing_test_goes_back_to_the_model_and_the_repair_counts(self):
        ok, problems, model = self.build(GOOD.replace("a + b", "a - b"), GOOD)
        self.assertTrue(ok, problems)
        self.assertIn("AssertionError", self.asked[1][-1]["content"])

    def test_the_next_model_repairs_the_last_draft_and_running_out_costs_no_try(self):
        bad = GOOD.replace("a + b", "a - b")
        ok, _, model = self.build(bad)  # one answer, then every model is used up
        self.assertEqual((ok, model), (False, None))
        self.assertIn("a - b", self.asked[2][2]["content"])  # m2 saw m1's draft
        self.assertIn("AssertionError", self.asked[2][-1]["content"])

    def test_an_old_test_that_was_red_already_does_not_judge_the_new_code(self):
        red = "01-botbhai/botbhai/leadfinder/test_red.py"
        with open(os.path.join(self.root, red), "w") as f:
            f.write("raise SystemExit(1)\n")
        subprocess.run(["git", "add", red], cwd=self.root, check=True)
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "red"], cwd=self.root, check=True)
        self.item["check"].append(f"python3 {red}")
        self.assertTrue(self.build(GOOD)[0])
        self.assertEqual(len(self.item["check"]), 1)

    def test_never_green_leaves_the_tree_clean(self):
        ok, problems, _ = self.build(*[GOOD.replace("a + b", "a - b")] * 6)
        self.assertFalse(ok)
        self.assertIn("tests failed", problems[0])
        self.assertTrue(self.clean())
        self.assertEqual(len(self.asked), B.ROUNDS)

    def test_files_outside_the_task_and_protected_lines_are_refused(self):
        for bad in (GOOD.replace(CODE, "01-botbhai/botbhai/core/engine.js"), GOOD.replace("return a + b", "return a + b  # ₹99"),
                    GOOD.replace("return a + b", "import os; os.system('id'); return a + b")):
            self.assertFalse(self.build(bad)[0])
            self.assertTrue(self.clean())

    def test_search_must_match_once(self):
        self.assertIn("found 2 times", B.apply_answer(GOOD.replace("X = 1", " = 1"), self.item, self.root)[0])

    def test_spec_rules(self):
        self.assertEqual(B.spec_problems(spec(), POL, self.root), [])
        for bad in (dict(files=["07-trading/src/bot.py"]), dict(new_files=[".github/workflows/x.yml", TEST]), dict(new_files=["03-kits/pay/x.py", TEST]),
                    dict(new_files=["01-botbhai/../00-hq/autoship/policy.json", TEST]), dict(check=["bash x.sh"]), dict(check=[f"python3 {TEST}; id"]),
                    dict(check=[]), dict(title=""), dict(files=["01-botbhai/none.py"])):
            self.assertTrue(B.spec_problems(spec(**bad), POL, self.root), bad)

    def test_queue_once_by_priority_and_two_tries(self):
        B.add_specs(self.q, POL, "2026-12-24T01:00:00Z", [spec(), spec(id="T-2", priority="P0")], self.root)
        self.assertEqual([i["id"] for i in self.q["items"]], ["T-1", "T-2"])
        self.assertEqual(A.pick_next(self.q, "2026-12-24", POL)["id"], "T-2")
        self.q["items"][1]["tries"] = 2
        self.assertEqual(A.pick_next(self.q, "2026-12-24", POL)["id"], "T-1")
        cap = POL["build"]["limits"]["merges_per_day"]
        self.q["items"] += [{"id": str(n), "kind": "task", "status": "merged", "merged_at": "2026-12-24 10:00 IST"} for n in range(cap)]
        self.assertIsNone(A.pick_next(self.q, "2026-12-24", POL))

    def test_site_work_waits_while_a_site_deploy_is_prepared(self):
        pol = {**POL, "site_hold_until": "2026-12-26"}
        B.add_specs(self.q, POL, "2026-12-24T01:00:00Z", [spec()], self.root)
        self.q["items"].insert(0, {"id": "S1", "status": "ready", "priority": "P0", "files": ["00-hq/site/index.html"]})
        self.assertEqual(A.pick_next(self.q, "2026-12-25", pol)["id"], "T-1")
        self.assertEqual(A.pick_next(self.q, "2026-12-26", pol)["id"], "S1")

    def test_a_busy_queue_does_not_use_up_a_try(self):
        B.add_specs(self.q, POL, "2026-12-24T01:00:00Z", [spec()], self.root)
        self.q["items"][0]["tries"] = 2
        old, A.QUEUE = A.QUEUE, os.path.join(self.root, "q.json")
        try:
            A.save(A.QUEUE, self.q)
            a = type("X", (), {"id": "T-1", "status": "rejected", "why": "gates: checks failure"})()
            A.note(a, "no free machine ran the checks in time", give_back=True)
            A.cmd_mark(a, {})
            it = A.load(A.QUEUE, {})["items"][0]
        finally:
            A.QUEUE = old
        self.assertEqual((it["status"], it["tries"]), ("ready", 1))
        self.assertTrue(it["why_status"].startswith("no free machine"))

    def test_site_rules_stay_as_they_were(self):
        self.assertIs(B.profile(POL, {"id": "S1"}), POL)
        self.assertFalse(A.path_ok(CODE, POL)[0])  # a site fix may not reach into BotBhai, and nothing here deploys by itself
        self.assertEqual(A.line_hits(["preload tokens.css"], POL), [])  # 24 Dec: this refused the only idea of the night
        self.assertTrue(A.line_hits(["API token"], POL))

    def test_every_seed_task_is_buildable(self):
        done = {i["id"] for i in A.load(A.QUEUE, {"items": []})["items"] if i.get("status") == "merged"}
        for s in json.load(open(B.SPECS, encoding="utf-8"))["tasks"]:
            if s["id"] not in done:
                self.assertEqual(B.spec_problems(s, POL), [], s["id"])

    def test_plan_reads_open_items_of_builder_worlds_only(self):
        text = "- [ ] **A1** b1 · x\n- [x] **A2** b1 · y\n- [ ] **A3** b7 · z\n- [~] **A4** b3 · w\n"
        self.assertEqual([a for a, _ in P.open_items(text, POL["build"]["worlds"])], ["A1"])


if __name__ == "__main__":
    unittest.main()
