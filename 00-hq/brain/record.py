"""The company record, smallest useful form (25 Dec 2026, Akhil: "Company brain needs to know everything that happens or
happens or happening in the company"). Plain code reads each source itself, never an agent's summary, every 30 minutes,
and keeps one dated line per event on the server only (state dir, record/<IST date>.jsonl; the repo is public):
  {"at", "what", "where", "who", "result", "next", "source"}
Sources today: merges (GitHub pull requests), failed runs on main (GitHub Actions), missed jobs (the brain's own job
check), Akhil's decisions (his taps on the brain's cards, and his rules in config.json), open work (the open-work branch),
sales (00-hq/status/money.json, written from Razorpay by the CEO job). A source that brings nothing new shows as
"no news since <time>"; one that cannot be read shows as "not read" with why. A model only reads the record to answer
questions (answers.py live facts); it never writes it. Standard library only."""
import json, os
from datetime import timedelta, timezone

from util import IST, iso, now_utc, parse_ts

KEEP_DAYS = 30


def path(brain, day):
    d = os.path.join(brain.st.dir, "record")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, f"{day}.jsonl")


def when(s):
    """A time from any source as UTC; a bare date or a time without a zone counts as UTC."""
    t = parse_ts(s if "T" in s else s + "T00:00:00Z") if s else None
    return t.replace(tzinfo=timezone.utc) if t and t.tzinfo is None else t


def line(at, what, where, who, result, source, nxt=""):
    return {"at": at, "what": what[:240], "where": where, "who": who, "result": result, "next": nxt[:200], "source": source}


def merges(brain, since):
    out = []
    for p in brain.gh.get(f"/repos/{brain.gh.r}/pulls?state=closed&sort=updated&direction=desc&per_page=50"):
        if p.get("merged_at") and parse_ts(p["merged_at"]) > since:
            out.append(line(p["merged_at"], f"PR {p['number']} merged: {p['title']}", "GitHub", (p.get("user") or {}).get("login", ""),
                            "merged", f"PR {p['number']}"))
    return out


def failed_runs(brain, since):
    out = []
    d = brain.gh.get(f"/repos/{brain.gh.r}/actions/runs?branch=main&status=failure&per_page=50")
    for r in d.get("workflow_runs", []):
        if parse_ts(r["created_at"]) > since:
            out.append(line(r["created_at"], f"{r.get('name') or r.get('path', '')} failed ({r.get('event')})", "GitHub Actions",
                            r.get("event", ""), "failure", f"run {r['id']}", "the brain's heal step re-runs safe jobs once"))
    return out


def missed_jobs(brain, since):
    files = sorted(f for f in os.listdir(brain.st.dir) if f.startswith("jobs-") and f.endswith(".json"))
    if not files:
        return []
    with open(os.path.join(brain.st.dir, files[-1]), encoding="utf-8") as fh:
        d = json.load(fh)
    return [line(d["at"], f"{wf} {r['state']}: {r.get('on_time', 0)} of {r.get('planned', 0)} slots on time", "job check", "brain",
                 r["state"], f"{files[-1]}:{wf}") for wf, r in sorted(d["jobs"].items()) if r["state"] in ("late", "silent", "failing")
            and parse_ts(d["at"]) > since]


def decisions(brain, since):
    out = []
    for aid, a in brain.st.d.get("approvals", {}).items():
        if a.get("status") in ("approved", "done", "failed", "stale", "skipped") and a.get("at") and parse_ts(a["at"]) > since:
            said = "Skip" if a["status"] == "skipped" else "Yes"
            out.append(line(a["at"], f"Akhil said {said} to {a['kind']} {a['target']}", "Telegram card", "Akhil", a["status"], f"card {aid}"))
    for key, rule in (brain.cfg.get("company", {}).get("decisions") or {}).items():
        out.append(line("", f"his rule for {key}: {rule}", "config.json", "Akhil", "standing", f"rule {key}"))
    return out


