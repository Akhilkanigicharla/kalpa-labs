#!/usr/bin/env python3
"""Tests for oracle_backup.py (no network). Run: python3 00-hq/tools/test_oracle_backup.py"""
import contextlib, io, json, os, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oracle_backup as ob

U = lambda d, h, m: datetime(2026, 12, d, h, m, tzinfo=timezone.utc)  # 18 Dec 2026 is a Friday
iso = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")
passed = 0


def check(cond, name):
    global passed
    assert cond, name
    passed += 1


# latest_slots(): the timer's own schedule, newest slot per workflow, inside [now - lookback, now - grace]
s = ob.latest_slots(U(18, 10, 37))
check(s["agents.yml"] == U(18, 10, 20), "agents: newest :20/:50 slot at least 15 min old")
check(s["worlds-health.yml"] == U(18, 10, 5), "worlds-health: :05 slot")
check(s["heartbeat.yml"] == U(18, 8, 50), "heartbeat: :50 of an even hour")
check(s["live-rooms.yml"] == U(18, 9, 10), "live rooms: :10 of an odd hour")
check(s["job-alerts.yml"] == U(18, 9, 45), "job alerts: :45 of an odd hour (A525)")
check("daily-brief.yml" not in s and "gold-demo-daily.yml" not in s, "evening jobs not due yet")
check(ob.latest_slots(U(18, 10, 34))["agents.yml"] == U(18, 9, 50), "a 14-min-old slot waits for the grace period")
check(ob.latest_slots(U(18, 15, 46))["daily-brief.yml"] == U(18, 15, 30), "21:00 IST brief slot")
check(ob.latest_slots(U(18, 21, 0))["daily-brief.yml"] == U(18, 15, 30), "still caught 5.5 h later")
check("daily-brief.yml" not in ob.latest_slots(U(18, 21, 31)), "older than the 6 h look-back: left alone")
_one = ob.latest_slots(datetime(2026, 12, 26, 2, 0, tzinfo=timezone.utc))
check(not [w for w in _one if "@" in w] and "notion-sync.yml" in _one, "a one-time run on another branch is never re-started")
check(ob.latest_slots(U(18, 16, 46)).get("gold-demo-daily.yml") == U(18, 16, 30), "gold check on a Friday")
check("gold-demo-daily.yml" not in ob.latest_slots(U(19, 16, 46)), "no gold check on Saturday")
check("live-rooms.yml" not in ob.latest_slots(U(18, 2, 0), lookback=120), "no live-rooms slot at night")

# missed(): a dispatch since the slot (2 min slack) covers it
slot = {"agents.yml": U(18, 10, 20)}
runs = lambda created: (lambda wf: [{"created_at": iso(c)} for c in created])
check(ob.missed(slot, runs([U(18, 10, 20) + timedelta(seconds=8)])) == ([], []), "Oracle started it -> nothing")
check(ob.missed(slot, runs([U(18, 10, 19)])) == ([], []), "clock skew inside the slack -> nothing")
check(ob.missed(slot, runs([U(18, 9, 50)])) == ([("agents.yml", U(18, 10, 20))], []), "only an older start -> missed")
check(ob.missed(slot, runs([])) == ([("agents.yml", U(18, 10, 20))], []), "never started -> missed")
check(ob.missed(slot, lambda wf: None) == ([], ["agents.yml"]), "unreadable run list -> left alone, reported")


# main(): the whole loop against a fake GitHub
def run(argv, lists, post_status=204):
    calls = []

    def call(method, url, token, body=None):
        calls.append((method, url))
        if method == "POST":
            return post_status, b""
        wf = url.split("/workflows/")[1].split("/")[0]
        if wf not in lists:
            return 200, json.dumps({"workflow_runs": []}).encode()
        return (200, json.dumps({"workflow_runs": [{"created_at": iso(c)} for c in lists[wf]]}).encode()) \
            if lists[wf] is not None else (500, b"")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = ob.main(argv, env={"GITHUB_REPOSITORY": "o/r", "GITHUB_TOKEN": "x"}, call=call)
    return rc, out.getvalue(), calls


alive = {"agents.yml": [U(18, 10, 20)], "worlds-health.yml": [U(18, 10, 5)], "heartbeat.yml": [U(18, 8, 50)],
         "live-rooms.yml": [U(18, 9, 10)], "facts-audit.yml": [U(18, 6, 35)], "job-alerts.yml": [U(18, 9, 45)],
         "deals-poster.yml": [U(18, 7, 5)], "autoship.yml": [U(18, 8, 25)], "night-report.yml": [U(18, 5, 0)],
         "promo-autopilot.yml": [U(18, 10, 0)], "map-story-orders.yml": [U(18, 10, 20)], "money-scout.yml": [U(18, 10, 15)],
         "research-desk.yml": [U(18, 7, 45)], "sales-desk.yml": [U(18, 4, 30)], "exam-alerts.yml": [U(18, 1, 35)],
         "notion-sync.yml": [U(18, 8, 20)]}
rc, out, calls = run(["--now", "2026-12-18T10:37:00Z"], alive)
check(rc == 0 and not [c for c in calls if c[0] == "POST"], "Oracle alive -> no starts, green")
check("0 missed" in out, "log says nothing was missed")

dead = {"agents.yml": [U(18, 4, 50)], "worlds-health.yml": [U(18, 5, 5)]}
rc, out, calls = run(["--now", "2026-12-18T10:37:00Z"], dead)
posts = sorted(u.split("/workflows/")[1] for m, u in calls if m == "POST")
check(rc == 0, "starts accepted -> green")
check("agents.yml/dispatches" in posts and "worlds-health.yml/dispatches" in posts and "live-rooms.yml/dispatches" in posts,
      "Oracle down -> each missed workflow started once")
check(len(posts) == len(set(posts)), "never two starts of one workflow in a run")

rc, out, calls = run(["--now", "2026-12-18T10:37:00Z", "--dry-run"], dead)
check(rc == 0 and not [c for c in calls if c[0] == "POST"] and "would start" in out, "dry run starts nothing")

rc, out, _ = run(["--now", "2026-12-18T10:37:00Z"], dead, post_status=403)
check(rc == 1, "a refused start turns the run red")
rc, out, calls = run(["--now", "2026-12-18T10:37:00Z"], {**alive, "agents.yml": None})
check(rc == 1 and "unreadable" in out and not [c for c in calls if c[0] == "POST"], "unreadable list -> red, no blind start")

# the six workflows Oracle starts no longer have their own GitHub cron (one clock, no double runs)
WF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".github", "workflows")
for f in ("agents.yml", "heartbeat.yml", "live-rooms.yml", "daily-brief.yml", "gold-demo-daily.yml"):
    check("cron:" not in open(os.path.join(WF, f), encoding="utf-8").read(), f"{f} has no GitHub cron")
wh = open(os.path.join(WF, "worlds-health.yml"), encoding="utf-8").read()
check(wh.count("cron:") == 1 and '"3 3 * * *"' in wh, "worlds-health keeps only its daily-note backup cron")
bk = open(os.path.join(WF, "oracle-backup.yml"), encoding="utf-8").read()
check("cron:" in bk and "actions: write" in bk and "--dry-run" in bk, "oracle-backup.yml: cron, may start, PRs dry-run")

print(f"oracle_backup: {passed} checks passed")
