"""The company record, smallest useful form (25 Dec 2026, Akhil: "Company brain needs to know everything that happens or
happens or happening in the company"). Plain code reads each source itself, never an agent's summary, every 30 minutes,
and keeps one dated line per event on the server only (state dir, record/<IST date>.jsonl; the repo is public):
  {"at", "what", "where", "who", "result", "next", "source"}
Sources today: merges (GitHub pull requests), failed runs on main (GitHub Actions), missed jobs (the brain's own job
check), Akhil's decisions (his taps on the brain's cards, and his rules in config.json), open work (the open-work branch),
sales (00-hq/status/money.json, written from Razorpay by the CEO job). A source that brings nothing new shows as
"no news since <time>"; one that cannot be read shows as "not read" with why. A model only reads the record to answer
questions (answers.py live facts); it never writes it. Standard library only."""
import json, os, re
from datetime import timedelta, timezone

import private
from util import IST, iso, now_utc, parse_ts, redact

KEEP_DAYS = 30
PER_SOURCE = 10   # lines each kind of event may show, so a busy day of failed runs never pushes out sales or his decisions
MASK = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+|\+\d[\d ()-]{8,}\d|(?<![\d-])[6-9]\d{4}[ -]?\d{5}(?![\d-])")  # e-mails, phones (not dates or run ids)


class NotRead(Exception):
    """A source that was not read; the record says so instead of "nothing happened"."""


def path(brain, day):
    d = os.path.join(brain.st.dir, "record")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, f"{day}.jsonl")


def when(s):
    """A time from any source as UTC; a bare date or a time without a zone counts as UTC."""
    t = parse_ts(s if "T" in s else s + "T00:00:00Z") if s else None
    return t.replace(tzinfo=timezone.utc) if t and t.tzinfo is None else t


def clean(text, n):
    """Outside text as one plain line: keys, e-mail addresses and phone numbers masked, line breaks gone."""
    return private.mask(MASK.sub("[hidden]", redact(" ".join(str(text or "").split()))))[:n]


def line(at, what, where, who, result, source, nxt=""):
    return {"at": at, "what": clean(what, 240), "where": where, "who": clean(who, 60), "result": result, "next": clean(nxt, 200),
            "source": " ".join(str(source).split())[:80]}  # our own ids and dates, never masked


def merges(brain, since):
    out, rows = [], []
    for page in (1, 2, 3):  # 63 were merged in the 48 hours to 25 Dec 13:45 IST
        got = brain.gh.get(f"/repos/{brain.gh.r}/pulls?state=closed&sort=updated&direction=desc&per_page=100&page={page}")
        rows += got
        if len(got) < 100 or (got and got[-1].get("updated_at") and when(got[-1]["updated_at"]) < since):
            break
    for p in rows:
        if p.get("merged_at") and parse_ts(p["merged_at"]) > since:
            out.append(line(p["merged_at"], f"PR {p['number']} merged: {p['title']}", "GitHub", (p.get("user") or {}).get("login", ""),
                            "merged", f"PR {p['number']}"))
    return out


def failed_runs(brain, since):
    out = []
    d = brain.gh.get(f"/repos/{brain.gh.r}/actions/runs?branch=main&status=failure&per_page=50")
    for r in d.get("workflow_runs", []):
        ours = (r.get("head_repository") or {}).get("full_name") == brain.cfg["repo"] and r.get("event") != "pull_request"
        if ours and parse_ts(r["created_at"]) > since:  # never a fork's branch that is also called main
            label = ((brain.cfg.get("record") or {}).get("tests") or {}).get(os.path.basename(r.get("path") or ""))
            out.append(line(r["created_at"], (f"{label}: " if label else "") + f"{r.get('name') or r.get('path', '')} failed ({r.get('event')})", "GitHub Actions",
                            r.get("event", ""), "failure", f"run {r['id']}", "the brain's heal step re-runs safe jobs once"))
    return out


