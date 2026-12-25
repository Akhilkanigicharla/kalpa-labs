#!/usr/bin/env python3
"""A pull request may leave out only the tests of worlds it can't break, and quality.yml must agree with the map."""
import os, re, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ci_worlds as C  # noqa: E402

with open(os.path.join(HERE, "..", "..", ".github", "workflows", "quality.yml"), encoding="utf-8") as f:
    YML = f.read()
BLOCKS = dict(re.findall(r"^  ([\w-]+):\n(.*?)(?=^  [\w-]+:\n|\Z)", YML.split("\njobs:\n", 1)[1], re.M | re.S))


class Lanes(unittest.TestCase):
    def test_in_doubt_everything_runs(self):
        for files in ([], ["00-hq/design/tokens.css", "README.md"], ["00-hq/site/index.html"], [".github/workflows/quality.yml"], ["00-hq/tools/x.py"]):
            self.assertEqual(C.needed(files), ["all"])

    def test_only_the_touched_worlds(self):
        self.assertEqual(C.needed(["04-extensions/src/a.ts"]), ["tab-lifeboat"])
        self.assertEqual(C.needed(["00-hq/agents/runner.py"]), [])
        self.assertEqual(C.needed(["06-finops/src/a.py", "03-kits/x"]), ["python-worlds", "kits", "kit-shop", "kit-tracker", "kit-addons", "jobcard"])

    def test_the_workflow_skips_exactly_the_mapped_jobs_and_never_on_main(self):
        self.assertEqual({j for j, b in BLOCKS.items() if "needs.lanes.outputs.jobs" in b.split("steps:")[0]}, set(C.JOBS))
        for j in C.JOBS:
            self.assertIn(f"contains(needs.lanes.outputs.jobs, ' {j} ')", BLOCKS[j])
            self.assertIn("contains(needs.lanes.outputs.jobs, ' all ')", BLOCKS[j])
            self.assertIn("!cancelled()", BLOCKS[j])
        self.assertIn("github.event_name", BLOCKS["lanes"])

    def test_the_folders_a_job_runs_in_are_in_its_map(self):
        for j, dirs in C.JOBS.items():
            steps = re.sub(r"#.*", "", BLOCKS[j].split("steps:")[1])
            for d in set(re.findall(r"\b(0[1-8]-[a-z]+)/?", steps)):
                self.assertTrue(any(x.startswith(d) for x in dirs), f"{j} runs in {d}: add it to ci_worlds.py")


if __name__ == "__main__":
    unittest.main()
