#!/usr/bin/env python3
"""The CEO's daily team check (team_check.py): every one of the 13 teams is listed, a quiet one is asked once a day,
the morning note gets one line, and the update ask names its files. No network, no model."""
import json, os, sys, tempfile
from datetime import datetime, timezone
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import team_check as T  # noqa: E402

NOW = datetime(2027, 1, 1, 17, 0, tzinfo=timezone.utc)
ROLES = json.load(open(os.path.join(HERE, "..", "agents", "org", "roles.json"), encoding="utf-8"))["roles"]
CMAP = {"roles": [{"id": "eng-backend", "dept": "eng", "jobs_14d": 3, "last_job": {"date": "2026-12-29", "title": "old", "result": "rejected"}},
                  {"id": "mkt-seo", "dept": "marketing", "jobs_14d": 5, "last_job": {"date": "2027-01-01", "title": "SEO page", "result": "passed"}}]}

# 1. all 13 departments are listed, also those with no job; quiet = nothing newer than two days
ts = T.teams(CMAP, NOW)
assert len(ts) == 13 and set(ts) == {r["dept"] for r in ROLES}, sorted(ts)
assert ts["eng"]["quiet"] and not ts["marketing"]["quiet"] and ts["legal"]["quiet"] and ts["legal"]["date"] == ""
assert ts["marketing"]["title"] == "SEO page" and ts["eng"]["jobs_14d"] == 3
line = T.line(ts, NOW)
assert line.startswith("Teams: 1 of 13 sent work in 2 days; quiet: ") and "Engineering" in line and "Marketing" not in line, line
assert any("[QUIET]" in r and r.startswith("Legal: no job on record") for r in T.table(ts, NOW))

# 2. the record holds a merge by its number, never by a number inside another
rows = [{"at": "2027-01-01T15:58:00Z", "what": "merged #417: Agents: handed jobs name their files", "where": "PR 417"},
        {"at": "2027-01-01T15:00:00Z", "what": "merged #4170: something else", "where": "PR 4170"}]
assert T.holds(rows, ["417"]) is rows[0] and T.holds(rows[1:], ["417"]) is None and T.holds(rows, ["weekend", "timer"]) is None
d = tempfile.mkdtemp()
os.makedirs(os.path.join(d, "record"))
with open(os.path.join(d, "record", "2027-01-01.jsonl"), "w") as f:
    f.write(json.dumps(rows[0]) + "\n")
assert T.record_lines(d, NOW) == [rows[0]]

# 3. the daily run asks each quiet team once a day (brain-task.yml "ask"), keeps the result, writes the note line
calls = []
st = SimpleNamespace(d={})
b = SimpleNamespace(st=st, notion=None, gh=SimpleNamespace(file=lambda p: json.dumps(CMAP), dispatch=lambda wf, inputs=None: calls.append((wf, inputs)) or True))
out = T.run(b, NOW)
assert out == line and st.d["team_check"]["line"] == line and len(calls) == 12, (out, len(calls))
assert all(wf == "brain-task.yml" and i["cmd"] == "ask" and i["id"].startswith("team-update-") and i["id"].endswith("-0101") for wf, i in calls)
T.run(b, NOW)
assert len(calls) == 12  # the same day: no second ask

# 4. the ask itself: one job in the hq queue, owned by a maker of that department, checked by its gate, with files
import task_intake as TI  # noqa: E402
saved = []
TI.change = lambda path, branch, fn, msg: saved.append((path, fn([])))
job = TI.ask(SimpleNamespace(id="team-update-legal-0101"))
assert saved[0][0] == "00-hq/tasks/hq.json" and saved[0][1] == [job]
assert job["owner"] != job["checker"] and job["checker"] == "legal-compliance" and job["read"], job
try:
    TI.ask(SimpleNamespace(id="team-update-nosuch-0101"))
    raise AssertionError("an unknown department was accepted")
except SystemExit:
    pass


# 5. the brain is allowed to start exactly that ask, and installs the file
cfg = json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8"))
assert "ask" in json.dumps(cfg) and cfg["schedule_ist"]["teams"] == "08:00"
assert "team_check.py" in open(os.path.join(HERE, "install.sh"), encoding="utf-8").read()
print("team check: all checks passed")