def missed_jobs(brain, since):
    files = sorted(f for f in os.listdir(brain.st.dir) if f.startswith("jobs-") and f.endswith(".json"))
    if not files:
        raise NotRead("no job check has run")
    with open(os.path.join(brain.st.dir, files[-1]), encoding="utf-8") as fh:
        d = json.load(fh)
    if when(d["at"]) < since + timedelta(hours=24):  # since is 48 hours back: older than a day
        raise NotRead(f"the newest job check is from {when(d['at']).astimezone(IST):%d %b %H:%M} IST")
    return [line(d["at"], f"{wf} {r['state']}: {r.get('on_time', 0)} of {r.get('planned', 0)} slots on time", "job check", "brain",
                 r["state"], f"{files[-1]}:{wf}") for wf, r in sorted(d["jobs"].items())
            if r["state"] in ("late", "silent", "failing", "not read")]


def decisions(brain, since):
    out = []
    result = {"done": "done", "approved": "running", "failed": "it failed", "stale": "nothing done: the change moved after the card"}
    for aid, a in brain.st.d.get("approvals", {}).items():
        if a.get("by") and a.get("at") and when(a["at"]) > since:  # he tapped Yes (the tap stamps who and when)
            out.append(line(a["at"], f"Akhil said Yes to {a['kind']} {a['target']}, result: {result.get(a['status'], a['status'])}",
                            "Telegram card", "Akhil", a["status"], f"card {aid}"))
        elif a.get("status") == "skipped":
            t = brain.st.d.get("skipped", {}).get(f"{a['kind']}:{a['target']}:{(a.get('sha') or '')[:12]}")
            if t and when(t) > since:
                out.append(line(t, f"Akhil said Skip to {a['kind']} {a['target']}", "Telegram card", "Akhil", "skipped", f"card {aid}"))
    for key, rule in (brain.cfg.get("company", {}).get("decisions") or {}).items():
        out.append(line("", f"his rule for {key}: {rule}", "config.json", "Akhil", "standing", f"rule {key}"))
    return out


def open_work(brain, since):
    """Open jobs on the open-work branch; only files whose sha changed are read again."""
    listing, out = brain.gh.get(f"/repos/{brain.gh.r}/contents?ref=open-work"), []
    names = {f["name"]: f.get("sha") for f in listing if f.get("name", "").endswith(".json") and f["name"] != "state.json"}
    cache, unread = brain.st.d.setdefault("record_work", {}), []
    for name, sha in names.items():
        if cache.get(name, {}).get("sha") != sha:
            try:
                item = json.loads(brain.gh.get(f"/repos/{brain.gh.r}/contents/{name}?ref=open-work", raw=True))
            except Exception:  # noqa: BLE001
                unread.append(name[:-5])
                continue
            cache[name] = {"sha": sha, "item": item if isinstance(item, dict) else {}}
    for name in [n for n in cache if n not in names]:
        cache.pop(name)
    for name in sorted(names):
        item = (cache.get(name) or {}).get("item") or {}
        if item.get("status", "open") == "open":
            out.append(line(item.get("touched", ""), f"open: {item.get('title', name[:-5])}", "open-work list",
                            f"waits for {item.get('waits', '?')}", "open", f"work {name[:-5]}", "; ".join(item.get("next") or [])))
        if item.get("touched") and when(item["touched"]) > since:  # each save is a step someone finished
            out.append({**line(item["touched"], f"step on {item.get('title', name[:-5])}: {(item.get('next') or ['?'])[0]}",
                               "open-work list", item.get("by", "a Claude session"), item.get("status", "open"),
                               f"work {name[:-5]} {item['touched']}"), "kind": "steps"})
    if unread:
        raise NotRead(f"{len(unread)} jobs could not be opened ({', '.join(unread[:3])})")
    return out


ACTION_TITLED = {"brain.yml", "n8n-oracle-deploy.yml"}  # their run title names the action (run-name)
ENDS = {"success": "finished", "failure": "failed", "timed_out": "timed out", "cancelled": "was cancelled",
        "startup_failure": "could not start", "action_required": "waits for a person"}


