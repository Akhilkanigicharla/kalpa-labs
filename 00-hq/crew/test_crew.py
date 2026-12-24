"""Tests for the crew claims and rules (A616). Uses a throwaway Git server in a temp folder; no network.
Run: python3 00-hq/crew/test_crew.py"""
import base64, contextlib, io, json, os, subprocess, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crew, crew_gate  # noqa: E402

LANE = crew.load("lanes.json")["builders"]["antigravity"]
NOTE = "## What changed\nx\n\n## Checks I ran\nx\n\n## Not done\nnothing\n\n## Time and quota\n5 min\n"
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
        self.assertEqual(crew.take(self.a, "J1", "antigravity", [VOICE], 24), [])
        self.assertIn("held by antigravity", crew.take(self.b, "J1", "claude", [VOICE], 24)[0])
        self.assertIn("held by antigravity for J1", crew.take(self.b, "J2", "claude", ["01-botbhai/botbhai/voice/"], 24)[0])
        self.assertTrue(crew.release(self.a, "J1", crew.claims(self.a)["J1"]["sha"]))
        self.assertEqual(crew.take(self.b, "J2", "claude", [VOICE], 24), [])

    def test_the_server_refuses_the_second_push_of_one_job(self):
        c = {"who": "claude", "files": [VOICE], "until": "2099-01-01T00:00:00+00:00"}
        self.assertTrue(crew.push_claim(self.a, "J1", c))
        self.assertFalse(crew.push_claim(self.b, "J1", {**c, "who": "antigravity"}))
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
            self.assertIn("given back", crew.take(self.a, "J1", "antigravity", [VOICE], 24)[0])
        self.assertEqual(list(crew.claims(self.a)), ["J2"])

    def test_a_claim_that_ran_out_can_be_taken_over(self):
        self.assertEqual(crew.take(self.a, "J1", "antigravity", [VOICE], -1), [])
        self.assertEqual(crew.take(self.b, "J1", "claude", [VOICE], 24), [])
        self.assertEqual(crew.claims(self.a)["J1"]["who"], "claude")

    def test_an_unreadable_claim_is_not_taken_over(self):
        sha = sh(self.a, "rev-parse", "HEAD").strip()
        sh(self.a, "push", "-q", "origin", f"{sha}:refs/heads/claim/J1")
        self.assertIn("held by unknown", crew.take(self.b, "J1", "claude", [VOICE], 24)[0])

    def test_antigravity_one_job_at_a_time_and_only_its_folders(self):
        self.assertIn("not Google Antigravity's", crew.take(self.a, "J1", "antigravity", ["00-hq/site/index.html"], 24)[0])
        self.assertEqual(crew.take(self.a, "J1", "antigravity", [VOICE], 24), [])
        self.assertIn("one job at a time", crew.take(self.a, "J2", "antigravity", ["03-kits/x.py"], 24)[0])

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

    def test_whole_job_from_claim_to_check_and_main_is_refused(self):
        code, out = self.run_cli(self.a, "claim", "J1", "--files", VOICE)
        self.assertEqual((code, "agy/J1" in out), (0, True))
        sh(self.a, "checkout", "-qb", "agy/J1")
        with open(os.path.join(self.a, VOICE), "w", encoding="utf-8") as f:
            f.write("x==2\n")
        code, out = self.run_cli(self.a, "check", "J1")
        self.assertEqual((code, "no hand-over" in out), (1, True))
        os.makedirs(os.path.join(self.a, "00-hq/crew/handover"))
        with open(os.path.join(self.a, "00-hq/crew/handover/J1.md"), "w", encoding="utf-8") as f:
            f.write(NOTE)
        self.assertEqual(self.run_cli(self.a, "check", "J1")[0], 0)
        sh(self.a, "add", ".")
        sh(self.a, "commit", "-qm", "job")
        self.assertEqual(self.run_cli(self.a, "check", "J1")[0], 0)
        sh(self.a, "push", "-q", "origin", "agy/J1")
        refused = subprocess.run(["git", "push", "origin", "HEAD:main"], cwd=self.a, capture_output=True, text=True)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("never main", refused.stderr)

    def test_next_skips_a_job_somebody_else_holds(self):
        jobs = {"tasks": [{"id": i, "who": "antigravity", "files": [VOICE]} for i in ("J1", "J2")]}
        real = crew.load
        with mock.patch.object(crew, "load", lambda n: jobs if n == "queue.json" else real(n)):
            self.assertEqual(crew.next_task(self.a, "antigravity")["id"], "J1")
            crew.take(self.b, "J1", "claude", [VOICE], 24)
            self.assertEqual(crew.next_task(self.a, "antigravity")["id"], "J2")


