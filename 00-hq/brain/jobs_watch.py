"""The brain's own job check, morning and evening (25 Dec 2026, Akhil: "What the hell brain is doing ask brain to do a
thorough check"). Plain code, no model: job_check.py compares every scheduled job's planned slots with GitHub's run
history for the last 12 hours. Akhil hears about it only when something was missed or failing, in one Telegram line that
names the jobs and what the brain did; /jobs shows the table from the newest check. Each check is kept on the server
(state dir, jobs-<date>-<am|pm>.json) so anyone can see what the brain itself found."""
import json, os

import job_check
from util import IST, now_utc

HOURS = 12
# A job that missed its newest slot is started once by the brain, but only these checkers and syncs: started late they do
# the same work and send nothing to customers. Jobs on the never-touch list (Map Story orders, the marketing autopilot,
# deals, alerts, backups) are reported only; the Oracle timer and oracle-backup.yml start those.
CATCH_UP = ("smoke.yml", "n8n-watchdog.yml", "notion-sync.yml", "brain-kb.yml")


class Reader:
    """job_check's reads through the brain's own GitHub client, so every read passes the brain's Policy list."""
    def __init__(self, gh):
        self.gh = gh

    def get(self, path):
        return self.gh.get(f"/repos/{self.gh.r}{path}")

    def text(self, path):
        return self.gh.file(path)


def run(brain, hours=HOURS, gh=None, now=None, timer=None):
    """Check, keep the result, start a missed catch-up job once, and tell Akhil only when something is wrong."""
    now = now or now_utc()
    gh = gh or Reader(brain.gh)
    rows = job_check.check(gh, now, hours, timer=timer or job_check.due, born=lambda wf: None)
    started = []
    for wf, r in sorted(rows.items()):
        newest = (r.get("missed_slots") or [])[-1:]
        if wf in CATCH_UP and r["state"] in ("late", "silent") and newest and not brain.dry:
            try:
                brain.gh.dispatch(wf)
                started.append(wf)
            except Exception as e:  # noqa: BLE001  a failed start is reported, never retried in a loop
                r["start_failed"] = type(e).__name__
    out = {"at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "hours": hours, "jobs": rows, "started": started}
    path = os.path.join(brain.st.dir, f"jobs-{now.astimezone(IST):%Y-%m-%d}-{'am' if now.astimezone(IST).hour < 12 else 'pm'}.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, default=str)
    line = job_check.telegram_line(rows)
    if line:
        brain.say(line + (f" I started again: {', '.join(w.replace('.yml', '') for w in started)}." if started else ""))
    brain.st.log("jobs", checked=len(rows), bad=sum(r["state"] in ("silent", "failing", "late") for r in rows.values()),
                 started=started)
    return {"checked": len(rows), "started": started, "told": bool(line)}


def text(brain):
    """/jobs: the newest check, problems first, in a few lines."""
    files = sorted(f for f in os.listdir(brain.st.dir) if f.startswith("jobs-") and f.endswith(".json"))
    if not files:
        return "No job check yet. It runs at 08:05 and 20:05 IST."
    d = json.load(open(os.path.join(brain.st.dir, files[-1]), encoding="utf-8"))
    bad = {wf: r for wf, r in d["jobs"].items() if r["state"] not in ("works", "not due", "switched off")}
    head = f"Job check {job_check.ts(d['at']).astimezone(IST):%d %b %H:%M IST}, last {d['hours']} h: {len(d['jobs'])} jobs, {len(bad)} need a look."
    lines = [f"- {wf.replace('.yml', '')}: {r['state']}, {r.get('on_time', 0)} of {r.get('planned', 0)} on time" for wf, r in sorted(bad.items())]
    return "\n".join([head] + lines[:15] + ([f"...and {len(lines) - 15} more"] if len(lines) > 15 else []))
