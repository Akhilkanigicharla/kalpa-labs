#!/usr/bin/env python3
"""second_try.py: the harness runs only after our builder failed, sees no key, and only the task's own files come back."""
import os, shutil, subprocess, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autoship as A, second_try as S  # noqa: E402
import build_tasks as B, runner  # noqa: E402
from test_build_tasks import CODE, OLD, POL, TEST, spec  # noqa: E402

FAILED = (False, ["tests failed: 1 != 2"], "m1")
GOOD = {CODE: "def add(a, b):\n    return a + b\n", OLD: "X = 2\n",
        TEST: "import os, sys, unittest\nsys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\nfrom adder import add\n"
              "class T(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\nunittest.main()\n"}
ENV = {"KL_BUILD_USER": "", "OPENROUTER_API_KEY": "sk-not-for-the-harness", "PATH": os.environ["PATH"]}


class Second(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        os.makedirs(os.path.join(self.root, os.path.dirname(OLD)))
        with open(os.path.join(self.root, OLD), "w") as f:
            f.write("X = 1\n")
        for c in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "a"]):
            subprocess.run(["git", *c], cwd=self.root, check=True)
        q = {"items": []}
        B.add_specs(q, POL, "2026-12-24T01:00:00Z", [spec()], self.root)
        self.item, self.seen = q["items"][0], []
        runner.USAGE.clear()
        runner.load_usage("autoship", tempfile.mkdtemp())
        self.pol = B.profile(POL, self.item)

    def go(self, files, answered=3, env=None, pol=None):
        def engine(model, text, repo, user, env_):
            self.seen.append((model, text, subprocess.run(["git", "remote"], cwd=repo, capture_output=True, text=True).stdout))
            for path, body in files.items():
                os.makedirs(os.path.dirname(os.path.join(repo, path)), exist_ok=True)
                if body.startswith("@"):
                    os.symlink(body[1:], os.path.join(repo, path))
                    continue
                with open(os.path.join(repo, path), "w", encoding="utf-8") as f:
                    f.write(body)
            return "done", answered, 3
        real, B.run_checks = B.run_checks, lambda item, root, e: self.checks(item, root, e)
        self.real = real
        try:
            return S.code(self.item, pol or self.pol, {**ENV, "KL_BUILD_USER": "nobody", **(env or {})}, FAILED, self.root, engine)
        finally:
            B.run_checks = real

    def checks(self, item, root, env):
        return self.real(item, root, {**env, "KL_BUILD_USER": ""})  # same tests, without needing sudo here

    def test_it_fixes_what_the_builder_could_not(self):
        self.assertEqual(self.go({**GOOD, "00-hq/site/evil.html": "x"}), (True, [], S.MODELS[0]))
        self.assertFalse(os.path.exists(os.path.join(self.root, "00-hq/site/evil.html")))  # only the task's files come back
        self.assertNotIn("sk-not", self.seen[0][1])
        self.assertIn("1 != 2", self.seen[0][1])  # it is told what failed
        self.assertEqual(self.seen[0][2], "")  # no git remote in its copy
        self.assertEqual(runner.used(runner.OR, S.MODELS[0])[0], 3)  # its calls count toward the day's 50

    def test_a_bad_answer_leaves_the_tree_clean(self):
        ok, problems, _ = self.go({**GOOD, CODE: "def add(a, b):\n    return 0\n"})
        self.assertFalse(ok)
        self.assertIn("second try", problems[0])
        self.assertEqual(subprocess.run(["git", "status", "--porcelain"], cwd=self.root, capture_output=True, text=True).stdout, "")

    def test_a_link_out_of_the_copy_is_not_followed(self):
        ok, _, _ = self.go({**GOOD, CODE: "@/etc/passwd"})
        self.assertFalse(ok)

    def test_busy_model_then_the_next_then_the_builders_own_result(self):
        self.assertEqual(self.go({}, answered=0), FAILED)
        self.assertEqual([m for m, *_ in self.seen], list(S.MODELS))

    def test_off_or_no_key_means_the_builders_result(self):
        self.assertEqual(self.go(GOOD, pol={**self.pol, "second_try": "off"}), FAILED)
        self.assertEqual(self.go(GOOD, env={"OPENROUTER_API_KEY": ""}), FAILED)
        self.assertEqual(self.seen, [])


if __name__ == "__main__":
    unittest.main()
