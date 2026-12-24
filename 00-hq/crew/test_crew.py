"""Tests for the crew claims (A620). Uses a throwaway Git server in a temp folder; no network.
Run: python3 00-hq/crew/test_crew.py"""
import contextlib, io, json, os, subprocess, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crew  # noqa: E402

VOICE = "01-botbhai/botbhai/voice/requirements.txt"


def sh(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout


class Server(unittest.TestCase):
    """One bare 'GitHub' and two clones, a and b, as two builders."""
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        hub, seed = os.path.join(self.t.name, "hub.git"), os.path.join(self.t.name, "seed")
        sh(self.t.name, "init", "-q", "--bare", "-b", "main", hub)
        sh(self.t.name, "init", "-q", "-b", "main", seed)
        for path, text in ((VOICE, "x==1\n"), ("00-hq/autoship/queue.json", json.dumps({"items": [
                {"id": "T-1", "status": "ready", "files": ["06-finops/a.py"]}, {"id": "T-2", "status": "merged", "files": ["06-finops/b.py"]}]}))):
            os.makedirs(os.path.dirname(os.path.join(seed, path)), exist_ok=True)
            with open(os.path.join(seed, path), "w", encoding="utf-8") as f:
                f.write(text)
        sh(seed, "add", ".")
        sh(seed, "-c", "user.name=t", "-c", "user.email=t@localhost", "commit", "-qm", "start")
        sh(seed, "push", "-q", hub, "main")
        self.a, self.b = (os.path.join(self.t.name, n) for n in "ab")
        for c in (self.a, self.b):
            sh(self.t.name, "clone", "-q", hub, c)
            sh(c, "config", "user.name", "t")
            sh(c, "config", "user.email", "t@localhost")

    def test_second_builder_is_refused_and_a_release_frees_it(self):
        self.assertEqual(crew.take(self.a, "J1", "free-builder", [VOICE], 24), [])
        self.assertIn("held by free-builder", crew.take(self.b, "J1", "claude", [VOICE], 24)[0])
        self.assertIn("held by free-builder for J1", crew.take(self.b, "J2", "claude", ["01-botbhai/botbhai/voice/"], 24)[0])
        self.assertTrue(crew.release(self.a, "J1", crew.claims(self.a)["J1"]))
        self.assertEqual(crew.take(self.b, "J2", "claude", [VOICE], 24), [])

    def test_the_server_refuses_the_second_push_of_one_job(self):
        c = {"who": "claude", "files": [VOICE], "until": "2099-01-01T00:00:00+00:00"}
        self.assertTrue(crew.push_claim(self.a, "J1", c))
        self.assertFalse(crew.push_claim(self.b, "J1", {**c, "who": "free-builder"}))
        self.assertEqual(crew.claims(self.b)["J1"]["who"], "claude")

    def test_same_file_same_second_gives_the_claim_back(self):
        """b takes another job on the same file after a's first look and before a's push."""
        real, seen = crew.push_claim, []

        def race(root, task_id, claim, old_sha=""):
            if not seen:
                seen.append(1)
                real(self.b, "J2", {"who": "claude", "files": [VOICE], "until": "2099-01-01T00:00:00+00:00"})
            return real(root, task_id, claim, old_sha)
        with mock.patch.object(crew, "push_claim", race):
            self.assertIn("given back", crew.take(self.a, "J1", "free-builder", [VOICE], 24)[0])
        self.assertEqual([i for i, c in crew.claims(self.a).items() if c["live"]], ["J2"])

    def test_a_claim_that_ran_out_can_be_taken_over(self):
        self.assertEqual(crew.take(self.a, "J1", "free-builder", [VOICE], -1), [])
        self.assertEqual(crew.take(self.b, "J1", "claude", [VOICE], 24), [])
        self.assertEqual(crew.claims(self.a)["J1"]["who"], "claude")

    def test_an_unreadable_claim_is_not_taken_over(self):
        sha = sh(self.a, "rev-parse", "HEAD").strip()
        sh(self.a, "push", "-q", "origin", f"{sha}:refs/heads/claim/J1")
        self.assertIn("held by unknown", crew.take(self.b, "J1", "claude", [VOICE], 24)[0])

    def test_free_builder_queue_counts_as_busy(self):
        self.assertIn("free builder", crew.take(self.a, "J1", "claude", ["06-finops/a.py"], 24)[0])
        self.assertEqual(crew.take(self.a, "J1", "claude", ["06-finops/b.py"], 24), [])

    def run_cli(self, root, *args):
        out, here = io.StringIO(), os.getcwd()
        os.chdir(root)
        try:
            with contextlib.redirect_stdout(out):
                code = crew.main(list(args))
        finally:
            os.chdir(here)
        return code, out.getvalue()

    def test_the_command_line(self):
        self.assertEqual(self.run_cli(self.a, "claim", "J1", "--files", VOICE)[0], 0)
        self.assertEqual(self.run_cli(self.b, "busy", VOICE)[0], 1)
        self.assertEqual(self.run_cli(self.b, "release", "J1", "--who", "free-builder")[0], 1)
        self.assertIn("J1: claude, until", self.run_cli(self.b, "list")[1])
        self.assertEqual(self.run_cli(self.a, "release", "J1")[0], 0)
        self.assertEqual(self.run_cli(self.b, "busy", VOICE)[0], 0)
        for args in (("claim", "J/1", "--files", VOICE), ("claim", "J1"), ("claim", "J1", "--files", "../x"), ("claim", "J1", "--files", "/etc/x")):
            self.assertEqual(self.run_cli(self.a, *args)[0], 1, args)


class Rules(unittest.TestCase):
    def test_overlap(self):
        for a, b, want in (("a/b.py", "a/b.py", True), ("a/", "a/b.py", True), ("a/*", "a/b/c", True), ("a/b", "a/bc", False), ("a/b.py", "a/c.py", False)):
            self.assertEqual(crew.overlap(a, b), want, (a, b))


if __name__ == "__main__":
    unittest.main()