def runs(brain, since, which, kind):
    """Finished runs of the named workflows from our own repository, on any of its branches (the gold bot installs from
    its own branch), config "record": installs and deploys, or tests marked simulated or real. Pull request checks and
    other repositories are never counted, and only our own label is written, never a run's name. A workflow whose run
    title names its action counts only installs and updates (not a status look), and a run whose every job was skipped
    (no server set) is written as skipped. "finished" only means the job ran to its end, never that a strategy won."""
    out = []
    for wf, label in which.items():
        for r in brain.gh.get(f"/repos/{brain.gh.r}/actions/workflows/{wf}/runs?per_page=100").get("workflow_runs", []):
            ours = (r.get("head_repository") or {}).get("full_name") == brain.cfg["repo"]
            if not ours or r.get("event") == "pull_request" or r.get("status") != "completed" or r.get("conclusion") not in ENDS:
                continue
            title = str(r.get("display_title", ""))
            if wf in ACTION_TITLED and r.get("event") == "workflow_dispatch" and not re.search(r"\b(install|update)\b", title):
                continue  # a status look or a restart is not an install
            if parse_ts(r["created_at"]) <= since:
                continue
            end = ENDS[r["conclusion"]]
            if end == "finished" and kind == "deploy":  # the install job is called deploy; tests run first and pass alone
                jobs = brain.gh.get(f"/repos/{brain.gh.r}/actions/runs/{r['id']}/jobs?per_page=100").get("jobs") or []
                dep = [j for j in jobs if str(j.get("name", "")).startswith("deploy")] or jobs
                if dep and all(j.get("conclusion") == "skipped" for j in dep):
                    if r.get("event") != "workflow_dispatch":
                        continue  # a push whose install did not run is not an install at all
                    end = "skipped (no server set)"
            branch = r.get("head_branch") or ""
            where = f" from branch {branch}" if branch != "main" and re.fullmatch(r"[\w./-]{1,60}", branch) else ""
            what = f"{label}: {wf} {'ran to the end' if end == 'finished' else end}" if kind == "test" else f"{label} ({wf}){where} {end}"
            outcome = "success" if end == "finished" else "failure" if end in ("failed", "timed out", "could not start") else "other"
            out.append(line(r.get("updated_at") or r["created_at"], what, "GitHub Actions", r.get("event", ""), outcome, f"run {r['id']}"))
    return out


def deploys(brain, since):
    return runs(brain, since, (brain.cfg.get("record") or {}).get("deploys", {}), "deploy")


def tests(brain, since):
    return runs(brain, since, (brain.cfg.get("record") or {}).get("tests", {}), "test")


def waiting_now(brain):
    """What waits on Akhil right now: cards he has not answered that have not expired, and open jobs that wait for him."""
    out = [line(a.get("created") or "", f"waits for Akhil's tap: {a['kind']} {a['target']}", "Telegram card", "Akhil", "waiting", f"card {aid}")
           for aid, a in brain.st.d.get("approvals", {}).items()
           if a.get("status") == "waiting" and a.get("expires") and parse_ts(a["expires"]) > now_utc()]
    for name, v in (brain.st.d.get("record_work") or {}).items():
        item = v.get("item") or {}
        if item.get("status", "open") == "open" and item.get("waits") == "akhil":
            out.append(line(item.get("touched", ""), f"waits for Akhil: {item.get('title', name[:-5])}", "open-work list", "Akhil",
                            "waiting", f"work {name[:-5]}", "; ".join(item.get("next") or [])))
    return out


def waiting(brain, since):
    if (brain.st.d.get("record_sources") or {}).get("open work", {}).get("state") != "read":
        raise NotRead("the open-work list was not read")
    return waiting_now(brain)


def sales(brain, since):
    d = json.loads(brain.gh.file("00-hq/status/money.json"))
    if d.get("sales_ok") is not True:
        raise NotRead("Razorpay was not read by the CEO job")
    if when(d.get("date") or "") is None or when(d["date"]) < since:
        raise NotRead(f"the sales file was last written {d.get('date') or 'never'}")
    m = d.get("money") or {}
    return [line(d.get("date", ""), f"sales: {m.get('n7', 0)} in 7 days, {m.get('n30', 0)} in 30 days, refunds {m.get('refunds30', 0)}",
                 "Razorpay via money.json", "CEO job", "read", f"money.json {d.get('date', '')}")]


