#!/usr/bin/env python3
"""Tests for the free builder (build_tasks.py, plan_tasks.py): a fake model, a real git repo, real test runs, no network."""
import json, os, subprocess, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autoship as A  # noqa: E402
import build_tasks as B  # noqa: E402
import plan_tasks as P  # noqa: E402
import waiting  # noqa: E402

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

    def test_the_small_local_model_failing_costs_no_try_and_the_next_task_goes_first(self):
        B.add_specs(self.q, POL, "2026-12-24T01:00:00Z", [spec(), {**spec(), "id": "T-2"}], self.root)
        old, A.QUEUE = A.QUEUE, os.path.join(self.root, "q.json")
        try:
            for model, tries, nxt in (("local/gpt-oss-20b", 0, "T-2"), ("x/big:free", 1, "T-1")):
                q = json.loads(json.dumps(self.q))
                q["items"][0]["tries"] = 1   # B.code counts the try before it asks
                A.finish_code(None, {}, q, q["items"][0], False, ["tests failed"], model)
                self.assertEqual((q["items"][0]["tries"], A.pick_next(q, "2026-12-24", POL)["id"]), (tries, nxt), model)
        finally:
            A.QUEUE = old

    def test_a_job_that_is_with_antigravity_is_skipped_until_it_comes_back(self):
        B.add_specs(self.q, POL, "2026-12-24T01:00:00Z", [spec(), {**spec(), "id": "T-2"}], self.root)
        self.assertTrue(P.hold([{"id": "1", "waits": "antigravity"}, {"id": "2", "waits": "builder"}], self.q))
        self.assertEqual(A.pick_next(self.q, "2026-12-24", POL)["id"], "T-2")
        self.assertFalse(P.hold([{"id": "1", "waits": "antigravity"}], self.q))
        self.assertTrue(P.hold([{"id": "1", "waits": "builder"}], self.q))
        self.assertEqual(A.pick_next(self.q, "2026-12-24", POL)["id"], "T-1")

    def test_a_task_no_free_model_can_take_does_not_block_the_others(self):  # 27 to 31 Dec 2026: one did, for four days
        B.add_specs(self.q, POL, "2026-12-24T01:00:00Z", [spec(), {**spec(), "id": "T-2"}], self.root)
        old, A.QUEUE = A.QUEUE, os.path.join(self.root, "q.json")
        try:
            for env, nxt in (({}, "T-1"), ({"KL_LOCAL_URL": "http://127.0.0.1:8088"}, "T-2")):
                q = json.loads(json.dumps(self.q))
                q["items"][0]["tries"] = 1
                A.finish_code(None, env, q, q["items"][0], False, ["no model answered"], None)
                self.assertEqual((q["items"][0]["tries"], A.pick_next(q, "2026-12-24", POL)["id"]), (0, nxt), env)
        finally:
            A.QUEUE = old

    def test_company_tasks_never_expire_and_dropped_ones_come_back(self):
        B.add_specs(self.q, POL, "2026-12-24T01:00:00Z", [spec(), {**spec(), "id": "T-2"}], self.root)
        self.q["items"] += [{"id": f"S{n}", "status": "ready"} for n in range(4)]
        waiting.expire_ideas(self.q["items"], 3)
        self.assertEqual([i["id"] for i in self.q["items"] if i["status"] == "expired"], ["S0"])
        self.q["items"][0].update(status="expired", why_status="queue full")
        self.q["items"][1].update(status="rejected", why_status="gates")
        B.add_specs(self.q, POL, "2026-12-31T01:00:00Z", [], self.root)
        self.assertEqual([i["status"] for i in self.q["items"][:3]], ["ready", "rejected", "expired"])

    def test_checks_that_are_red_everywhere_are_not_the_tasks_fault(self):
        others = {"a": {"hygiene", "x"}, "b": {"hygiene"}}
        self.assertTrue(B.shared_failure(["hygiene"], others))
        self.assertFalse(B.shared_failure(["hygiene", "x"], others))
        self.assertFalse(B.shared_failure([], others))

    def test_an_extra_file_is_left_out_not_fatal(self):
        ok, problems, _ = self.build(GOOD + "\n=== NEW 01-botbhai/botbhai/__init__.py\nx = 1\n")
        self.assertTrue(ok, problems)
        self.assertFalse(os.path.exists(os.path.join(self.root, "01-botbhai/botbhai/__init__.py")))

    def test_site_rules_stay_as_they_were(self):
        self.assertIs(B.profile(POL, {"id": "S1"}), POL)
        self.assertFalse(A.path_ok(CODE, POL)[0])  # a site fix may not reach into BotBhai, and nothing here deploys by itself
        self.assertEqual(A.line_hits(["preload tokens.css"], POL), [])  # 24 Dec: this refused the only idea of the night
        self.assertTrue(A.line_hits(["API token"], POL))

    def test_every_seed_task_is_buildable(self):
        """"already exists" is fine: a task's own branch holds its new files before the queue says merged."""
        with open(B.SPECS, encoding="utf-8") as f:
            for s in json.load(f)["tasks"]:
                self.assertEqual([p for p in B.spec_problems(s, POL) if not p.endswith("already exists")], [], s["id"])

    def test_plan_reads_open_items_of_builder_worlds_only(self):
        text = "- [ ] **A1** b1 · x\n- [x] **A2** b1 · y\n- [ ] **A3** b7 · z\n- [~] **A4** b3 · w\n"
        self.assertEqual([a for a, _ in P.open_items(text, POL["build"]["worlds"])], ["A1"])

    def test_work_a_claude_session_left_is_taken_once_and_the_rest_stays(self):
        new = ["01-botbhai/botbhai/leadfinder/never_built.py", "01-botbhai/botbhai/leadfinder/test_never_built.py"]   # not a real task: a finished one is no longer buildable
        good = {"title": "t", "why": "w", "change": "c", "files": [], "new_files": new, "check": [f"python3 {new[1]}"]}
        jobs = [{"id": "J1", "title": "a", "next": ["b"], "waits": "builder", "world": "b1", "spec": good},
                {"id": "J2", "title": "a", "next": ["b"], "waits": "builder", "spec": {**good, "new_files": ["00-hq/brain/x.py"]}},
                {"id": "J3", "title": "Small thing", "next": ["do it"], "waits": "builder", "world": "b4"},
                {"id": "J4", "title": "Big thing", "next": ["design it"], "waits": "claude"}]
        data = {"tasks": []}
        took, ideas = P.from_open_work(jobs, data, POL)
        self.assertEqual((took, [t["id"] for t in data["tasks"]], [i for i, _ in ideas]), (1, ["T-J1"], ["J3"]))
        self.assertEqual(P.from_open_work(jobs, data, POL)[0], 0)
        gone = []
        P.close_finished(jobs, {"items": [{"id": "T-J1", "status": "merged"}, {"id": "T-J2", "status": "ready"}]}, lambda root, i: gone.append(i))
        self.assertEqual(gone, ["J1"])


if __name__ == "__main__":
    unittest.main()
