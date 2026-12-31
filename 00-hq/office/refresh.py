#!/usr/bin/env python3
"""Fresh numbers for the private office page, every 2 hours, with no Claude (25 Dec 2026).

  bash 00-hq/tools/ceo_room_refresh.sh OUT        # the CEO Room's own files, as before
  python3 00-hq/office/refresh.py OUT [--dry-run] # adds roadmap, agents, workers and the five numbers, then sends all to D1

Facts only, from the repo's files and GitHub's run list. It writes named rows in the office_ tables and never deletes one; the private
targets (dataset `book`) and Akhil's own quest marks are not on its list, so a mistake here can't touch them. This repo is public:
nothing private is read or printed. Needs CLOUDFLARE_D1_TOKEN and CLOUDFLARE_ACCOUNT_ID."""
import csv, datetime as dt, json, os, subprocess, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "00-hq/tools"), str(ROOT / "00-hq/agents"), str(ROOT / "00-hq/office")]
import company_map as cmap  # noqa: E402
import facts  # noqa: E402
import night_report  # noqa: E402
import roadmap_json  # noqa: E402

DB = "c09719da-a1b5-49bb-abda-f2f1117cf34f"  # kalpa-live
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
BLOB = "https://github.com/Akhilkanigicharla/kalpa-labs/blob/main/"
FILES = {n: n for n in ("company", "kl_tasks", "kl_queue", "agents", "n8n_workflows", "n8n_runs", "roster", "live_agents", "live_runs", "live_meta")} | {"or_usage": "model_usage"}
SETS = {*FILES, "roadmap", "registry", "workers", "agents_now", "numbers", "steps", "shops"}
WORLDS = {"hq", "b1", "b2", "b3", "b4", "b5", "b6", "b7", "b8"}


def load(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def finished(t):
    """A job someone else checked and accepted. A legal check whose own draft was thrown out helped nobody, so it doesn't count."""
    return t.get("status") == "done" and bool(t.get("output")) and not str(t.get("review_note", "")).startswith("its draft was closed")


def jobs(tasks, builder, org):
    """Every job with the id of the agent it belongs to: team jobs from the task files, code jobs from the builder's list."""
    alias = {a.lower(): r["id"] for r in org["roles"] for a in r.get("aliases", [])}
    out = []
    for t in tasks:
        role = t.get("role") or alias.get(str(t.get("owner", "")).lower())
        out.append(dict(role=role, title=t.get("title", ""), at=t.get("reviewed") or t.get("updated") or t.get("created") or "", 
                        done=finished(t), back=t.get("status") == "rejected", open=t.get("status") in ("todo", "doing", "review"), url=BLOB + t["output"] if t.get("output") else ""))
    for i in builder:
        ok = i.get("status") == "merged"
        out.append(dict(role=i.get("role"), title=i.get("title", ""), at=i.get("merged_at") or i.get("updated") or i.get("at") or "", done=ok, back=False, open=not ok and i.get("status") in ("ready", "building", "queued"),
                        url=f"https://github.com/Akhilkanigicharla/kalpa-labs/pull/{i['pr']}" if i.get("pr") else ""))
    return [dict(j, when=night_report.when(j["at"])) for j in out]


def open_work(root=ROOT):
    """The jobs nobody has taken yet (branch open-work, one file each); empty when the branch isn't fetched."""
    def git(*a):
        return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True)
    out = []
    for name in git("ls-tree", "-r", "--name-only", "origin/open-work").stdout.split():
        try:
            w = json.loads(git("show", f"origin/open-work:{name}").stdout)
        except ValueError:
            continue
        if isinstance(w, dict) and w.get("status") == "open" and (w.get("spec") or {}).get("role"):
            out.append(dict(role=w["spec"]["role"], title=w.get("title", "")))
    return out


def agents_now(all_jobs, waiting, org):
    rows = []
    for r in org["roles"]:
        mine = [j for j in all_jobs if j["role"] == r["id"]]
        done = max((j for j in mine if j["done"] and j["when"]), key=lambda j: j["when"], default=None)
        nxt = next((j["title"] for j in mine if j["open"]), None) or next((w["title"] for w in waiting if w["role"] == r["id"]), "")
        rows.append(dict(id=r["id"], last=dict(title=done["title"][:140], at=done["when"].isoformat(), url=done["url"]) if done else None, next=nxt[:140]))
    return rows


