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
JOBS = {"botbhai": ("01-botbhai/", "02-jobcard/lib/", "04-extensions/site/", "00-hq/agents/", "00-hq/marketing/", "00-hq/vendor/", "00-hq/log/", "00-hq/ROADMAP.md"),
        "python-worlds": ("05-deals/", "06-finops/", "07-trading/", "00-hq/agents/"), "kits": KITS, "kit-shop": KITS, "kit-tracker": KITS, "kit-addons": KITS,
        "jobcard": ("02-jobcard/", "08-microapps/", "06-finops/src/", "00-hq/research/", "00-hq/n8n-selfhost/"), "tab-lifeboat": ("04-extensions/",)}
# shared by every world: a change here runs everything
SHARED = ("00-hq/design/", "00-hq/site/", "00-hq/tools/")
# ...except the parts no world reads (checked by the test): our own dashboards, notes, demos and tools. The jobs that always
# run test these. tap_sync.py writes into the worlds, and ci_worlds.py is this rule itself, so both still run everything.
OURS = re.compile(r"00-hq/tools/(?!tap_sync|ci_worlds|test_ci_worlds)|00-hq/design/(?:.*\.md$|.*\.test\.m?js$|.*-demo\.\w+$|test_|kingdom-|hq-office|ceo-room|ui155/|unslop/|ui_audit)|\.gitleaksignore$")
KNOWN = re.compile(r"0[0-8]-[a-z]+/|\.github/|\.claude/|[^/]+\.md$")
GATE = ".github/workflows/quality.yml"


def blocks(yml):
    """The gate file as {job: text}, with everything before the jobs under ""."""
    head, _, jobs = yml.partition("\njobs:\n")
    return {"": head, **dict(re.findall(r"^  ([\w-]+):\n(.*?)(?=^  [\w-]+:\n|\Z)", jobs, re.M | re.S))}


def gate_jobs(old, new):
    """Which world jobs a change to the gate file touches: only their own steps changed -> only they run. "all" for the rest."""
    a, b = blocks(old), blocks(new)
    changed = {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}
    if not old or changed & {"", "lanes"} or a.keys() - b.keys():
        return ["all"]
    return [j for j in JOBS if j in changed]


def needed(files, gate=("all",)):
    """gate: what gate_jobs() said, used when the gate file itself is in the change."""
    files = list(files)
    extra = list(gate) if GATE in files else []
    rest = [f for f in files if f != GATE and not OURS.match(f)]
    if not files or "all" in extra or any(f.startswith(SHARED) or not KNOWN.match(f) for f in rest):
        return ["all"]
    return [j for j, dirs in JOBS.items() if j in extra or any(f.startswith(dirs) for f in rest)]


def git(*a):
    r = subprocess.run(["git", *a], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def main(argv):
    if argv[:1] == ["--files"]:
        print(" ".join(needed(argv[1:])) or "none")
        return 0
    files = git("diff", "--name-only", "--no-renames", f"{argv[0]}...HEAD").split("\n")[:-1]
    base = git("merge-base", argv[0], "HEAD").strip()
    gate = gate_jobs(git("show", f"{base}:{GATE}"), git("show", f"HEAD:{GATE}")) if GATE in files else ()
    print(" ".join(needed(files, gate)) or "none")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
