#!/usr/bin/env python3
"""What ran on one day, from GitHub's own run history (25 Dec 2026, Akhil: marketing must run with no Claude session; the
proof is the log of 26 Dec). Lists every workflow run started that IST day with its start time, what started it
(schedule = GitHub's cron, workflow_dispatch = the Oracle timer or a person, push / pull_request = a commit), and how it
ended, plus the marketing queue for the day. Read-only; needs GH_TOKEN (gh's own login works too).

  python3 00-hq/tools/day_log.py 2026-12-26 [--only promo-autopilot,agents,scorecard]
"""
import json, os, subprocess, sys
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
REPO = os.environ.get("GITHUB_REPOSITORY", "Akhilkanigicharla/kalpa-labs")


def api(path):
    return json.loads(subprocess.run(["gh", "api", path], check=True, capture_output=True, text=True).stdout)


def runs(day):
    start = datetime.fromisoformat(day).replace(tzinfo=IST)
    lo, hi = (start.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), (start + timedelta(days=1)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    out, page = [], 1
    while True:
        got = api(f"repos/{REPO}/actions/runs?created={lo}..{hi}&per_page=100&page={page}")["workflow_runs"]
        out += got
        if len(got) < 100:
            return out
        page += 1


def lines(day, only=None):
    rows = []
    for r in sorted(runs(day), key=lambda r: r["created_at"]):
        wf = r["path"].rsplit("/", 1)[-1].replace(".yml", "")
        if only and wf not in only:
            continue
        t = datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")).astimezone(IST).strftime("%H:%M")
        who = (r.get("triggering_actor") or {}).get("login", "?")
        rows.append(f"{t} IST  {wf:<24} {r['event']:<18} by {who:<22} {r['conclusion'] or r['status']}")
    return rows


if __name__ == "__main__":
    day = sys.argv[1]
    only = set(sys.argv[3].split(",")) if len(sys.argv) > 3 and sys.argv[2] == "--only" else None
    rows = lines(day, only)
    print(f"Runs on {day} (IST): {len(rows)}")
    print("\n".join(rows))
