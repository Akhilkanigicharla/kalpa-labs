#!/usr/bin/env python3
"""Oracle-first gate for GitHub's backup clock (18 Dec 2026, Akhil: "GitHub will check the availability of oracle jobs;
if not available, trigger with no tokens burned").

The Oracle timer (00-hq/n8n-oracle/kalpa_timer.py) starts our workflows on time with workflow_dispatch. Each of those
workflows also keeps a GitHub cron as a backup. On a cron run this gate asks GitHub when the Oracle timer last started
the same workflow:
  * started within --minutes (its normal gap + slack)  -> Oracle is alive, the backup run skips (run=0);
  * not started for longer, or never                   -> Oracle is down, the backup run does the job (run=1).
Any other trigger (manual, Oracle's own dispatch, push, pull request, workflow_run) always runs. If GitHub's API can't be
read, the backup runs: a duplicate run is better than a missed one. No Claude, no model calls: one free GitHub API read.

Output for $GITHUB_OUTPUT: "run=0" or "run=1" on stdout; the reason goes to stderr (shown in the job log).
Run: python3 oracle_gate.py --workflow agents.yml --minutes 45 [--settle 120]
Env: GITHUB_EVENT_NAME, GITHUB_REPOSITORY, GITHUB_TOKEN (needs actions: read).
"""
import json, os, sys, time, urllib.request
from datetime import datetime, timezone


def parse_ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def decide(event, last_dispatch, now, minutes):
    """(run, reason). last_dispatch: ISO time of the newest workflow_dispatch run, "" if none, None if unreadable."""
    if event != "schedule":
        return True, f"trigger is {event or 'unknown'}, not the backup clock"
    if last_dispatch is None:
        return True, "could not read GitHub's run list; backup runs to be safe"
    if not last_dispatch:
        return True, "Oracle timer has never started this workflow; backup runs"
    age = (now - parse_ts(last_dispatch)).total_seconds() / 60
    if age <= minutes:
        return False, f"Oracle timer started it {age:.0f} min ago (limit {minutes}); backup skipped"
    return True, f"Oracle timer last started it {age:.0f} min ago (limit {minutes}); Oracle looks down, backup runs"


def last_dispatch(repo, workflow, token, get=None):
    url = f"https://api.github.com/repos/{repo}/actions/workflows/{workflow}/runs?event=workflow_dispatch&per_page=1"
    try:
        if get:
            data = get(url)
        else:
            req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}", "User-Agent": "kalpa-oracle-gate",
                                                       "Accept": "application/vnd.github+json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.load(r)
        runs = data.get("workflow_runs") or []
        return runs[0]["created_at"] if runs else ""
    except Exception as e:  # network or auth trouble: say so, never crash the job
        print(f"run list unreadable ({type(e).__name__})", file=sys.stderr)
        return None


def main(argv, env=os.environ, now=None, get=None, sleep=time.sleep):
    arg = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    workflow, minutes, settle = arg("--workflow", ""), int(arg("--minutes", "60")), int(arg("--settle", "0"))
    if not workflow:
        print("usage: oracle_gate.py --workflow <file.yml> --minutes <n> [--settle <seconds>]", file=sys.stderr)
        return 2
    event = env.get("GITHUB_EVENT_NAME", "")
    seen = ""
    if event == "schedule":
        if settle:  # same-minute slots: give the Oracle timer's dispatch time to land first
            sleep(settle)
        seen = last_dispatch(env.get("GITHUB_REPOSITORY", ""), workflow, env.get("GITHUB_TOKEN", ""), get)
    run, why = decide(event, seen, now or datetime.now(timezone.utc), minutes)
    print(f"{workflow}: {why}", file=sys.stderr)
    print(f"run={1 if run else 0}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
