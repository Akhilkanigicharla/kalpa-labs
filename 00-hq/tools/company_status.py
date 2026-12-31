# "Company right now" for the CEO Room (11 Dec 2026, Akhil: "show me updated timely basis, update dashboard").
# One row per world: what is live, real money received, agent work, and Akhil's open steps. Honest numbers only:
# money comes only from 00-hq/revenue/received.csv (one row per real payment, with proof); live text from
# 00-hq/status/worlds.json; agent work from 00-hq/tasks/*.json; open steps from 00-hq/ROADMAP.md (roadmap_json.py).
# Usage: python3 00-hq/tools/company_status.py OUT_DIR   -> OUT_DIR/company.json. Reads no secrets.
import csv, json, os, subprocess, sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def world_of(w):
    w = (w or "").lower().split("+")[0].strip()
    return w if w in {"b1", "b2", "b3", "b4", "b5", "b6", "b7", "b8"} else "hq"


def parse(ts):
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except Exception:
        return None


def build(root, roadmap, now):
    worlds = json.load(open(os.path.join(root, "00-hq/status/worlds.json"), encoding="utf-8"))["worlds"]
    money = {}
    with open(os.path.join(root, "00-hq/revenue/received.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                money[world_of(r["world"])] = money.get(world_of(r["world"]), 0) + float(r["amount_inr"])
            except (ValueError, KeyError):
                continue
    jobs = {}
    for fn in os.listdir(os.path.join(root, "00-hq/tasks")):
        if fn.endswith(".json"):
            d = json.load(open(os.path.join(root, "00-hq/tasks", fn), encoding="utf-8"))
            for t in d if isinstance(d, list) else d.get("tasks", []):
                jobs.setdefault(world_of(t.get("world")), []).append(t)
    week = now - timedelta(days=7)
    try:  # his steps that wait for something else, or are over (00-hq/office/his_steps.json), aren't "his next step"
        his = json.load(open(os.path.join(root, "00-hq/office/his_steps.json"), encoding="utf-8"))
        short = {i: w["do"] for i, w in his["now"].items()}
        extra, order = his["extra"], {i: n for n, i in enumerate(his["now"])}
        waits = set(his["later"]) | set(his["done"]) | {r["id"] for r in roadmap if r["id"].startswith("A")}
    except (OSError, ValueError, KeyError):
        waits, extra, order, short = set(), [], {}, {}
    rows = []
    for w in worlds:
        wid = w["id"]
        mine = jobs.get(wid, [])
        recent = [t for t in mine if (parse(t.get("updated", t.get("created", ""))) or week) > week]
        last = max((t.get("updated", t.get("created", "")) for t in mine), default="")
        rm = [r for r in roadmap if world_of(r["world"]) == wid]
        ceo = [r for r in rm if r["queue"] != "Agents" and r["status"] != "done" and r["id"] not in waits]
        ceo = [dict(r, title=short.get(r["id"], r["title"])) for r in ceo]
        ceo = sorted(ceo, key=lambda r: order.get(r["id"], 999)) + [x for x in extra if x["world"] == wid]
        rows.append({
            "world": wid, "name": w["name"], "live": w["live"], "money_path": w["money_path"], "checked": w["checked"],
            "revenue_inr": round(money.get(wid, 0)),
            "jobs_week": len(recent), "passed_week": sum(t["status"] in ("review", "done") for t in recent),
            "redo_week": sum(t["status"] == "rejected" for t in recent), "waiting": sum(t["status"] == "todo" for t in mine),
            "last_job": last,
            "agent_open": sum(r["queue"] == "Agents" and r["status"] != "done" for r in rm),
            "blocked": sum(r["status"] == "blocked" for r in rm),
            "your_steps": len(ceo), "your_next": (ceo[0]["id"] + " · " + ceo[0]["title"])[:160] if ceo else "",
        })
    return rows


def main(out):
    tmp = os.path.join(out, "roadmap.json")
    subprocess.run([sys.executable, os.path.join(ROOT, "00-hq/tools/roadmap_json.py"), tmp], check=True, stdout=subprocess.DEVNULL)
    rows = build(ROOT, json.load(open(tmp, encoding="utf-8")), datetime.now(timezone.utc))
    json.dump(rows, open(os.path.join(out, "company.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(len(rows), "worlds, money received ₹", sum(r["revenue_inr"] for r in rows), ",", sum(r["jobs_week"] for r in rows), "agent jobs this week")


if __name__ == "__main__":
    main(sys.argv[1])
