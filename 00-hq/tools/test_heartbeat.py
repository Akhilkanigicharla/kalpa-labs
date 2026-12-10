#!/usr/bin/env python3
"""Tests for heartbeat.py (no network). Run: python3 00-hq/tools/test_heartbeat.py"""
import json, os, sys, tempfile
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heartbeat as hb

NOW = datetime(2026, 12, 10, 19, 0, tzinfo=timezone.utc)
iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")
passed = 0


def check(cond, name):
    global passed
    assert cond, name
    passed += 1


def queues(rows_by_world):
    d = tempfile.mkdtemp()
    for w, rows in rows_by_world.items():
        json.dump(rows, open(os.path.join(d, w + ".json"), "w"))
    return d


empty = queues({"b1": [{"id": "K1", "status": "review"}]})
fresh = iso(NOW - timedelta(minutes=30))
old = iso(NOW - timedelta(hours=5))
broken = queues({
    "b2": [{"id": "K2", "status": "todo", "last_error": "no model answered", "updated": fresh}],
    "b3": [{"id": "K3", "status": "todo", "last_error": "no model answered", "updated": fresh},
           {"id": "K4", "status": "review", "last_error": "no model answered", "updated": fresh}],  # already reviewed: ignore
    "b4": [{"id": "K5", "status": "todo", "last_error": "no model answered", "updated": old}],     # old: ignore
    "hq": "not a list",
})

# healthy: green run 20 min ago, empty queues
check(hb.decide(NOW, NOW - timedelta(minutes=20), tasks_dir=empty) == [], "healthy is silent")
# stale: 200 min since the last green run
out = hb.decide(NOW, NOW - timedelta(minutes=200), tasks_dir=empty)
check(len(out) == 1 and "200 min" in out[0], "stale alert names the minutes")
# stale is never muted, even right after another alert
check(len(hb.decide(NOW, NOW - timedelta(minutes=200), NOW - timedelta(minutes=5), tasks_dir=empty)) == 1, "stale not muted")
# no green run on record at all
check("long time" in hb.decide(NOW, None, tasks_dir=empty)[0], "never ran")
# failed run alerts, but only once per 6 h
check(any("failed" in l for l in hb.decide(NOW, NOW, conclusion="failure", tasks_dir=empty)), "failed run alerts")
check(hb.decide(NOW, NOW, NOW - timedelta(hours=2), "failure", empty) == [], "failed run muted within 6 h")
check(len(hb.decide(NOW, NOW, NOW - timedelta(hours=7), "failure", empty)) == 1, "failed run alerts again after 6 h")
check(hb.decide(NOW, NOW, conclusion="cancelled", tasks_dir=empty) == [], "cancelled run is not an alarm")
# model outage: 2 fresh todo tasks in b2 + b3; old one and reviewed one ignored
out = hb.decide(NOW, NOW, tasks_dir=broken)
check(len(out) == 1 and "2 agent tasks" in out[0] and "b2, b3" in out[0], "model outage counts fresh todo only")
check(hb.decide(NOW, NOW, NOW - timedelta(hours=1), tasks_dir=broken) == [], "model outage muted within 6 h")
one = queues({"b2": [{"id": "K2", "status": "todo", "last_error": "no model answered", "updated": fresh}]})
check(hb.decide(NOW, NOW, tasks_dir=one) == [], "a single miss is not an outage")
# CLI exit codes
check(hb.main(["--now", iso(NOW), "--last-success", iso(NOW), "--tasks", empty]) == 0, "cli healthy exit 0")
check(hb.main(["--now", iso(NOW), "--last-success", iso(NOW - timedelta(hours=4)), "--tasks", empty]) == 1, "cli alert exit 1")
check(hb.main(["--now", iso(NOW), "--last-success", "", "--last-alert", "", "--tasks", empty]) == 1, "cli empty values")
print(f"PASS heartbeat: {passed} checks")
