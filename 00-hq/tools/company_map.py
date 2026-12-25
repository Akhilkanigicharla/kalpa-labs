#!/usr/bin/env python3
"""The company map with role cards (25 Dec 2026, Akhil: "our company needs to talk to every agent in the company roles and
responsibilities and checking and everything", modelled on the "Company Brain" reel he sent). Facts only, from the repo's own
files; no model writes it, so it can't invent work. Writes 00-hq/status/company-map.json, which the brain reads for
/agent questions and the Kingdom control room shows as the company map.

Per role (00-hq/agents/org/roles.json, 101 roles in 13 departments): what it is responsible for, what it must check, who
checks its work, its last job with the result and the date. A role with no job in 14 days is "idle", never "working".

  python3 00-hq/tools/company_map.py [--out 00-hq/status/company-map.json] [--print]
"""
import argparse, glob, json, os, sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IDLE_DAYS = 14
DONE = {"review", "done"}


def load(rel, default):
    try:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def when(s):
    try:
        t = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def tasks():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "00-hq/tasks/*.json"))):
        try:
            out += [t for t in json.load(open(f, encoding="utf-8")) if isinstance(t, dict)]
        except ValueError:
            continue
    return out


def result(t):
    s = t.get("status", "?")
    if s in DONE:
        return "passed its checks" + (f" (file {t['output']})" if t.get("output") else "")
    if s == "rejected":
        return "rejected by the judges: " + str(t.get("vigil_notes") or "no reason saved").replace("\n", " ")[:140]
    return {"todo": "waiting to be worked", "doing": "being worked now"}.get(s, s)


def role_cards(org, all_tasks, now):
    by_alias = {a.lower(): r["id"] for r in org["roles"] for a in r.get("aliases", [])}
    names = {r["id"]: r["name"] for r in org["roles"]}
    mine = {}
    for t in all_tasks:
        rid = t.get("role") or by_alias.get(str(t.get("owner", "")).lower())
        if rid:
            mine.setdefault(rid, []).append(t)
    cards = []
    for r in org["roles"]:
        jobs = sorted(mine.get(r["id"], []), key=lambda t: str(t.get("updated") or t.get("created") or ""))
        last = jobs[-1] if jobs else None
        at = when((last or {}).get("updated") or (last or {}).get("created"))
        state = "idle" if not at or now - at > timedelta(days=IDLE_DAYS) else (
            "working" if (last or {}).get("status") in ("todo", "doing") else "active")
        cards.append({
            "id": r["id"], "name": r["name"], "dept": r["dept"], "aliases": r.get("aliases", []),
            "responsible_for": r.get("does", ""), "must_check": r.get("checks", []),
            "checked_by": names.get(r.get("reviewer"), r.get("reviewer") or "its department gate"),
            "may_not": "spend money, post publicly, message customers, sign, or change accounts and secrets without Akhil's yes",
            "state": state, "jobs_14d": sum(1 for t in jobs if (when(t.get("updated") or t.get("created")) or now) > now - timedelta(days=IDLE_DAYS)),
            "last_job": {"id": last["id"], "title": str(last.get("title", ""))[:120], "result": result(last),
                         "date": str(last.get("updated") or last.get("created"))[:10]} if last else None})
    return cards


def build(now=None):
    now = now or datetime.now(timezone.utc)
    org = load("00-hq/agents/org/roles.json", {"departments": {}, "roles": []})
    all_tasks = tasks()
    cards = role_cards(org, all_tasks, now)
    depts = []
    for did, d in (org.get("departments") or {}).items():
        mine = [c for c in cards if c["dept"] == did]
        depts.append({"id": did, "name": d.get("name", did), "roles": len(mine),
                      "working": sum(c["state"] == "working" for c in mine), "active": sum(c["state"] == "active" for c in mine),
                      "idle": sum(c["state"] == "idle" for c in mine)})
    money = load("00-hq/status/money.json", {})
    status = {}
    for t in all_tasks:
        status[t.get("status", "?")] = status.get(t.get("status", "?"), 0) + 1
    return {"built": now.isoformat(timespec="minutes"), "source": "repo files only (roles, task queues, money ledger); no model",
            "departments": depts, "roles": cards, "tasks_by_status": status,
            "money": {"real_payments_30d": (money.get("money") or {}).get("n30"), "refunds_30d": (money.get("money") or {}).get("refunds30"),
                      "ledger_date": money.get("date"), "streams": money.get("streams", [])}}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="00-hq/status/company-map.json")
    p.add_argument("--print", action="store_true")
    a = p.parse_args(argv)
    m = build()
    with open(os.path.join(ROOT, a.out), "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=1)
        f.write("\n")
    if a.print:
        for d in m["departments"]:
            print(f"{d['name']}: {d['roles']} roles, {d['working']} working, {d['active']} active, {d['idle']} idle")
    return 0


if __name__ == "__main__":
    sys.exit(main())
