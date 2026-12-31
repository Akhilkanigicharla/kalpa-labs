#!/usr/bin/env python3
"""Tests for agy_worker.py with a pretend `agy` and a pretend GitHub: real git, real rules, real job tests, no network, no sign-in.
Run: python3 00-hq/antigravity/test_agy_worker.py"""
import base64, contextlib, io, json, os, shutil, stat, subprocess, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import agy_worker as W  # noqa: E402

GOOD = "import unittest, sys, os\nsys.path.insert(0, os.path.dirname(__file__))\nfrom words import say\nclass T(unittest.TestCase):\n    def test_it(self): self.assertEqual(say(3), 'three')\nunittest.main()\n"
FAKE = r'''#!/usr/bin/env python3
import json, os, sys
a, plan = sys.argv[1:], json.load(open(os.environ["HOME"] + "/plan.json"))
open(os.environ["HOME"] + "/calls.jsonl", "a").write(json.dumps({"a": a, "env": dict(os.environ), "cwd": os.getcwd(), "in": os.listdir(".")}) + "\n")
if a[0] == "--version": print(plan.get("version", "agy 1.5.30"))
elif a[:2] == ["login", "--no-browser"]: print("Open https://accounts.google.com/o/oauth2?state=SECRETSTATE\nEnter the code:", flush=True); sys.stdin.read()
elif a[0] == "login": sys.exit(0 if plan.get("signed_in", True) else 1)
elif a[0] == "usage": print(json.dumps({"command": {"data": {"groups": [{"name": "Gemini Models", "buckets": [
    {"window": "weekly", "remaining_fraction": plan.get("weekly", 0.9), "reset_time": "2027-01-04T07:00:00Z"}]}]}}}))
elif a[0] == "-p":
    for f, text in plan.get("write", {}).items():
        os.makedirs(os.path.dirname(f) or ".", exist_ok=True); open(f, "w").write(text)
    if plan.get("leaves"):
        import subprocess; subprocess.Popen(["sleep", "20"], start_new_session=True)
    if plan.get("link"): os.symlink(*plan["link"])
    if plan.get("error"): print(json.dumps({"status": "ERROR", "error": plan["error"]})); sys.exit(1)
    print(json.dumps({"status": "SUCCESS", "response": plan.get("says", "Changed words.py. Ran the test.")}))
'''
SPEC = {"title": "Numbers in words", "why": "Bare numbers read badly", "change": "Add say(n) for 1 to 3 with a test", "world": "b4", "files": [],
        "new_files": ["04-extensions/zz/words.py", "04-extensions/zz/test_words.py"], "read": [], "check": ["python3 04-extensions/zz/test_words.py"]}
CODE = {"04-extensions/zz/words.py": "def say(n):\n    return {1: 'one', 2: 'two', 3: 'three'}[n]\n", "04-extensions/zz/test_words.py": GOOD}
NEEDED = ("00-hq/crew", "00-hq/autoship", "00-hq/brain", "00-hq/agents", "00-hq/design/ui155", "00-hq/tools", "AGENTS.md")


class Hub:
    """GitHub as the worker sees it: the open-work branch and pull requests."""
    def __init__(self):
        self.files, self.prs, self.busy = {}, [], 0

    def __call__(self, token, method, path, body=None):
        assert token == "tok"
        if "/pulls" in path:
            if method == "POST":
                self.prs.append(body)
                return 201, {"number": 500 + len(self.prs)}
            return 200, []
        name = path.split("/contents")[1].split("?")[0].strip("/")
        if method == "PUT":
            if self.busy:
                self.busy -= 1
                return 409, {}
            assert body["branch"] == "open-work" and body.get("sha") == (str(hash(self.files[name])) if name in self.files else None)
            self.files[name] = base64.b64decode(body["content"]).decode()
            return 200, {}
        if not name:
            return 200, [{"name": n} for n in self.files]
        if name not in self.files:
            return 404, {}
        return 200, {"sha": str(hash(self.files[name])), "content": base64.b64encode(self.files[name].encode()).decode()}

    def job(self, i="J1"):
        return json.loads(self.files[i + ".json"])

    def door(self):
        return json.loads(self.files["door-antigravity.json"])