class Rules(unittest.TestCase):
    def test_overlap(self):
        for a, b, want in (("a/b.py", "a/b.py", True), ("a/", "a/b.py", True), ("a/*", "a/b/c", True), ("a/b", "a/bc", False), ("a/b.py", "a/c.py", False)):
            self.assertEqual(crew.overlap(a, b), want, (a, b))

    def test_lane(self):
        for path in (VOICE, "05-deals/site/src/lib/calcs.ts"):
            self.assertTrue(crew.allowed(path, LANE), path)
        for path in ("07-trading/x.py", ".github/workflows/quality.yml", "03-kits/shop/pay/x.js", "03-kits/Razorpay.js", "00-hq/crew/lanes.json",
                     "01-botbhai/CLAUDE.md", "05-deals/../07-trading/x.py", "/etc/passwd", "03-kits/shop/PRICES.json", "04-extensions/privacy.html"):
            self.assertFalse(crew.allowed(path, LANE), path)

    def test_every_queued_job_is_complete_and_in_its_lane(self):
        tasks = crew.load("queue.json")["tasks"]
        self.assertEqual(len({t["id"] for t in tasks}), len(tasks))
        for t in tasks:
            self.assertTrue(crew.ID_RX.match(t["id"]))
            self.assertTrue(all(t.get(k) for k in ("title", "why", "do", "files", "check", "who")), t["id"])
            self.assertEqual([f for f in t["files"] if not crew.allowed(f, LANE)], [])

    def test_note_needs_all_four_parts(self):
        self.assertEqual(crew.note_problems(NOTE), [])
        self.assertEqual(len(crew.note_problems("")), 4)
        self.assertEqual(crew.note_problems(NOTE.replace("nothing", "")), ["hand-over: 'Not done' is missing or empty"])


class Gate(unittest.TestCase):
    """The GitHub side, with a fake API."""
    def answer(self, files, claim, note=NOTE, head="agy/J1"):
        def get(path):
            if "/files?" in path:
                return files
            if path.startswith("/pulls/"):
                return {"head": {"ref": head, "sha": "abc"}}
            if path.startswith("/git/ref/"):
                return {"object": {"sha": "c1"}} if claim else None
            if path.startswith("/git/commits/"):
                return {"message": claim}
            return {"content": base64.b64encode(note.encode()).decode()}
        return crew_gate.problems(7, get)

    def test_good_and_bad_pull_requests(self):
        ok = [{"filename": VOICE, "changes": 2}, {"filename": "00-hq/crew/handover/J1.md", "changes": 9}]
        claim = json.dumps({"who": "antigravity", "files": [VOICE]})
        self.assertEqual(self.answer(ok, claim), [])
        self.assertIn("not claimed", self.answer(ok, None)[0])
        self.assertIn("not claimed", self.answer(ok, json.dumps({"who": "claude", "files": [VOICE]}))[0])
        self.assertIn("not claimed", self.answer(ok, "not json")[0])
        self.assertIn("no hand-over", self.answer(ok[:1], claim)[0])
        self.assertTrue(self.answer(ok, claim, note="## What changed\nx"))
        self.assertIn("outside this job", self.answer(ok + [{"filename": "03-kits/x.py", "changes": 1}], claim)[0])
        self.assertIn("lines changed", self.answer([{**ok[0], "changes": 5000}, ok[1]], claim)[0])
        self.assertTrue(self.answer(ok, claim, head="agy/"))

    def test_a_claim_cannot_widen_the_lane_and_a_rename_counts_twice(self):
        wide = json.dumps({"who": "antigravity", "files": ["07-trading/", VOICE]})
        note = {"filename": "00-hq/crew/handover/J1.md", "changes": 9}
        self.assertIn("not Antigravity's", self.answer([{"filename": "07-trading/x.py", "changes": 1}, note], wide)[0])
        moved = {"filename": VOICE, "previous_filename": "07-trading/x.py", "changes": 0}
        self.assertTrue(self.answer([moved, note], wide))


if __name__ == "__main__":
    unittest.main()