def numbers(root, all_jobs, now):
    money, score = load(root / "00-hq/status/money.json", {}), load(root / "00-hq/status/scorecard.json", {"days": []})
    with open(root / "00-hq/revenue/received.csv", encoding="utf-8") as f:
        total = sum(float(r["amount_inr"] or 0) for r in csv.DictReader(f))
    week, ok = now - dt.timedelta(days=7), money.get("sales_ok")
    visits = [d["visits"]["count"] for d in score.get("days", [])[-7:] if (d.get("visits") or {}).get("ok") and "count" in d["visits"]]
    row = lambda metric, value: dict(metric=metric, value=value)
    return [row("received", total), row("received_week", (money["money"]["d7"] or {}).get("INR", 0) if ok else None), row("payments_week", money["money"]["n7"] if ok else None),
            row("visitors_week", sum(visits) if visits else None), row("finished_week", sum(1 for j in all_jobs if j["done"] and j["when"] and j["when"] > week))]


def workers(root, wf, last):
    """The company's own timed jobs, from the health check's list; each with its last real run."""
    ids = {os.path.basename(w["path"]): str(w["id"]) for w in wf.get("workflows", [])}
    rows, seen = [], set()
    for w in load(root / "00-hq/status/health-checks.json", {}).get("worlds", []):
        for c in w.get("checks", []):
            if c.get("type") != "workflow" or c["file"] in seen:
                continue
            seen.add(c["file"])
            run = last.get(ids.get(c["file"], "")) or {}
            end = run.get("conclusion") or run.get("status")
            rows.append(dict(name=c["label"][:1].upper() + c["label"][1:], job=f"Part of {w['name']}. You are told on Telegram if it stops.", every=f"at least every {c['max_hours']} hours",
                             last_status={"success": "SUCCEEDED", None: "NOT_RUN_YET"}.get(end, "SUCCEEDED" if end in ("queued", "in_progress", "skipped") else "FAILED"),
                             last_fired_at=run.get("run_started_at", ""), last_session={"success": "finished well", None: "no run yet", "in_progress": "running now", "queued": "about to start"}.get(end, str(end))))
    return rows


def report(all_jobs, org, day):
    """The Team board's post for one day in India time: what was finished and what was sent back."""
    name = {r["id"]: r["name"] for r in org["roles"]}
    on = [j for j in all_jobs if j["when"] and j["when"].astimezone(IST).date() == day]
    good, back = [j for j in on if j["done"]], [j for j in on if j["back"]]
    if not on:
        return None
    log = [dict(agent=name.get(j["role"], "Free builder"), unit="", did=j["title"][:160], status="done") for j in sorted(good, key=lambda j: j["when"], reverse=True)[:12]]
    plural = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"
    return dict(agent_log=log, handoffs=[], ceo_note=f"{plural(len(good), 'job')} finished and checked, {plural(len(back), 'job')} sent back.")


def forge(road, old):
    """Everything the agents built or still have to build. The plain names Akhil already saw (builds.json) stay; new work takes its roadmap name."""
    world = lambda w: u if (u := w.lower().split("+")[0].split("/")[0]) in WORLDS else "hq"
    out = {i: dict(b) for i, b in old.items()}
    for r in road:
        if r["queue"] == "Agents" or r["id"] in out:
            b = out.setdefault(r["id"], dict(u=world(r["world"]), t=facts.tidy(r["title"])))
            if r["status"] == "done":
                b |= dict(done=True, at=b.get("at") or r["done_on"] or None)
    return [dict(id=i, body=dict(b, done=bool(b.get("done")))) for i, b in out.items()]


def quiet(f, *a):
    """A check that can't run leaves the page's last good copy in place, and says so in the log."""
    try:
        return f(*a)
    except Exception as e:  # noqa: BLE001
        print(f"::warning::{f.__name__} not read: {type(e).__name__}: {str(e)[:160]}")


