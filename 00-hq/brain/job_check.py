#!/usr/bin/env python3
"""Every scheduled job, planned against what really ran (25 Dec 2026, Akhil: "What the hell brain is doing ask brain to do a
thorough check"; on 24 Dec GitHub ran the marketing job 4 of about 36 times and nobody noticed, because the Oracle backup only
watched the workflows in the Oracle timer's list).

Plain code, no model. Planned slots come from every clock we have, read from the files themselves:
  * GitHub cron lines in .github/workflows/*.yml ("on: schedule");
  * the Oracle timer's due() list (00-hq/n8n-oracle/kalpa_timer.py), which also stands for the Cloudflare timer and the
    oracle-backup catch-up that start the same workflows.
Real runs come from GitHub's run history for each workflow (any event: schedule, dispatch). A slot counts as served when a
run of that workflow was created from 2 minutes before it: within GRACE it is on time, before the next slot it is late,
otherwise missed. Slots before the workflow file reached main, and workflows switched off in GitHub, are not judged.
Each job gets one verdict:
  works   most slots served and the newest finished run passed
  late    under 90% of slots started within 60 minutes (GitHub drops and delays cron slots)
  failing the newest finished runs failed
  silent  planned in the window, no run at all
  not read  GitHub would not give the run list
Output: a table (--md) or JSON, and with --telegram one line for Akhil only when something was missed or failing.
Every scheduled workflow is in the table by construction, so a new schedule is watched the day it lands; the test checks
that every cron line in the workflows is read.

Run: python3 job_check.py [--hours 48] [--md] [--json out.json] [--telegram] [--now 2026-12-25T07:00:00Z]
Env: GITHUB_REPOSITORY, GITHUB_TOKEN or GH_TOKEN (actions: read). Standard library only."""
import argparse, glob, json, os, re, sys, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
TIMER_PATHS = ("/usr/local/bin/kalpa-timer",  # the timer as it really runs on the Oracle box (bootstrap.sh)
               os.path.join(ROOT, "00-hq", "n8n-oracle", "kalpa_timer.py"), os.path.join(HERE, "kalpa_timer.py"))


def load_timer(paths=TIMER_PATHS):
    """The Oracle timer's due(t): the running copy on the server first, else the repo's."""
    import importlib.machinery, importlib.util
    for path in paths:
        if os.path.exists(path):
            spec = importlib.util.spec_from_loader("kalpa_timer", importlib.machinery.SourceFileLoader("kalpa_timer", path))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod.due
    return lambda t: []


due = load_timer()

IST = timezone(timedelta(hours=5, minutes=30))
GRACE = timedelta(minutes=60)   # GitHub cron starts up to an hour late on busy days
SLACK = timedelta(minutes=2)
MERGE = timedelta(minutes=10)
STARTS = {"schedule", "workflow_dispatch", "repository_dispatch"}  # a run for a pull request or a push serves no slot
CRON_RX = re.compile(r"""cron:\s*["']([^"']+)["']""")


def field(spec, lo, hi):
    """The set of values one cron field allows: *, a, a-b, */n, a-b/n and lists of those."""
    out = set()
    for part in spec.split(","):
        rng, _, step = part.partition("/")
        if rng == "*":
            a, b = lo, hi
        elif "-" in rng:
            a, b = map(int, rng.split("-"))
        else:
            a = b = int(rng)
            if step:
                b = hi
        out.update(range(a, b + 1, int(step) if step else 1))
    return out


def cron_match(expr, t):
    """True when the 5-field cron expression (UTC) fires at minute t. Day of month and day of week follow cron's rule:
    when both are restricted, either may match."""
    mi, hr, dom, mon, dow = expr.split()
    if t.minute not in field(mi, 0, 59) or t.hour not in field(hr, 0, 23) or t.month not in field(mon, 1, 12):
        return False
    wd = (t.weekday() + 1) % 7  # cron: 0 = Sunday
    d_ok, w_ok = t.day in field(dom, 1, 31), wd in (field(dow, 0, 7) | ({0} if "7" in dow else set()))
    if dom != "*" and dow != "*":
        return d_ok or w_ok
    return d_ok and w_ok


def workflow_crons(folder=None, gh=None):
    """{workflow file: [cron expressions]} from every workflow file: the local checkout, or main on GitHub (the server)."""
    folder = folder or os.path.join(ROOT, ".github", "workflows")
    texts = {}
    if os.path.isdir(folder):
        for path in sorted(glob.glob(os.path.join(folder, "*.yml"))):
            texts[os.path.basename(path)] = open(path, encoding="utf-8").read()
    elif gh:
        for f in gh.get("/contents/.github/workflows?ref=main"):
            if f.get("name", "").endswith(".yml"):
                texts[f["name"]] = gh.text(f".github/workflows/{f['name']}")
    out = {}
    for name, text in texts.items():
        found = CRON_RX.findall(text)
        if found:
            out[name] = found
    return out


