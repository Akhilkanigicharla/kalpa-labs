#!/usr/bin/env python3
"""Tests for oracle_gate.py (no network). Run: python3 00-hq/tools/test_oracle_gate.py"""
import contextlib, io, os, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oracle_gate as og

NOW = datetime(2026, 12, 18, 10, 0, tzinfo=timezone.utc)
iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")
passed = 0


def check(cond, name):
    global passed
    assert cond, name
    passed += 1


def gate(argv, event, runs=None, boom=False):
    """Run main() with a fake GitHub; returns (stdout, stderr, urls asked, seconds slept)."""
    asked, slept = [], []

    def get(url):
        asked.append(url)
        if boom:
            raise OSError("down")
        return {"workflow_runs": runs or []}
    out, err = io.StringIO(), io.StringIO()
    env = {"GITHUB_EVENT_NAME": event, "GITHUB_REPOSITORY": "o/r", "GITHUB_TOKEN": "x"}
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = og.main(argv, env=env, now=NOW, get=get, sleep=slept.append)
    check(rc == 0, "exit 0")
    return out.getvalue().strip(), err.getvalue(), asked, slept


# decide(): only the backup clock is gated
check(og.decide("workflow_dispatch", "", NOW, 45)[0], "Oracle's own dispatch always runs")
check(og.decide("push", None, NOW, 45)[0], "push always runs")
check(og.decide("pull_request", "", NOW, 45)[0], "pull request always runs")
check(og.decide("workflow_run", "", NOW, 45)[0], "workflow_run always runs")
check(og.decide("schedule", iso(NOW - timedelta(minutes=20)), NOW, 45)[0] is False, "fresh Oracle start -> skip")
check(og.decide("schedule", iso(NOW - timedelta(minutes=45)), NOW, 45)[0] is False, "exactly at the limit -> skip")
check(og.decide("schedule", iso(NOW - timedelta(minutes=46)), NOW, 45)[0], "stale Oracle start -> backup runs")
check(og.decide("schedule", "", NOW, 45)[0], "never started by Oracle -> backup runs")
check(og.decide("schedule", None, NOW, 45)[0], "API unreadable -> backup runs (fail open)")
check("down" in og.decide("schedule", iso(NOW - timedelta(hours=5)), NOW, 45)[1], "reason says Oracle looks down")

# main(): output format, API use, settle wait
out, err, asked, slept = gate(["--workflow", "agents.yml", "--minutes", "45"], "schedule",
                              [{"created_at": iso(NOW - timedelta(minutes=10))}])
check(out == "run=0", "alive -> run=0")
check(asked and "workflows/agents.yml/runs?event=workflow_dispatch" in asked[0], "asks for dispatch runs of that file")
check("skipped" in err and not slept, "reason logged, no wait by default")

out, _, _, _ = gate(["--workflow", "agents.yml", "--minutes", "45"], "schedule", [{"created_at": iso(NOW - timedelta(hours=3))}])
check(out == "run=1", "down -> run=1")
out, _, _, _ = gate(["--workflow", "agents.yml", "--minutes", "45"], "schedule", [])
check(out == "run=1", "no dispatch history -> run=1")
out, err, _, _ = gate(["--workflow", "agents.yml", "--minutes", "45"], "schedule", boom=True)
check(out == "run=1" and "unreadable" in err, "API error -> run=1 and says why")

out, _, asked, slept = gate(["--workflow", "daily-brief.yml", "--minutes", "30", "--settle", "120"], "workflow_dispatch")
check(out == "run=1" and not asked and not slept, "dispatch: no API call, no wait")
_, _, _, slept = gate(["--workflow", "daily-brief.yml", "--minutes", "30", "--settle", "120"], "schedule",
                      [{"created_at": iso(NOW - timedelta(minutes=1))}])
check(slept == [120], "same-minute slot waits before looking")

with contextlib.redirect_stderr(io.StringIO()):
    check(og.main([], env={}) == 2, "missing --workflow -> usage error")

# every gated workflow calls the gate with a window longer than the Oracle timer's gap for it
WF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".github", "workflows")
GAPS = {"agents.yml": 30, "heartbeat.yml": 120, "worlds-health.yml": 60, "live-rooms.yml": 120,
        "daily-brief.yml": 1440, "gold-demo-daily.yml": 1440}
for wf, gap in GAPS.items():
    text = open(os.path.join(WF, wf), encoding="utf-8").read()
    check(f"oracle_gate.py --workflow {wf}" in text, f"{wf} uses the gate")
    m = int(text.split(f"oracle_gate.py --workflow {wf} --minutes ")[1].split()[0])
    if gap >= 1440:  # daily: wide enough for a late GitHub cron, short enough that yesterday's start doesn't count
        check(120 <= m < 1440, f"{wf} window {m} min fits a once-a-day job")
    else:
        check(m > gap, f"{wf} window {m} min covers Oracle's {gap} min gap")
    check("actions: read" in text, f"{wf} may read its run list")
    if gap >= 1440:  # once-a-day jobs share the cron minute with Oracle, so they must wait for its dispatch
        check("--settle" in text, f"{wf} waits for Oracle's same-minute start")

print(f"oracle_gate: {passed} checks passed")
