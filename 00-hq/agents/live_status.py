"""Live agent rooms for the CEO Room (Cloudflare D1 `kalpa-live`).

Builds one row per robot (worker agents from the world queues, Vigil, the Claude builder)
and one per GitHub Actions machine, then prints SQL that replaces the D1 tables.

  python3 00-hq/agents/live_status.py --sql   > /tmp/live.sql   # refresh D1 with this
  python3 00-hq/agents/live_status.py --json                    # inspect
  python3 00-hq/agents/live_status.py --roster-sql > /tmp/roster.sql  # every registry agent (after registry.js changes)

GitHub runs come from the public API (repo is public; GITHUB_TOKEN used if set).
No secrets are read or printed.
"""
import datetime as dt, glob, json, os, re, subprocess, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = "Akhilkanigicharla/kalpa-labs"
ROOMS = ["hq", "b1", "b2", "b3", "b4", "b5", "b6", "b7"]
STATE = {"todo": "queued", "doing": "working", "review": "needs review",
         "done": "done", "rejected": "redo", "replaced": "done"}
# Which room each GitHub workflow belongs to (default hq).
WF_ROOM = [(r"telugu|voice|botbhai|whatsapp", "b1"), (r"jobcard|b2", "b2"), (r"kit", "b3"),
           (r"lifeboat|tab", "b4"), (r"deal|b5", "b5"), (r"ledger|finops|b6", "b6"),
           (r"backtest|trading|b7", "b7")]
WORKING_MIN = 30  # a log entry newer than this means the Claude builder is working now


def now():
    return dt.datetime.now(dt.timezone.utc)


def iso(t):
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_tasks(root=ROOT):
    out = {}
    for f in sorted(glob.glob(str(root / "00-hq/tasks/*.json"))):
        d = json.load(open(f))
        out[Path(f).stem] = d if isinstance(d, list) else d.get("tasks", [])
    return out


def worker_rows(tasks, agents_running=False):
    """One robot per (room, owner): its newest job decides its state."""
    rows = {}
    for room, items in tasks.items():
        for t in items:
            owner = t.get("owner") or "Agent"
            key = f"{room}:{owner.lower()}"
            when = t.get("updated") or t.get("created") or ""
            old = rows.get(key)
            # an open job (todo/doing) beats a finished one; otherwise the newest wins
            open_ = t.get("status") in ("todo", "doing")
            if old and (old["_open"] and not open_ or (old["_open"] == open_ and old["updated_at"] >= when)):
                continue
            state = STATE.get(t.get("status"), t.get("status") or "idle")
            if agents_running and t.get("status") == "todo":
                state = "working"
            rows[key] = {"id": key, "name": owner, "room": room, "team": "free-model agent",
                         "runs_as": "free models (GitHub Actions)", "state": state,
                         "task": (t.get("title") or "")[:140], "detail": t.get("id", ""),
                         "updated_at": when, "_open": open_}
    for r in rows.values():
        r.pop("_open")
    return sorted(rows.values(), key=lambda r: (ROOMS.index(r["room"]) if r["room"] in ROOMS else 99, r["name"]))


def claude_row(root=ROOT, t=None):
    t = t or now()
    logs = sorted(glob.glob(str(root / "00-hq/log/20*.md")))
    task, when = "No session logged yet", ""
    if logs:
        text = open(logs[-1], encoding="utf-8").read()
        heads = re.findall(r"^## (\d{1,2}:\d{2})\s*(.*)$", text, re.M)
        day = Path(logs[-1]).stem
        if heads:
            hh, title = heads[-1]
            task = re.sub(r"[*`]", "", title).strip()[:140] or "Build session"
            local = dt.datetime.strptime(f"{day} {hh}", "%Y-%m-%d %H:%M").replace(
                tzinfo=dt.timezone(dt.timedelta(hours=5, minutes=30)))
            when = iso(local)
    fresh = bool(when) and (t - dt.datetime.fromisoformat(when.replace("Z", "+00:00"))).total_seconds() < WORKING_MIN * 60
    return {"id": "hq:claude", "name": "Claude (builder)", "room": "hq", "team": "build", "runs_as": "Claude cloud session",
            "state": "working" if fresh else "idle", "task": task, "detail": "00-hq/log", "updated_at": when}


def vigil_row(tasks):
    checked = [t for items in tasks.values() for t in items if t.get("status") in ("review", "rejected", "done")]
    last = max((t.get("updated") or "" for t in checked), default="")
    return {"id": "hq:vigil-check", "name": "Vigil", "room": "hq", "team": "quality check", "runs_as": "free models (GitHub Actions)",
            "state": "idle", "task": f"Checked {len(checked)} drafts against Kalpa rules", "detail": "runner.py",
            "updated_at": last}