def planned(start, end, crons, timer=due):
    """{workflow: {"slots": [datetime], "clocks": set of "github-cron" / "oracle-timer"}} for every minute in [start, end)."""
    out = {}
    t = start.replace(second=0, microsecond=0)
    while t < end:
        for wf, exprs in crons.items():
            if any(cron_match(e, t) for e in exprs):
                row = out.setdefault(wf, {"slots": [], "clocks": set()})
                row["slots"].append(t)
                row["clocks"].add("github-cron")
        if t.minute % 5 == 0:
            for wf in (j.partition("?")[0] for j in timer(t) if "@" not in j.partition("?")[0]):  # "file.yml?action=x" starts file.yml; "@branch" jobs run once off main
                row = out.setdefault(wf, {"slots": [], "clocks": set()})
                if not row["slots"] or row["slots"][-1] != t:
                    row["slots"].append(t)
                row["clocks"].add("oracle-timer")
        t += timedelta(minutes=1)
    for row in out.values():  # two clocks starting the same job 5 minutes apart are one slot, not two
        merged = []
        for s in sorted(row["slots"]):
            if not merged or s - merged[-1] > MERGE:
                merged.append(s)
        row["slots"] = merged
    return out


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def match(slots, made):
    """Each slot gets at most one run: the first one created from 2 minutes before it until the next slot (24 h for the
    newest slot). Returns (on time, late, missed) slot lists."""
    made, used, on, late, missed = sorted(made), set(), [], [], []
    for i, s in enumerate(slots):
        nxt = slots[i + 1] if i + 1 < len(slots) else s + timedelta(hours=24)
        hit = next((j for j, c in enumerate(made) if j not in used and s - SLACK <= c < max(nxt, s + SLACK)), None)
        if hit is None:
            missed.append(s)
            continue
        used.add(hit)
        (on if made[hit] <= s + GRACE else late).append(s)
    return on, late, missed


def verdict(slots, runs, now):
    """One job's row. runs: GitHub run dicts (created_at, status, conclusion, event, html_url), any order."""
    due_slots = [s for s in slots if s + GRACE < now]  # slots still inside their grace are not judged yet
    runs = [r for r in runs if r.get("event", "schedule") in STARTS]
    on, late, missed = match(due_slots, [ts(r["created_at"]) for r in runs])
    done = sorted((r for r in runs if r.get("status") == "completed" and r.get("conclusion") not in ("skipped", None)),
                  key=lambda r: r["created_at"], reverse=True)
    last = done[0] if done else None
    bad = [r for r in done[:3] if r.get("conclusion") in ("failure", "timed_out", "startup_failure")]
    row = {"planned": len(due_slots), "on_time": len(on), "late": len(late), "missed": len(missed), "runs": len(runs),
           "last": last and {"at": last["created_at"], "conclusion": last.get("conclusion"), "url": last.get("html_url")},
           "missed_slots": [s.strftime("%Y-%m-%dT%H:%MZ") for s in missed]}
    if due_slots and not runs:
        row["state"] = "silent"
    elif bad and len(bad) == min(3, len(done)):
        row["state"] = "failing"
    elif due_slots and len(on) < 0.9 * len(due_slots):
        row["state"] = "late"
    else:
        row["state"] = "works"
    return row


def landed(wf):
    """When the workflow file first reached main (git), so slots before it existed are not counted; None if unknown
    (no git checkout, as on the server)."""
    import subprocess
    try:
        out = subprocess.run(["git", "-C", ROOT, "log", "--diff-filter=A", "--format=%cI", "-1", "--",
                              f".github/workflows/{wf}"], capture_output=True, text=True, timeout=20).stdout.strip()
        return datetime.fromisoformat(out) if out else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


class GitHub:
    def __init__(self, repo, token):
        self.repo, self.token = repo, token

    def get(self, path):
        req = urllib.request.Request(f"https://api.github.com/repos/{self.repo}{path}", headers={
            "Accept": "application/vnd.github+json", "User-Agent": "kalpa-job-check",
            **({"Authorization": f"Bearer {self.token}"} if self.token else {})})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)

    def text(self, path):
        req = urllib.request.Request(f"https://api.github.com/repos/{self.repo}/contents/{path}?ref=main", headers={
            "Accept": "application/vnd.github.raw", "User-Agent": "kalpa-job-check",
            **({"Authorization": f"Bearer {self.token}"} if self.token else {})})
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read().decode("utf-8", "replace")

    def runs(self, wf, since):
        return runs_of(self, wf, since)