SOURCES = (("merges", merges), ("failed runs", failed_runs), ("missed jobs", missed_jobs), ("decisions", decisions),
           ("open work", open_work), ("installs and deploys", deploys), ("tests", tests), ("waiting on Akhil", waiting),
           ("sales", sales))
import feeds  # noqa: E402  1 Jan 2027: the brain is the hub (shared record, posts, wiki): feeds.py
SOURCES += feeds.SOURCES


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
                status[name] = {"state": f"not read ({e if isinstance(e, NotRead) else type(e).__name__})", "at": iso(now),
                                "news": status.get(name, {}).get("news")}
                done[name] = status[name]["state"]
                continue
            new = [r for r in rows if f"{name}|{r['source']}|{r['result']}|{r['what']}" not in seen]
            for r in new:
                seen[f"{name}|{r['source']}|{r['result']}|{r['what']}"] = iso(now)
                fh.write(json.dumps({"kind": name, **r, "written": iso(now)}, ensure_ascii=False) + "\n")
            last = status.get(name, {}).get("news")
            status[name] = {"state": "read", "at": iso(now), "news": iso(now) if new else last}
            done[name] = len(new)
    brain.st.d["record_last"] = iso(now)
    for k in [k for k, v in seen.items() if parse_ts(v) < now - timedelta(days=KEEP_DAYS)]:
        seen.pop(k)
    return done


def recent(brain, hours=48, now=None, limit=PER_SOURCE):
    """The record for the answering model and /record: per kind of event its newest lines (at most `limit`, with how many
    more), open work as it stands now (open until closed, however old), and a line for each source with no news or not
    read, or when the record itself has not been written for 12 hours."""
    now = now or now_utc()
    out = []
    for back in range(0, hours // 24 + 2):
        p = path(brain, (now - timedelta(days=back)).astimezone(IST).strftime("%Y-%m-%d"))
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                out += [json.loads(x) for x in fh if x.strip()]
    out = [r for r in out if r.get("kind") not in ("open work", "waiting on Akhil")
           and (not r.get("at") or when(r["at"]) > now - timedelta(hours=hours))]
    out += [{**r, "kind": "waiting on Akhil"} for r in waiting_now(brain)]  # as it stands now: a tapped card drops out at once
    for item in (v.get("item") or {} for v in (brain.st.d.get("record_work") or {}).values()):
        if item.get("status", "open") == "open":
            out.append({**line(item.get("touched", ""), f"open: {item.get('title', '?')}", "open-work list",
                               f"waits for {item.get('waits', '?')}", "open", "work"), "kind": "open work"})
    text, kinds, notes = [], {}, []
    for r in out:
        kinds.setdefault(r.get("kind", "other"), []).append(r)
    for kind, rows in sorted(kinds.items()):
        rows.sort(key=lambda r: when(r.get("at")) or now, reverse=True)
        text += [f"{when(r['at']).astimezone(IST):%d %b %H:%M} IST · {r['what']} ({r['where']})" if r.get("at")
                 else f"standing · {r['what']}" for r in rows[:limit]]
        if len(rows) > limit:
            text.append(f"{kind}: {len(rows) - limit} more not shown")
    for name, s in sorted((brain.st.d.get("record_sources") or {}).items()):
        if s["state"] != "read":
            notes.append(f"{name}: {s['state']}")
        elif not s.get("news") or parse_ts(s["news"]) < now - timedelta(hours=24):
            notes.append(f"{name}: no news since " + (f"{parse_ts(s['news']).astimezone(IST):%d %b %H:%M} IST" if s.get("news") else "the record began"))
    text = notes + feeds.standing(brain, now) + text  # not read first; then posts and facts as they stand now
    last = brain.st.d.get("record_last")
    if not last or parse_ts(last) <= now - timedelta(hours=12):
        text.insert(0, "The record has not been written " + (f"since {parse_ts(last).astimezone(IST):%d %b %H:%M} IST" if last else "yet")
                    + ", so every source counts as not read since then.")
    return text