def wf_room(name):
    for pat, room in WF_ROOM:
        if re.search(pat, name or "", re.I):
            return room
    return "hq"


def fetch_runs(n=30):
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/actions/runs?per_page={n}",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "kalpa-live"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", f"Bearer {tok}")
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r).get("workflow_runs", [])


def run_rows(runs):
    """Latest run per workflow = one machine."""
    seen, out = set(), []
    for r in runs:
        name = r.get("name") or "workflow"
        key = str(r.get("workflow_id") or name)  # the table's key: one workflow can show under two names (18 Dec 2026)
        if key in seen:
            continue
        seen.add(key)
        out.append({"id": key, "workflow": name, "room": wf_room(name),
                    "status": r.get("status") or "", "conclusion": r.get("conclusion") or "",
                    "started_at": r.get("run_started_at") or r.get("created_at") or "",
                    "url": r.get("html_url") or ""})
    return out


def roles_on_paper(root=ROOT):
    try:
        out = subprocess.run(["node", "-e", "const r=require('./00-hq/agents/registry.js');const c={};"
                              "r.AGENTS.forEach(a=>c[a.unit]=(c[a.unit]||0)+1);console.log(JSON.stringify(c))"],
                             cwd=root, capture_output=True, text=True, timeout=20)
        return json.loads(out.stdout)
    except Exception:
        return {}


# Every agent in the registry gets a robot (A202). The roster changes only when registry.js changes, so it lives in its
# own D1 table (agents_roster) and the 2-hourly refresh stays small. The dashboard shows live robots first, then the rest.
ROSTER_STATE = {"code": "ready", "n8n": "ready", "claude": "on call", "human": "needs you", "planned": "planned"}


def registry_agents(root=ROOT):
    out = subprocess.run(["node", "-e", "const r=require('./00-hq/agents/registry.js');"
                          "console.log(JSON.stringify(r.AGENTS.map(a=>({id:a.id,name:a.name,unit:a.unit,team:a.team,runs_as:a.runs_as,mission:a.mission}))))"],
                         cwd=root, capture_output=True, text=True, timeout=30, check=True)
    return json.loads(out.stdout)


def roster_rows(agents, t=None):
    """Compact rows (id, name, room, team, state, task): runs_as text and the 'roster:' id prefix are added by the
    dashboard's SQL, so the one-off load stays small."""
    rows = []
    for a in agents:
        mission = " ".join(str(a.get("mission") or "").split())
        rows.append({"id": a["id"], "name": a["name"], "room": a.get("unit") or "hq", "team": a.get("team") or "",
                     "state": ROSTER_STATE.get(a.get("runs_as") or "planned", "planned"),
                     "task": mission if len(mission) <= 90 else mission[:87].rstrip() + "..."})
    return rows


ROSTER_COLS = ("id", "name", "room", "team", "state", "task")


def roster_sql(rows, create=True):
    vals = ",\n".join("(" + ",".join(q(r[c]) for c in ROSTER_COLS) + ")" for r in rows)
    head = ("DROP TABLE IF EXISTS agents_roster;\nCREATE TABLE agents_roster (id TEXT PRIMARY KEY, name TEXT, room TEXT, "
            "team TEXT, state TEXT, task TEXT);\n") if create else ""
    return head + (f"INSERT INTO agents_roster VALUES\n{vals};" if rows else "")


# The dashboard's live_agents query: live robots first, then every registry agent that has no live robot.
DASHBOARD_SQL = ("SELECT id, name, room, team, runs_as, state, task, detail, updated_at FROM agents_live UNION ALL "
                 "SELECT 'roster:'||id, name, room, team, CASE state WHEN 'ready' THEN 'runs by itself (program or n8n)' "
                 "WHEN 'on call' THEN 'Claude, on schedule or when asked' WHEN 'needs you' THEN 'needs Akhil (Claude prepares it)' "
                 "ELSE 'designed, not built yet' END, state, task, id, '' FROM agents_roster "
                 "WHERE lower(name) NOT IN (SELECT lower(name) FROM agents_live) ORDER BY room, name")


def q(v):
    return "NULL" if v is None else "'" + str(v).replace("'", "''") + "'"


COMPANY_COLS = ("sort", "world", "name", "live", "money_path", "checked", "revenue_inr", "jobs_week", "passed_week", "redo_week",
                "waiting", "last_job", "agent_open", "blocked", "your_steps", "your_next")