class Worker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.mkdtemp()
        src = f"{cls.t}/src"
        for p in NEEDED:
            full = os.path.join(ROOT, p)
            if os.path.isdir(full):
                shutil.copytree(full, f"{src}/{p}", ignore=shutil.ignore_patterns("__pycache__"))
            elif os.path.exists(full):
                shutil.copy(full, f"{src}/{p}")
        g = lambda *a: subprocess.run(["git", "-C", src, "-c", "user.name=t", "-c", "user.email=t@localhost", *a], check=True, capture_output=True)
        g("init", "-q", "-b", "main"), g("add", "-A"), g("commit", "-qm", "x")
        subprocess.run(["git", "clone", "-q", "--bare", src, f"{cls.t}/hub.git"], check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.t)

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)
        home = f"{self.d}/home"
        os.makedirs(f"{home}/.local/bin")
        with open(f"{home}/.local/bin/agy", "w") as f:
            f.write(FAKE)
        os.chmod(f.name, os.stat(f.name).st_mode | stat.S_IXUSR)
        self.home, self.hub, self.told = home, Hub(), []
        for name, v in {"STATE_DIR": f"{self.d}/s", "HOME": home, "AGY": f.name, "WORK": f"{self.d}/s/work", "REPO": f"{self.d}/s/repo", "AS": [],
                        "URL": f"file://{self.t}/hub.git"}.items():
            p = mock.patch.object(W, name, v); p.start(); self.addCleanup(p.stop)
        for name, v in {"github": self.hub, "read_token": lambda: "tok", "read_env": lambda: {}, "telegram": lambda e, t: self.told.append(t)}.items():
            p = mock.patch.object(W.K, name, v); p.start(); self.addCleanup(p.stop)
        kept = {m: sys.modules.pop(m, None) for m in ("agy_jobs", "autoship", "build_tasks", "private", "waiting")}
        path = list(sys.path)
        self.addCleanup(lambda: (sys.modules.update({k: v for k, v in kept.items() if v}), sys.path.__setitem__(slice(None), path)))
        self.put()

    def put(self, **kw):
        self.hub.files["J1.json"] = json.dumps({"id": "J1", "title": "t", "next": ["x"], "waits": "antigravity", "status": "open", "spec": SPEC, "at": "1", **kw})

    def run_it(self, mode="run", **plan):
        with open(f"{self.home}/plan.json", "w") as f:
            json.dump(plan, f)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = W.main(mode)
        self.out = out.getvalue()
        return code

    def calls(self, first="-p"):
        with open(f"{self.home}/calls.jsonl") as f:
            return [c for c in map(json.loads, f) if c["a"][0] == first]

    def test_a_good_job_comes_back_as_a_draft_and_only_its_own_files(self):
        self.hub.busy = 2
        self.assertEqual(self.run_it(write={**CODE, "00-hq/autoship/policy.json": "{}", "README.md": "mine now"}), 0)
        job, pr = self.hub.job(), self.hub.prs[0]
        self.assertEqual((job["pr"], pr["draft"], pr["base"], pr["head"]), (501, True, "main", "agy/j1"), self.out)
        got = subprocess.run(["git", "-C", f"{self.t}/hub.git", "diff", "--name-only", "main", "agy/j1"], capture_output=True, text=True).stdout.split()
        entry = [f for f in got if f.startswith("00-hq/record/entries/")]
        self.assertEqual(sorted(set(got) - set(entry)), sorted(SPEC["new_files"]))
        show = lambda *a: subprocess.run(["git", "-C", f"{self.t}/hub.git", *a], capture_output=True, text=True).stdout
        e = json.loads(show("show", f"agy/j1:{entry[0]}"))
        self.assertEqual(list(e), ["id", "at", "who", "asked", "changed", "where", "cause", "proof", "checked_by", "result", "replaces", "next", "known"])
        self.assertEqual((e["who"]["kind"], e["checked_by"], entry[0]), ("antigravity", "", f"00-hq/record/entries/{e['at'][:10]}/{e['id']}.json"))
        self.assertTrue(e["who"]["known_by"] and isinstance(e["proof"], list))
        self.assertTrue(show("log", "-1", "--format=%B", "agy/j1").strip().endswith("Worked-by: antigravity"))
        self.assertEqual(self.hub.door()["state"], "open")
        self.run_it(write=CODE)
        self.assertEqual(len(self.calls()), 1)      # answered: not taken twice

    def test_what_agy_gets(self):
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "secret", "OPENROUTER_API_KEY": "secret"}):
            self.run_it(write=CODE)
        c = self.calls()[0]
        self.assertNotIn("secret", json.dumps(c["env"]))
        self.assertNotIn("tok", c["env"].values())
        self.assertIn("AGENTS.md", c["in"])
        saved = json.loads(c["a"][c["a"].index("--settings") + 1])
        self.assertIs(saved["useG1Credits"], False)
        self.assertNotIn("allow", saved["permissions"])
        self.assertNotIn("--dangerously-skip-permissions", c["a"])
        self.assertEqual(c["a"][c["a"].index("--print-timeout") + 1], "30m")
        self.assertIn("--sandbox", c["a"])

    def test_no_room_signed_out_old_or_missing_nothing_is_asked_of_a_model(self):
        for plan, state in (({"weekly": 0.2}, "no_room"), ({"signed_in": False}, "signed_out"), ({"version": "agy 1.5.3"}, "old_version")):
            self.assertEqual(self.run_it(**plan), 0)
            self.assertEqual(self.hub.door()["state"], state, self.out)
        self.assertEqual(self.calls(), [])
        self.assertEqual(self.hub.job()["waits"], "antigravity")
        with mock.patch.object(W, "AGY", "/no/such/agy"):
            self.assertEqual(self.run_it(), 0)
            self.assertEqual(self.hub.door()["state"], "off")

    def test_the_limit_hits_during_a_job(self):
        self.run_it(error="Quota exhausted for this week")
        self.assertEqual(self.hub.door()["state"], "no_room")
        self.assertTrue(self.hub.door()["until"])
        self.assertNotIn("tries", self.hub.job())   # not the job's fault
        self.assertEqual(self.hub.prs, [])

    def test_failing_tests_nothing_done_and_a_link_to_a_secret_are_no_result(self):
        bad = {**CODE, "04-extensions/zz/words.py": "def say(n):\n    return 'four'\n"}
        for plan, why in (({"write": bad}, "tests failed"), ({"says": "All done!"}, "no change")):
            self.put()
            self.run_it(**plan)
            self.assertEqual(self.hub.job()["tries"], 1)
            self.assertIn(why, self.hub.job()["last"])
        with open(f"{self.d}/token", "w") as f:
            f.write("ghp_x")
        self.put()
        self.run_it(write={SPEC["new_files"][1]: GOOD}, link=[f"{self.d}/token", SPEC["new_files"][0]])
        self.assertNotIn("ghp_x", json.dumps(self.hub.files))
        self.assertIn("tests failed", self.hub.job()["last"])
        self.assertEqual(self.hub.prs, [])

    def test_a_protected_line_never_comes_back(self):
        self.run_it(write={**CODE, "04-extensions/zz/words.py": CODE["04-extensions/zz/words.py"] + "PRICE = '\u20b9499'\n"})
        self.assertIn("protected line", self.hub.job()["last"])
        self.assertEqual(self.hub.prs, [])

    def test_a_key_or_an_address_in_the_new_code_never_reaches_the_public_repo(self):
        for text in ("1//0" + "gAbCdEfGhIjKlMnOpQrStUv", "ya29." + "a0AbCdEfGhIjKl", "ravi" + "@" + "shop.in"):
            self.put()
            self.run_it(write={**CODE, "04-extensions/zz/words.py": CODE["04-extensions/zz/words.py"] + f"NOTE = '{text}'\n"})
            self.assertIn("is in the new code", self.hub.job()["last"], text)
            self.assertNotIn(text, json.dumps(self.hub.files) + self.out)
        self.assertEqual(self.hub.prs, [])

    def test_errors_are_masked_before_they_go_on_the_public_list(self):
        self.run_it(error="mail ravi" + "@" + "shop.in about ya29." + "a0AbCdEfGhIjKl")
        self.assertNotIn("shop.in", json.dumps(self.hub.files) + self.out)
        self.assertNotIn("ya29.a", json.dumps(self.hub.files) + self.out)
        self.assertEqual(self.run_it("smoke", error="mail ravi" + "@" + "shop.in"), 1)
        self.assertNotIn("shop.in", self.out)

    def test_a_push_that_breaks_and_a_run_that_is_cut_off_each_cost_one_try(self):
        with mock.patch.object(W, "deliver", side_effect=RuntimeError("push refused")):
            self.run_it(write=CODE), self.run_it(write=CODE)
        self.assertEqual((self.hub.job()["tries"], "running" in self.hub.job()), (2, False))
        self.put()
        with mock.patch.object(W, "work", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            self.run_it()
        self.assertIn("running", self.hub.job())
        open(f"{self.d}/s/repo/.git/index.lock", "w").close()     # what a killed git leaves behind
        before = len(self.calls())
        self.run_it(write=CODE)
        self.assertEqual((self.hub.job()["tries"], self.hub.job()["last"], len(self.calls())), (1, "failed: cut off in the middle", before))
        with open(f"{self.d}/s/state.json") as f:
            self.assertEqual(json.load(f)["runs"], 3)

    def test_something_left_running_does_not_hold_the_worker(self):
        start = W.now()
        self.run_it(write=CODE, leaves=True)
        self.assertLess((W.now() - start).total_seconds(), 15)
        self.assertEqual(len(self.hub.prs), 1)

    def test_paused_or_a_name_that_does_not_fit_takes_nothing(self):
        self.hub.files["other.json"] = self.hub.files.pop("J1.json")
        self.run_it(write=CODE)
        self.put(), self.hub.files.pop("other.json")
        real = W.modules
        def paused():
            J, A, B = real()
            A.control = lambda env=None: {"paused": True}
            return J, A, B
        with mock.patch.object(W, "modules", paused):
            self.run_it(write=CODE)
        self.assertEqual(self.calls() if os.path.exists(f"{self.home}/calls.jsonl") else [], [])

    def test_a_private_job_is_refused_before_agy_sees_it(self):
        self.put(spec={**SPEC, "why": "call +91 98765 43210"})
        self.run_it(write=CODE)
        self.assertEqual(self.calls(), [])
        self.assertEqual(self.hub.job()["tries"], 2)

    def test_a_job_taken_back_meanwhile_is_left_alone(self):
        W.fresh()
        self.put(waits="builder")
        W.save_result("tok", {"id": "J1"}, "draft 9")
        self.assertNotIn("pr", self.hub.job())

    def test_eight_a_day(self):
        self.run_it(write=CODE)
        with open(f"{self.d}/s/state.json") as f:
            st = json.load(f)
        with open(f"{self.d}/s/state.json", "w") as f:
            json.dump({**st, "runs": 8}, f)
        self.put()
        self.run_it(write=CODE)
        self.assertEqual(len(self.calls()), 1)
        self.assertEqual((self.hub.door()["state"], self.hub.door()["until"][11:]), ("no_room", "00:00:00+00:00"))

    def test_signed_out_is_told_once_a_day_and_status_changes_nothing(self):
        noon = W.dt.datetime(2027, 1, 2, 6, tzinfo=W.dt.timezone.utc)
        with mock.patch.object(W, "now", lambda: noon):
            self.run_it(signed_in=False), self.run_it(signed_in=False)
        self.assertEqual(len(self.told), 1)
        before = dict(self.hub.files)
        self.run_it("status")
        self.assertEqual(before, self.hub.files)

    def test_link_shows_the_host_and_never_the_link(self):
        import agy_hand
        with open(f"{self.home}/plan.json", "w") as f:
            f.write("{}")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(agy_hand.link(W.agy_env(), W.AGY, lambda: None, wait=2), 0)
        self.assertIn("version: agy 1.5.30 | link: accounts.google.com | asks for a code: yes", out.getvalue())
        self.assertNotIn("SECRETSTATE", out.getvalue())

    def test_smoke(self):
        self.assertEqual(self.run_it("smoke", says="SMOKE OK"), 0)
        self.assertEqual(self.run_it("smoke", says="no"), 1)
        with open(f"{self.d}/s/lock", "w") as held:
            W.fcntl.flock(held, W.fcntl.LOCK_EX)
            self.assertEqual(self.run_it("smoke", says="SMOKE OK"), 1)
            self.assertEqual(self.run_it("status"), 0)
        self.assertIn('"open"', self.out)


if __name__ == "__main__":
    unittest.main()