def collect(out, root=ROOT, now=None, waiting=None, shops=False):
    now, out = now or dt.datetime.now(dt.timezone.utc), Path(out)
    org = load(root / "00-hq/agents/org/roles.json")
    alljobs = jobs(cmap.tasks(), load(root / "00-hq/autoship/queue.json", {}).get("items", []), org)
    sets = {k: load(out / f"{f}.json") for k, f in FILES.items()}
    sets["kl_tasks"] = [dict(t, output_summary=t["output_summary"][:200]) for t in sets.get("kl_tasks") or []][:1200]
    road = roadmap_json.parse((root / "00-hq/ROADMAP.md").read_text(encoding="utf-8"))
    sets |= dict(roadmap=road, registry=load(out / "registry.json"), workers=workers(root, load(out / "wf.json", {}), load(out / "last.json", {})),
                 agents_now=agents_now(alljobs, open_work(root) if waiting is None else waiting, org), numbers=numbers(root, alljobs, now),
                 steps=quiet(facts.steps, road), shops=quiet(facts.shops) if shops else None)
    builds = forge(road, load(root / "00-hq/office/builds.json", {}))
    today = now.astimezone(IST).date()
    reports = [dict(id=str(d), body=b) for d in (today - dt.timedelta(days=n) for n in range(14)) if (b := report(alljobs, org, d))]
    roles = load(root / "00-hq/status/company-map.json")
    return {k: v for k, v in sets.items() if v}, dict(builds=builds, reports=reports, map=[dict(id="today", body=roles)] if roles else [],
                                                         launch=[dict(id="readiness", body=board)] if (board := quiet(facts.readiness)) else [])


def calls(sets, docs, at):
    """(sql, params) for each write: whole datasets by name, and game rows that are new or not finished yet."""
    out = [("INSERT INTO office_datasets(id,at,body) VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET at=excluded.at,body=excluded.body", [k, at, json.dumps(v, ensure_ascii=False, separators=(",", ":"))])
           for k, v in sets.items() if k in SETS]
    for coll, keep in (("builds", " WHERE json_extract(office_docs.body,'$.done') IS NOT 1"), ("reports", ""), ("map", ""), ("launch", "")):
        if docs.get(coll):
            out.append((f"INSERT INTO office_docs(coll,id,body,at) SELECT '{coll}',json_extract(value,'$.id'),json_extract(value,'$.body'),? FROM json_each(?) WHERE true "
                        f"ON CONFLICT(coll,id) DO UPDATE SET body=excluded.body,at=excluded.at{keep}", [at, json.dumps(docs[coll], ensure_ascii=False)]))
    return out


def send(sql, params, env=os.environ):
    req = urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{env['CLOUDFLARE_ACCOUNT_ID'].strip()}/d1/database/{DB}/query", method="POST",
                                 data=json.dumps(dict(sql=sql, params=params)).encode(), headers={"Authorization": f"Bearer {env['CLOUDFLARE_D1_TOKEN'].strip()}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        res = json.load(r)
    return bool(res.get("success")) and (res["result"][0].get("results") or True)


def main(argv, env=os.environ, send=send):
    now = dt.datetime.now(dt.timezone.utc)
    sets, docs = collect(argv[0], now=now, shops="--shops" in argv or now.hour < 6)   # pay pages: the first runs of the day, or by hand
    print("ready:", ", ".join(f"{k} {len(v)}" for k, v in sorted(sets.items())), "| builds", len(docs["builds"]), "| reports", len(docs["reports"]))
    lost = SETS - set(sets) - {"shops"}
    if lost:
        print("::warning::nothing to send for", ", ".join(sorted(lost)), "(the page keeps the last good copy)")
    if "--dry-run" in argv:
        return 0
    if not (env.get("CLOUDFLARE_D1_TOKEN") and env.get("CLOUDFLARE_ACCOUNT_ID")):
        print("::error::CLOUDFLARE_D1_TOKEN or CLOUDFLARE_ACCOUNT_ID isn't set, so the office page stays as it was")
        return 1
    if not send("SELECT COUNT(*) AS n FROM sqlite_master WHERE name='office_datasets'", [], env)[0]["n"]:
        print("The office page isn't up yet, so there is nowhere to send these. Nothing was changed.")
        return 0
    bad = [p[0] for sql, p in calls(sets, docs, now.isoformat()) if not send(sql, p, env)]
    print("sent" if not bad else f"::error::not saved: {len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
