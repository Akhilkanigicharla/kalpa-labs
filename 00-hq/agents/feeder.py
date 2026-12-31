#!/usr/bin/env python3
"""A446: add today's recurring tasks (recurring.json) to one world's queue so the agents never sit idle.
Idempotent: id = R-<world>-<key>-<YYYYMMDD>, added once per day. Skips if that world already has >= MAX_OPEN todo tasks.
Usage: python3 00-hq/agents/feeder.py --world b1 [--date 2026-12-08] [--dry-run]"""
import datetime, json, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MAX_OPEN = 6
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def due(recipe, day):
    d = recipe.get("days", "daily")
    return d == "daily" or (isinstance(d, list) and day.weekday() in d)


def feed(world, day, root=ROOT, recipes=None):
    if recipes is None:
        recipes = json.load(open(os.path.join(root, "00-hq/agents/recurring.json"), encoding="utf-8"))["recipes"]
    path = os.path.join(root, "00-hq/tasks", world + ".json")
    queue = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else []
    ids = {t.get("id") for t in queue}
    open_n = sum(1 for t in queue if t.get("status") == "todo")
    added = []
    for r in recipes:
        if r["world"] != world or not due(r, day) or open_n >= MAX_OPEN:
            continue
        tid = f"R-{world}-{r['key']}-{day:%Y%m%d}"
        if tid in ids:
            continue
        task = {"id": tid, "world": world, "priority": r.get("priority", "P2"), "owner": r["owner"],
                "title": r["title"], "details": r["details"], "status": "todo",
                # A491: "read_optional" = files that may not exist yet (e.g. draft legal pages before their PR merges)
                "read": r.get("read", []) + [p for p in r.get("read_optional", []) if os.path.exists(os.path.join(root, p.split("#L")[0]))],
                "created": f"{day:%Y-%m-%d}T00:00:00Z", "recurring": r["key"]}
        for f in ("role", "playbook", "kind", "context_chars", "min_items"):  # A479: kind picks the model route
            if r.get(f):
                task[f] = r[f]
        queue.append(task)
        added.append(tid)
        open_n += 1
    return queue, added, path


def from_open_work(queue, world, jobs):
    """Jobs a Claude session left for this team (00-hq/crew/open_work.py), once each and ahead of the recurring work."""
    ids, added = {t.get("id") for t in queue}, []
    for j in jobs:
        tid = f"W-{j['id']}"
        if j.get("waits") == "team" and j.get("world") == world and tid not in ids:
            queue.append({"id": tid, "world": world, "priority": "P1", "owner": j.get("owner", "Kavi"), "title": j["title"],
                          "details": " ".join(j["next"]), "status": "todo", "read": j.get("read", []), "created": j["at"],
                          **{k: j[k] for k in ("role", "checker", "proof") if j.get(k)}})  # 25 Dec: the named specialist does it
            added.append(tid)
    return added


def open_jobs():
    sys.path.insert(0, os.path.join(ROOT, "00-hq", "crew"))
    try:
        import open_work
        return [j for j in open_work.items(ROOT) if open_work.started(j)]
    except (Exception, SystemExit) as e:  # the list is a help, never a reason to stop the team's daily work
        print("open work list not read:", str(e)[:120])
        return []


def main(argv):
    world = argv[argv.index("--world") + 1] if "--world" in argv else "hq"
    day = (datetime.date.fromisoformat(argv[argv.index("--date") + 1]) if "--date" in argv
           else datetime.datetime.now(IST).date())
    queue, added, path = feed(world, day)
    added += from_open_work(queue, world, open_jobs())
    print(world, "added", added or "nothing")
    if added and "--dry-run" not in argv:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(queue, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
