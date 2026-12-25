#!/usr/bin/env python3
"""One day of the company's agents, in real numbers (25 Dec 2026, Akhil: every agent works until we earn; "Don't fake numbers").
Read from the task queues and the builder's queue as they stood in git at the end of that day; nothing is estimated.

  python3 00-hq/tools/day_record.py [2026-12-24] [--json out.json]     # a day in India time; default is yesterday

Finished = a build merged after its tests and a second model, or a draft the editor accepted. A draft that passed its checks but
still waits for a reader is counted apart: it helped nobody yet. No proof, not finished."""
import collections, datetime as dt, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "00-hq", "tools"), os.path.join(ROOT, "00-hq", "agents")]
import night_report as N  # noqa: E402


def day(text=None, now=None):
    d = dt.date.fromisoformat(text) if text else ((now or dt.datetime.now(N.IST)).astimezone(N.IST) - dt.timedelta(days=1)).date()
    start = dt.datetime(d.year, d.month, d.day, tzinfo=N.IST)
    return start, start + dt.timedelta(days=1)


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def snapshot(end):
    """(team tasks, builder items) on main at the end of the day."""
    ref = git("rev-list", "-1", f"--before={end.isoformat()}", "origin/main").strip()
    if not ref:
        raise SystemExit("This checkout has no history that far back (git fetch --unshallow).")
    try:
        items = json.loads(git("show", f"{ref}:00-hq/autoship/queue.json"))["items"]
    except subprocess.CalledProcessError:  # before 22 Dec 2026 there was no builder list
        items = []
    return N.queues(ref), items


def record(tasks, items, start, end, role_of):
    inside = lambda s: bool(N.when(s)) and start <= N.when(s) < end
    out = {k: [] for k in ("finished", "waits_for_a_reader", "thrown_out", "goes_again", "blocked")}
    agents = collections.Counter()
    for t in tasks.values():
        touched, read = inside(t.get("updated")), inside(t.get("reviewed"))
        if not (touched or read):
            continue
        agents[role_of(t)] += 1
        if t["status"] == "done" and t.get("review_note") and read:
            out["finished"].append(t["title"])
        elif t["status"] == "review" and touched:
            out["waits_for_a_reader"].append(t["title"])
        elif t["status"] == "rejected":
            out["thrown_out"].append(t["title"])
        elif t["status"] == "todo" and t.get("tries"):
            out["goes_again"].append(t["title"])
    merged, tried, _ = N.builder(items, start, end - dt.timedelta(microseconds=1))
    out["finished"] += [i["title"] for i in merged]
    out["blocked"] = [f"{i['title']}: {N.plain_reason(i.get('why_status'))}" for i in tried]
    for i in merged + tried:
        agents[i.get("role") or "free builder"] += 1
    agents.pop(None, None)
    return {"day": start.date().isoformat(), "worked_on": sum(map(len, out.values())), **out, "agents": dict(agents.most_common())}


def text(r):
    n = {k: len(r[k]) for k in ("finished", "waits_for_a_reader", "thrown_out", "goes_again", "blocked")}
    lines = [f"{r['day']}: {n['finished']} jobs finished with proof, out of {r['worked_on']} worked on by {len(r['agents'])} agents.",
             f"- Passed the checks, waits for a reader: {n['waits_for_a_reader']}", f"- Thrown out: {n['thrown_out']}",
             f"- Goes again: {n['goes_again']}", f"- Build tried, not finished: {n['blocked']}"]
    lines += [f"  - {b}" for b in r["blocked"][:10]]
    if r["finished"]:
        lines += ["", "Finished:"] + [f"- {t}" for t in r["finished"][:40]]
    return "\n".join(lines)


def main(argv):
    import runner

    def role_of(t):
        return t.get("role") or (runner.org_role(t) or {}).get("id") or t.get("owner")
    start, end = day(next((a for a in argv if a[:2] == "20"), None))
    r = record(*snapshot(end), start, end, role_of)
    print(text(r))
    if "--json" in argv:
        with open(argv[argv.index("--json") + 1], "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
