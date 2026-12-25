#!/usr/bin/env python3
"""Which world tests a pull request needs (25 Dec 2026: 16 runs of 17 jobs waited for GitHub's free machines, most of them testing
worlds the change never touched). Prints the job names as one line; "all" when in doubt. Main, hand-started runs and the free
builder's gate always run everything, so nothing reaches a customer on part of the tests.

  python3 00-hq/tools/ci_worlds.py origin/main        # what this branch changes
  python3 00-hq/tools/ci_worlds.py --files a b        # for the test"""
import re, subprocess, sys

KITS = ("03-kits/", "01-botbhai/botbhai/", "05-deals/site/", "00-hq/agent-engine/")  # the tax kit is checked against the site's tax engine
# quality.yml job -> the folders its tests read, its own world first. A world whose code starts to read another folder fails
# test_ci_worlds.py until that folder is here. The other jobs (hygiene, engineering, design, slopcheck, site, dashboards) always run.
JOBS = {"botbhai": ("01-botbhai/", "02-jobcard/lib/", "00-hq/agents/", "00-hq/marketing/", "00-hq/vendor/", "00-hq/log/", "00-hq/ROADMAP.md"),
        "python-worlds": ("05-deals/", "06-finops/", "07-trading/"), "kits": KITS, "kit-shop": KITS, "kit-tracker": KITS, "kit-addons": KITS,
        "jobcard": ("02-jobcard/", "08-microapps/", "06-finops/src/", "00-hq/research/"), "tab-lifeboat": ("04-extensions/",)}
# shared by every world: a change here runs everything
SHARED = ("00-hq/design/", "00-hq/site/", "00-hq/tools/", ".github/workflows/quality.yml")
KNOWN = re.compile(r"0[0-8]-[a-z]+/|\.github/|\.claude/|[^/]+\.md$")


def needed(files):
    if not files or any(f.startswith(SHARED) or not KNOWN.match(f) for f in files):
        return ["all"]
    return [j for j, dirs in JOBS.items() if any(f.startswith(dirs) for f in files)]


def main(argv):
    if argv[:1] == ["--files"]:
        files = argv[1:]
    else:
        r = subprocess.run(["git", "diff", "--name-only", "--no-renames", f"{argv[0]}...HEAD"], capture_output=True, text=True)
        files = r.stdout.split("\n")[:-1] if r.returncode == 0 else []
    print(" ".join(needed(files)) or "none")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