def company_rows(root=ROOT, t=None):
    """'Company right now' rows (00-hq/tools/company_status.py), refreshed with the robot rooms (11 Dec 2026)."""
    try:
        sys.path.insert(0, str(root / "00-hq/tools"))
        import company_status, roadmap_json  # noqa: E401
        road = roadmap_json.parse(open(root / "00-hq/ROADMAP.md", encoding="utf-8").read())
        return [dict(r, sort=i) for i, r in enumerate(company_status.build(str(root), road, t or now()))]
    except Exception as e:  # never lose the robots because the company card failed
        print(f"company rows unavailable: {type(e).__name__} {e}", file=sys.stderr)
        return []


def to_sql(agents, runs, meta, company=None):
    """One DELETE + one multi-row INSERT per table (short D1 replies)."""
    def ins(table, rows, cols):
        if not rows:
            return []
        vals = ",\n".join("(" + ",".join(q(r[c]) for c in cols) + ")" for r in rows)
        return [f"INSERT INTO {table} VALUES\n{vals};"]
    s = ["DELETE FROM agents_live;", "DELETE FROM runs_live;", "DELETE FROM live_meta;"]
    s += ins("agents_live", agents, ("id", "name", "room", "team", "runs_as", "state", "task", "detail", "updated_at"))
    s += ins("runs_live", runs, ("id", "workflow", "room", "status", "conclusion", "started_at", "url"))
    s += ins("live_meta", [{"k": k, "v": v} for k, v in meta.items()], ("k", "v"))
    if company:
        s += ["CREATE TABLE IF NOT EXISTS company_live (sort INTEGER, world TEXT PRIMARY KEY, name TEXT, live TEXT, money_path TEXT, "
              "checked TEXT, revenue_inr INTEGER, jobs_week INTEGER, passed_week INTEGER, redo_week INTEGER, waiting INTEGER, "
              "last_job TEXT, agent_open INTEGER, blocked INTEGER, your_steps INTEGER, your_next TEXT);", "DELETE FROM company_live;"]
        s += ins("company_live", company, COMPANY_COLS)
    return "\n".join(s)


RUNS_AS = {"ready": "runs by itself (program or n8n)", "on call": "Claude, on schedule or when asked",
           "needs you": "needs Akhil (Claude prepares it)", "planned": "designed, not built yet"}


def files(agents, runs, meta, roster, out):
    """Same rows as DASHBOARD_SQL gives, written in the D1 answer shape [{"results": rows}] so the page's loader is unchanged."""
    live = {a["name"].lower() for a in agents}
    rows = [{k: a.get(k) for k in ("id", "name", "room", "team", "runs_as", "state", "task", "detail", "updated_at")} for a in agents]
    rows += [{"id": "roster:" + r["id"], "name": r["name"], "room": r["room"], "team": r["team"], "runs_as": RUNS_AS.get(r["state"], RUNS_AS["planned"]),
              "state": r["state"], "task": r["task"], "detail": r["id"], "updated_at": ""} for r in roster if r["name"].lower() not in live]
    rows.sort(key=lambda r: (str(r["room"]), str(r["name"])))
    sets = {"live_agents": rows, "live_runs": runs, "live_meta": [{"k": k, "v": v} for k, v in meta.items()]}
    for name, data in sets.items():
        json.dump([{"results": data}], open(os.path.join(out, name + ".json"), "w", encoding="utf-8"))
    return {k: len(v) for k, v in sets.items()}


def build(root=ROOT, runs=None, t=None):
    tasks = load_tasks(root)
    runs = run_rows(runs or [])
    agents_running = any(r["status"] in ("in_progress", "queued") and re.search(r"agent", r["workflow"], re.I) for r in runs)
    agents = worker_rows(tasks, agents_running) + [vigil_row(tasks), claude_row(root, t)]
    meta = {"refreshed_at": iso(t or now())}
    for room, n in roles_on_paper(root).items():
        meta[f"roles_{room}"] = n
    return agents, runs, meta


def main(argv):
    if "--roster-sql" in argv:  # one-off, after registry.js changes
        print(roster_sql(roster_rows(registry_agents())))
        return
    try:
        raw = fetch_runs()
    except Exception as e:  # keep the robots even if GitHub is unreachable
        print(f"github runs unavailable: {type(e).__name__}", file=sys.stderr)
        raw = []
    agents, runs, meta = build(runs=raw)
    if "--files" in argv:  # 11 Dec 2026: the CEO Room reads these as files, so it no longer needs the Cloudflare connector
        out = argv[argv.index("--files") + 1]
        print(json.dumps(files(agents, runs, meta, roster_rows(registry_agents()), out)))
        return
    if "--json" in argv:
        print(json.dumps({"agents": agents, "runs": runs, "meta": meta}, indent=1))
    else:
        print(to_sql(agents, runs, meta, company_rows()))


if __name__ == "__main__":
    main(sys.argv[1:])
