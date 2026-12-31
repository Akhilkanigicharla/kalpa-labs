# CEO Room data refresh. Builds the CEO Room's file datasets from the GitHub agent queues, the free-model
# usage counters and GitHub Actions (4 Nov 2026; roster, model_usage and last runs added 11 Dec 2026).
# Usage:
#   gh api "repos/Akhilkanigicharla/kalpa-labs/actions/workflows?per_page=100" > OUT/wf.json
#   gh api "repos/Akhilkanigicharla/kalpa-labs/actions/runs?per_page=30" > OUT/runs.json
#   (optional) OUT/last.json = {workflow_id: latest run or null}, one `.../workflows/<id>/runs?per_page=1` each
#   python3 00-hq/tools/ceo_room_data.py OUT
# Writes OUT/{kl_tasks,kl_queue,agents,n8n_workflows,n8n_runs,roster,model_usage}.json. Upload each as an asset to the
# CEO Room artifact and point datasets/<id>.source.url at it. Reads no secrets.
import glob, json, os, re, sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DESC = {"agents": "Every world's agents work their job lists in parallel, twice an hour (free Groq, then OpenRouter or Gemini; Vigil checks)",
        "daily-brief": "9 PM IST Telegram brief to Akhil, alerts first", "n8n-keepalive": "Keeps the self-hosted n8n on Render awake",
        "n8n-sync": "Pushes workflows and keys from GitHub into the self-hosted n8n", "sloplint": "Design check on the website",
        "heartbeat": "After every agents run: alerts on failed runs and model outages", "llm-router": "Builds the free LLM router on Render",
        "quality": "Tests every world on each push", "smoke": "Opens the live pages every few hours", "kit-links": "Opens every exam kit's source link",
        "exam-alerts": "Exam notification alerts", "deals-poster": "Telugu deals bot (dry run until links are live)",
        "backtest": "Trading Lab backtests", "paper-trade": "Paper trading, no real money", "db-backup": "Database backup"}
# What each agent does, in plain words (names are the owners in 00-hq/tasks/*.json).
ROLE = {"Quill": "Writer: pages, posts and guides", "Forge": "Builder: code jobs", "Echo": "Researcher: notes and sources",
        "Kavi": "Telugu and English copy", "Scout": "Finds leads and market facts", "Vigil": "Checker: passes or sends back drafts",
        "Goldfish": "Fresh-eyes reviewer of plans", "Research": "Deep research jobs", "Trading": "Trading Lab research (paper only)",
        "Lifeboat": "Tab Lifeboat helper", "Deals": "Finds and checks deals", "Ledger": "Money and FinOps notes", "Kalpa": "Chief of staff",
        "Ganaka": "Numbers and pricing maths", "HQ": "Head office jobs", "FinOps": "AI FinOps consulting drafts", "Chitti": "Customer chat helper",
        "Guard": "Risk and rules review", "Pixel": "Design and UI review", "BotBhai": "BotBhai product jobs", "Translator": "Telugu and Hindi translation",
        "Oracle": "Market outlook notes (paper only)", "Kits": "Exam kit content", "Scribe": "Meeting and session notes", "Linguist": "Language checks"}
WORLD = {"hq": "HQ"}  # the office scene keys HQ in capitals; other worlds keep b1..b8
CAPS = [("GROQ_API_KEY", "Groq", 100, "100 a day per model since 14 Dec 2026; goes first"),
        ("OPENROUTER_API_KEY", "OpenRouter", 50, "50 a day across all free models"),
        ("GEMINI_API_KEY", "Google Gemini", None, "free tier, limited per minute"),
        ("CLOUDFLARE_API_TOKEN", "Cloudflare Workers AI", None, "last-resort backup")]


def host_of(model):
    m = model or ""
    if m.startswith("gemini"):
        return "Gemini"
    if m.startswith("@cf/"):
        return "Cloudflare"
    if m.endswith(":free") or m.startswith("openrouter/"):
        return "OpenRouter"
    return "Groq" if m.startswith(("openai/", "qwen/")) else "other"


