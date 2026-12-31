#!/usr/bin/env python3
"""A pull request may leave out only the tests of worlds it can't break, and quality.yml must agree with the map."""
import os, re, subprocess, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ci_worlds as C  # noqa: E402

with open(os.path.join(HERE, "..", "..", ".github", "workflows", "quality.yml"), encoding="utf-8") as f:
    YML = f.read()
BLOCKS = dict(re.findall(r"^  ([\w-]+):\n(.*?)(?=^  [\w-]+:\n|\Z)", YML.split("\njobs:\n", 1)[1], re.M | re.S))

READS = re.compile(r"""["'`/ (](0\d-(?:hq|botbhai|jobcard|kits|extensions|deals|finops|trading|microapps))["'`]?(?:\s*[/,]\s*|\s*\)?\s*/\s*)["'`]?([\w.-]+)""")


class Lanes(unittest.TestCase):
    def test_in_doubt_everything_runs(self):
        for files in ([], ["00-hq/design/tokens.css", "README.md"], ["00-hq/site/index.html"], [".github/workflows/quality.yml"], ["00-hq/tools/tap_sync.py"],
                      ["00-hq/tools/ci_worlds.py"], ["00-hq/design/kui/kui.css"], ["00-hq/tools/x.py", "00-hq/design/tap.js"]):
            self.assertEqual(C.needed(files), ["all"])

    def test_only_the_touched_worlds(self):
        self.assertEqual(C.needed(["04-extensions/src/a.ts"]), ["tab-lifeboat"])
        self.assertEqual(C.needed(["00-hq/brain/brain.py", "README.md"]), [])
        self.assertEqual(C.needed(["06-finops/src/a.py", "03-kits/x"]), ["python-worlds", "kits", "kit-shop", "kit-tracker", "kit-addons", "jobcard"])

    def test_our_own_tools_and_notes_run_no_world(self):
        for f in ("00-hq/tools/daily_brief.py", "00-hq/design/MOTION-20.md", "00-hq/design/kingdom-control-room.html", "00-hq/design/theme.test.mjs", ".gitleaksignore"):
            self.assertEqual(C.needed([f]), [], f)
        self.assertEqual(C.needed(["00-hq/tools/x.py", "04-extensions/a.ts"]), ["tab-lifeboat"])

    def test_a_change_to_the_gate_runs_the_jobs_it_changed(self):
        one = YML.replace("      - run: npm run compile\n", "      - run: npm run compile -- --x\n", 1)
        self.assertEqual(C.gate_jobs(YML, one), ["tab-lifeboat"])
        self.assertEqual(C.gate_jobs(YML, YML.replace("  design:\n", "  design:\n    # a new line\n", 1)), [])
        self.assertEqual(C.needed([C.GATE, "00-hq/tools/x.py"], []), [])
        self.assertEqual(C.needed([C.GATE, "03-kits/engine/a.py"], ["jobcard"]), ["kits", "kit-shop", "kit-tracker", "kit-addons", "jobcard"])
        for bad in (YML.replace("contents: read", "contents: write", 1), YML.replace("  lanes:\n", "  lanes:\n    # x\n", 1), YML.replace("  jobcard:\n", "  jobcard2:\n", 1)):
            self.assertEqual(C.gate_jobs(YML, bad), ["all"])
        self.assertEqual(C.gate_jobs("", YML), ["all"])
        self.assertEqual(set(C.blocks(YML)) - {""}, set(BLOCKS))

    def test_no_world_reads_what_we_call_our_own(self):
        root, bad = os.path.join(HERE, "..", ".."), []
        files = subprocess.run(["git", "ls-files", "0[1-8]-*"], cwd=root, capture_output=True, text=True, check=True).stdout.split("\n")
        rx = re.compile(r"""00-hq["']?\s*[/,]\s*["']?(tools|design)["']?\s*[/,]\s*["']?([\w./-]+)""")
        for f in files:
            if not re.search(r"\.(py|m?js|cjs|tsx?|sh|json|astro)$", f) or re.search(r"node_modules|/dist/|/vendor/", f):
                continue
            with open(os.path.join(root, f), encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if line.strip().startswith(("#", "//", "*", "/*", '"""', '"description')):
                        continue
                    bad += [f"{f}: {line.strip()[:120]}" for a, b in rx.findall(re.split(r"\s(?:#|//)\s", line)[0]) if C.OURS.match(f"00-hq/{a}/{b}")]
        self.assertEqual(bad, [], "a world reads it: take it out of OURS in ci_worlds.py")

    def test_a_change_outside_the_folder_still_runs_the_tests_that_read_it(self):
        self.assertIn("botbhai", C.needed(["02-jobcard/lib/ops-alert.js"]))
        self.assertIn("kits", C.needed(["05-deals/site/src/lib/tax.ts"]))
        self.assertIn("botbhai", C.needed(["00-hq/agents/company-facts.md"]))
        self.assertEqual(C.needed(["package.json"]), ["all"])

    def test_every_folder_a_world_reads_is_on_the_map(self):
        """The world's code and tests, read as text: a path into another world or into 00-hq must be mapped or shared."""
        root = os.path.join(HERE, "..", "..")
        files = subprocess.run(["git", "ls-files", "0[1-8]-*"], cwd=root, capture_output=True, text=True, check=True).stdout.split("\n")
        jobs = {w: [d for j, d in C.JOBS.items() if any(x.startswith(w) and x.count("/") == 1 for x in d)] for w in ("01", "02", "03", "04", "05", "06", "07", "08")}
        elsewhere = {"05": ("03-kits/",)}  # its kits.test.ts and delivery.test.ts run in calculators.yml, not here
        missing = set()
        for f in files:
            if not re.search(r"\.(py|m?js|cjs|tsx?|sh)$", f) or re.search(r"node_modules|/dist/|/vendor/|/research/", f):
                continue
            with open(os.path.join(root, f), encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if line.strip().startswith(("#", "//", "*")):
                        continue
                    for a, b in READS.findall(line.split(" # ")[0]):
                        path = f"{a}/{b}/"
                        if a[:2] == f[:2] or path.startswith(C.SHARED) or b.startswith("design") or path.startswith(elsewhere.get(f[:2], "-")):
                            continue
                        if not all(any(path.startswith(d.rstrip("/")) or d.startswith(path) for d in dirs) for dirs in jobs[f[:2]]):
                            missing.add(f"{f} reads {path}")
        self.assertEqual(sorted(missing), [], "add the folder to that world's jobs in ci_worlds.py")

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