def open_work(brain, since):
    """Open jobs on the open-work branch; only files whose sha changed are read again."""
    listing, out = brain.gh.get(f"/repos/{brain.gh.r}/contents?ref=open-work"), []
    names = {f["name"]: f.get("sha") for f in listing if f.get("name", "").endswith(".json") and f["name"] != "state.json"}
    cache = brain.st.d.setdefault("record_work", {})
    for name, sha in names.items():
        if cache.get(name, {}).get("sha") != sha:
            try:
                item = json.loads(brain.gh.get(f"/repos/{brain.gh.r}/contents/{name}?ref=open-work", raw=True))
            except Exception:  # noqa: BLE001
                continue
            cache[name] = {"sha": sha, "item": item if isinstance(item, dict) else {}}
    for name in [n for n in cache if n not in names]:
        cache.pop(name)
    for name in sorted(names):
        item = (cache.get(name) or {}).get("item") or {}
        if item.get("status", "open") == "open":
            out.append(line(item.get("touched", ""), f"open: {item.get('title', name[:-5])}", "open-work list",
                            f"waits for {item.get('waits', '?')}", "open", f"work {name[:-5]}", "; ".join(item.get("next") or [])))
    return out


def sales(brain, since):
    d = json.loads(brain.gh.file("00-hq/status/money.json"))
    m = d.get("money") or {}
    return [line(d.get("date", ""), f"sales: {m.get('n7', 0)} in 7 days, {m.get('n30', 0)} in 30 days, refunds {m.get('refunds30', 0)}",
                 "Razorpay via money.json", "CEO job", "read", f"money.json {d.get('date', '')}")]


SOURCES = (("merges", merges), ("failed runs", failed_runs), ("missed jobs", missed_jobs), ("decisions", decisions),
           ("open work", open_work), ("sales", sales))


def collect(brain, now=None):
    """Read every source, add the lines not seen before, note each source's state. Returns {source: new lines or why}."""
    now = now or now_utc()
    since, day = now - timedelta(hours=48), now.astimezone(IST).strftime("%Y-%m-%d")
    seen = brain.st.d.setdefault("record_seen", {})
    status = brain.st.d.setdefault("record_sources", {})
    done = {}
    with open(path(brain, day), "a", encoding="utf-8") as fh:
        for name, fn in SOURCES:
            try:
                rows = fn(brain, since)
            except Exception as e:  # noqa: BLE001  one source down never stops the others
                status[name] = {"state": f"not read ({type(e).__name__})", "at": iso(now)}
                done[name] = status[name]["state"]
                continue
            new = [r for r in rows if f"{name}|{r['source']}|{r['result']}|{r['what']}" not in seen]
            for r in new:
                seen[f"{name}|{r['source']}|{r['result']}|{r['what']}"] = iso(now)
                fh.write(json.dumps({**r, "kind": name, "written": iso(now)}, ensure_ascii=False) + "\n")
            last = status.get(name, {}).get("news")
            status[name] = {"state": "read", "at": iso(now), "news": iso(now) if new else last}
            done[name] = len(new)
    for k in [k for k, v in seen.items() if parse_ts(v) < now - timedelta(days=KEEP_DAYS)]:
        seen.pop(k)
    return done


def recent(brain, hours=48, now=None, limit=60):
    """The record's last lines, newest first, plus a line per source that has no news or was not read."""
    now = now or now_utc()
    out = []
    for back in range(0, hours // 24 + 2):
        p = path(brain, (now - timedelta(days=back)).astimezone(IST).strftime("%Y-%m-%d"))
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                out += [json.loads(x) for x in fh if x.strip()]
    out = [r for r in out if not r.get("at") or when(r["at"]) > now - timedelta(hours=hours)]
    out.sort(key=lambda r: when(r.get("at")) or now, reverse=True)
    text = [f"{when(r['at']).astimezone(IST):%d %b %H:%M} IST" + f" · {r['what']} ({r['where']})" if r.get("at")
            else f"standing · {r['what']}" for r in out[:limit]]
    for name, s in sorted((brain.st.d.get("record_sources") or {}).items()):
        if s["state"] != "read":
            text.append(f"{name}: {s['state']}")
        elif not s.get("news") or parse_ts(s["news"]) < now - timedelta(hours=24):
            text.append(f"{name}: no news since " + (f"{parse_ts(s['news']).astimezone(IST):%d %b %H:%M} IST" if s.get("news") else "the record began"))
    return text