def runs_of(gh, wf, since):
    """Every run of workflow file wf created since `since` (pages of 100); gh needs only get(path)."""
    out, page = [], 1
    while True:
        d = gh.get(f"/actions/workflows/{wf}/runs?per_page=100&page={page}&created=%3E%3D{since:%Y-%m-%dT%H:%M:%SZ}")
        batch = d.get("workflow_runs", [])
        out += batch
        if len(batch) < 100 or page >= 10:
            return out
        page += 1


def check(gh, now, hours=48, crons=None, timer=due, states=None, born=landed):
    """{workflow: row} for every workflow with a schedule. states: {file: "active" | "disabled_manually" ...}."""
    start = now - timedelta(hours=hours)
    crons = workflow_crons(gh=gh) if crons is None else crons
    plan = planned(start, now, crons, timer)
    for wf in crons:
        plan.setdefault(wf, {"slots": [], "clocks": {"github-cron"}})
    if states is None:
        try:
            states = {w["path"].rsplit("/", 1)[-1]: w["state"] for w in gh.get("/actions/workflows?per_page=100")["workflows"]}
        except (urllib.error.URLError, OSError, ValueError, KeyError):
            states = {}
    rows = {}
    for wf, p in sorted(plan.items()):
        if states.get(wf, "active") != "active":
            rows[wf] = {"state": "switched off", "why": states[wf], "clocks": sorted(p["clocks"])}
            continue
        b = born(wf)
        slots = [s for s in p["slots"] if not b or s >= b]
        try:
            runs = runs_of(gh, wf, start - SLACK)
        except (urllib.error.URLError, OSError, ValueError) as e:
            rows[wf] = {"state": "not read", "why": type(e).__name__, "planned": len(slots), "clocks": sorted(p["clocks"])}
            continue
        rows[wf] = {**verdict(slots, runs, now), "clocks": sorted(p["clocks"])}
        if not slots:
            rows[wf]["state"] = "not due" if rows[wf]["state"] != "failing" else "failing"
    return rows


def markdown(rows, now, hours):
    order = {"silent": 0, "failing": 1, "late": 2, "not read": 3, "switched off": 4, "works": 5, "not due": 6}
    lines = [f"Scheduled jobs, last {hours} h to {now.astimezone(IST):%d %b %H:%M} IST (planned slots past their 60 min grace)", "",
             "| job | clock | verdict | on time / late / missed of planned | newest finished run |", "|---|---|---|---|---|"]
    for wf, r in sorted(rows.items(), key=lambda kv: (order.get(kv[1]["state"], 9), kv[0])):
        last = r.get("last") or {}
        when = ts(last["at"]).astimezone(IST).strftime("%d %b %H:%M IST") + f" {last['conclusion']}" if last else "none"
        lines.append(f"| {wf} | {', '.join(r.get('clocks', []))} | {r['state']} | {r.get('on_time', '-')} / {r.get('late', '-')} / {r.get('missed', '-')} of {r.get('planned', '-')} | {when} |")
    count = {}
    for r in rows.values():
        count[r["state"]] = count.get(r["state"], 0) + 1
    lines += ["", "Totals: " + ", ".join(f"{k} {v}" for k, v in sorted(count.items(), key=lambda kv: order.get(kv[0], 9)))]
    return "\n".join(lines)


def telegram_line(rows):
    """One short message for Akhil, or "" when every job ran (he hears only about misses)."""
    bad = {s: sorted(wf for wf, r in rows.items() if r["state"] == s) for s in ("silent", "failing", "late", "not read")}
    if not any(bad.values()):
        return ""
    parts = [f"{len(v)} {k}: {', '.join(w.replace('.yml', '') for w in v[:6])}{' and more' if len(v) > 6 else ''}"
             for k, v in bad.items() if v]
    return "Job check: " + "; ".join(parts) + ". Details with /jobs."


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--hours", type=int, default=48)
    ap.add_argument("--now")
    ap.add_argument("--md", action="store_true")
    ap.add_argument("--json")
    ap.add_argument("--telegram", action="store_true")
    a = ap.parse_args(argv)
    now = ts(a.now) if a.now else datetime.now(timezone.utc)
    gh = GitHub(os.environ.get("GITHUB_REPOSITORY", "Akhilkanigicharla/kalpa-labs"),
                os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"))
    rows = check(gh, now, a.hours)
    if a.json:
        json.dump({"at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "hours": a.hours, "jobs": rows}, open(a.json, "w"), indent=1, default=str)
    print(markdown(rows, now, a.hours) if a.md or not a.telegram else telegram_line(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