def load_tasks(root=ROOT):
    rows = []
    for f in sorted(glob.glob(os.path.join(root, "00-hq/tasks/*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        rows += d if isinstance(d, list) else d.get("tasks", [])
    return rows


def drafts(root=ROOT):
    """{agent: [(updated, model)]} from the header line runner.py writes on every draft."""
    out = {}
    for f in glob.glob(os.path.join(root, "00-hq/knowledge/K*.md")):
        head = open(f, encoding="utf-8").read(600)
        m = re.search(r"_Agent: ([^·]+?) · model ([^ ·]+) · .*?· (\d{4}-\d\d-\d\dT[\d:]+Z)", head)
        if m:
            out.setdefault(m.group(1).strip(), []).append((m.group(3), m.group(2)))
    return out


def build_tasks(tasks, root=ROOT):
    out = []
    for t in tasks:
        summ = ""
        p = t.get("output") and os.path.join(root, t["output"])
        if p and os.path.exists(p):
            body = open(p, encoding="utf-8").read().split("\n", 3)[-1]
            summ = re.sub(r"\s+", " ", re.sub(r"[#*_>|`\-]+", " ", body))[:400].strip()
        elif t.get("vigil_notes"):
            summ = "Vigil: " + re.sub(r"\s+", " ", t["vigil_notes"])[:300]
        out.append({"id": t["id"], "title": t["title"], "owner_agent": t.get("owner", ""), "stream": t["world"], "status": t["status"],
                    "priority": t.get("priority", ""), "output_summary": summ, "updatedAt": t.get("updated", t.get("created", ""))})
    out.sort(key=lambda t: t["updatedAt"], reverse=True)
    return out


def build_roster(tasks, drafted, now):
    owners = {}
    for t in tasks:
        if not t["owner_agent"]:
            continue
        o = owners.setdefault(t["owner_agent"], {"worlds": {}, "last": ""})
        o["worlds"][t["stream"]] = o["worlds"].get(t["stream"], 0) + 1
        o["last"] = max(o["last"], t["updatedAt"] or "")
    rows = []
    for name, o in owners.items():
        mine = sorted(drafted.get(name, []))
        model = mine[-1][1] if mine else ""
        world = max(sorted(o["worlds"]), key=o["worlds"].get)
        active = bool(o["last"]) and now - datetime.fromisoformat(o["last"].replace("Z", "+00:00")) < timedelta(days=2)
        rows.append({"agent": name, "role": ROLE.get(name, "Agent"), "job": ROLE.get(name, "Jobs from the world queues"),
                     "world": WORLD.get(world, world), "worlds": ", ".join(sorted(o["worlds"])),
                     "model": model or "no draft yet", "host": host_of(model) if model else "none yet",
                     "jobs": sum(o["worlds"].values()), "last_job": o["last"], "active": active})
    rows.sort(key=lambda r: (-r["jobs"], r["agent"]))
    return rows


def build_usage(root, day):
    calls = {}
    for f in glob.glob(os.path.join(root, "00-hq/agents/usage/*.json")):
        d = json.load(open(f, encoding="utf-8"))
        if d.get("date") != day:
            continue
        for k, n in d.get("calls", {}).items():
            calls[k] = calls.get(k, 0) + n
    rows = []
    for key, prov, cap, scope in CAPS:
        models = {k.split("|", 1)[1]: n for k, n in calls.items() if k.split("|", 1)[0] == key}
        total = sum(models.values())
        top = max(models.values()) if key == "GROQ_API_KEY" and models else total  # Groq's cap is per model
        rows.append({"provider": prov, "calls": total, "cap": cap if cap is not None else "", "measured": top, "scope": scope,
                     "models": ", ".join(f"{m} {n}" for m, n in sorted(models.items(), key=lambda x: -x[1])) or "none today",
                     "pct": round(top / cap * 100) if cap else "", "day": day})
    return rows


def main(S, root=ROOT, now=None):
    now = now or datetime.now(timezone.utc)
    wf = json.load(open(os.path.join(S, "wf.json"), encoding="utf-8"))["workflows"]
    lp = os.path.join(S, "last.json")
    last = json.load(open(lp, encoding="utf-8")) if os.path.exists(lp) else {}
    rows = []
    for w in wf:
        n = os.path.basename(w["path"]).replace(".yml", "")
        r = last.get(str(w["id"]))
        res = (r.get("conclusion") or r.get("status")) if r else ("never run" if last else "")
        tail = ("last run: " + res + ((" · " + r["run_started_at"][:10]) if r else "")) if res else ""
        rows.append({"id": str(w["id"]), "name": "GitHub · " + w["name"],
                     "description": " · ".join(x for x in (DESC.get(n, ""), tail) if x), "active": w["state"] == "active", "last": res})
    json.dump(rows, open(os.path.join(S, "n8n_workflows.json"), "w", encoding="utf-8"))
    runs = json.load(open(os.path.join(S, "runs.json"), encoding="utf-8"))["workflow_runs"]
    rr = [{"id": str(r["id"]), "workflowId": str(r["workflow_id"]), "startedAt": r["run_started_at"], "mode": r["event"],
           "status": {"success": "success", "failure": "error", "cancelled": "canceled", "skipped": "skipped"}.get(r["conclusion"] or "", r["status"])}
          for r in runs[:20]]
    json.dump(rr, open(os.path.join(S, "n8n_runs.json"), "w", encoding="utf-8"))
    tasks = build_tasks(load_tasks(root), root)
    json.dump(tasks, open(os.path.join(S, "kl_tasks.json"), "w", encoding="utf-8"))
    json.dump([{"status": "todo", "n": sum(t["status"] == "todo" for t in tasks)}], open(os.path.join(S, "kl_queue.json"), "w", encoding="utf-8"))
    roster = build_roster(tasks, drafts(root), now)
    json.dump(roster, open(os.path.join(S, "roster.json"), "w", encoding="utf-8"))
    json.dump([{"id": r["agent"], "name": r["agent"] + " (" + r["worlds"] + ")", "updatedAt": r["last_job"], "published": r["active"]} for r in roster],
              open(os.path.join(S, "agents.json"), "w", encoding="utf-8"))
    usage = build_usage(root, now.strftime("%Y-%m-%d"))
    json.dump(usage, open(os.path.join(S, "model_usage.json"), "w", encoding="utf-8"))
    print(len(rows), "automations,", len(rr), "runs,", len(tasks), "jobs,", len(roster), "agents,",
          sum(r["active"] for r in roster), "active, OpenRouter calls today:", next(u["calls"] for u in usage if u["provider"] == "OpenRouter"))


if __name__ == "__main__":
    main(sys.argv[1])
