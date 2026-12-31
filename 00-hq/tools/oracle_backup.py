#!/usr/bin/env python3
"""GitHub starts what the Oracle timer missed (18 Dec 2026, Akhil: "GitHub will check the availability of oracle jobs;
if not available, trigger with no tokens burned").

The Oracle timer (00-hq/n8n-oracle/kalpa_timer.py) is the only clock for the workflows in its due() list; their own
GitHub crons were removed so nothing runs twice. This script runs from oracle-backup.yml about every 15 minutes and,
for each of those workflows, finds the newest slot the timer should have started (between --lookback and --grace
minutes ago). If no workflow_dispatch run of that workflow was created since that slot (minus 2 minutes of clock
slack), Oracle missed it, so this starts it once with GitHub's own token. Any start counts (Oracle, a person,
worlds-health's backup, or this script), so a missed slot is started at most once.
Free: a few GitHub API reads, no Claude, no model calls. If a run list can't be read, that workflow is skipped and
named in the log (starting blind could double a run).

Run: python3 oracle_backup.py [--dry-run] [--now 2026-12-18T10:00:00Z] [--lookback 360] [--grace 15]
Env: GITHUB_REPOSITORY, GITHUB_TOKEN (actions: write to start, read for --dry-run).
"""
import json, os, sys, urllib.request, urllib.error
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "n8n-oracle"))
from kalpa_timer import due  # the Oracle timer's own schedule: one source of truth

SLACK = timedelta(minutes=2)


def parse_ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def latest_slots(now, lookback=360, grace=15):
    """{workflow: newest 5-minute tick in [now - lookback, now - grace] at which the timer should have started it}."""
    end = now - timedelta(minutes=grace)
    t = (now - timedelta(minutes=lookback)).replace(second=0, microsecond=0)
    t = t.replace(minute=t.minute - t.minute % 5)
    if t < now - timedelta(minutes=lookback):
        t += timedelta(minutes=5)
    out = {}
    while t <= end:
        for wf in due(t):
            if "@" not in wf.partition("?")[0]:  # a one-time run on another branch ("file.yml@branch") is never re-started
                out[wf] = t
        t += timedelta(minutes=5)
    return out


def missed(slots, runs_for):
    """(to_start [(workflow, slot)], unreadable [workflow]). runs_for(wf) -> dispatch runs (dicts with created_at) or None."""
    start, unreadable = [], []
    for wf, slot in sorted(slots.items()):
        runs = runs_for(wf.partition("?")[0])  # "file.yml?action=x": the run list is per workflow file
        if runs is None:
            unreadable.append(wf)
        elif not any(parse_ts(r["created_at"]) >= slot - SLACK for r in runs if r.get("created_at")):
            start.append((wf, slot))
    return start, unreadable


def api(method, url, token, body=None):
    req = urllib.request.Request(url, data=body, method=method, headers={
        "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "User-Agent": "kalpa-oracle-backup"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception as e:  # network trouble: report, never crash
        return f"error {type(e).__name__}", b""


def main(argv, env=os.environ, call=api):
    arg = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    now = parse_ts(arg("--now", "")) if "--now" in argv else datetime.now(timezone.utc)
    dry = "--dry-run" in argv
    repo, token = env.get("GITHUB_REPOSITORY", "Akhilkanigicharla/kalpa-labs"), env.get("GITHUB_TOKEN", "")
    base = f"https://api.github.com/repos/{repo}/actions/workflows"

    def runs_for(wf):
        st, body = call("GET", f"{base}/{wf}/runs?event=workflow_dispatch&per_page=10", token)
        if st != 200:
            return None
        try:
            return json.loads(body).get("workflow_runs", [])
        except ValueError:
            return None

    slots = latest_slots(now, int(arg("--lookback", "360")), int(arg("--grace", "15")))
    start, unreadable = missed(slots, runs_for)
    print(f"{now:%H:%M} UTC: {len(slots)} workflows due in the window, {len(start)} missed by Oracle")
    for wf in unreadable:
        print(f"  {wf}: run list unreadable, left alone")
    failed = 0
    for wf, slot in start:
        if dry:
            print(f"  {wf}: Oracle missed {slot:%H:%M} UTC -> would start it (dry run)")
            continue
        name, _, arg = wf.partition("?")
        body = {"ref": "main", **({"inputs": dict([arg.split("=", 1)])} if arg else {})}
        st, _ = call("POST", f"{base}/{name}/dispatches", token, json.dumps(body).encode())
        print(f"  {wf}: Oracle missed {slot:%H:%M} UTC -> started ({st})")
        failed += st != 204
    return 1 if failed or unreadable else 0  # red run = something to look at (worlds-health watches this workflow)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
