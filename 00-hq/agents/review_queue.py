#!/usr/bin/env python3
"""Editor (Sampadak), A478: rank the drafts waiting for review so Akhil reads the money-makers first.

170 drafts sat in status "review" on 10 Dec 2026 with no order. This ranks them by: world money order for the 13 Dec launch,
the judge's rubric scores (A478), claim-check flags (facts_check.py), and age; low scorers and stale internal prep sink.
Writes 00-hq/knowledge/REVIEW-QUEUE.md (top 15 + counts). Reads only repo files, no LLM, no network.

    python3 00-hq/agents/review_queue.py           # write the file
    python3 00-hq/agents/review_queue.py --print   # print it instead
"""
import json, os, sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import facts_check  # noqa: E402

ROOT = facts_check.ROOT
WORLD_VALUE = {"b1": 5, "b3": 5, "b6": 3, "b5": 3, "b4": 2, "b8": 2, "b2": 1, "hq": 1, "b7": 0}  # b1/b3 sell on 13 Dec; b7 never sells (SEBI)
INTERNAL = ("goldfish", "security", "enhance", "rules-watch", "scorecard", "mentor")  # internal prep, useful but not sales


def rank(tasks, now=None, lint=None):
    """Return review tasks sorted best-first with their points and flags."""
    now = now or datetime.now(timezone.utc)
    lint = lint or {}
    rows = []
    for t in tasks:
        if t.get("status") != "review":
            continue
        pts = WORLD_VALUE.get(t.get("world", "hq"), 1) * 2
        sc = t.get("scores") or {}
        if sc:
            pts += sum(sc.values()) / len(sc) - 3  # rubric average around the pass mark
        flags = lint.get(t["id"], [])
        pts -= 3 * min(len(flags), 2)
        if (t.get("recurring") or "") in INTERNAL:
            pts -= 3
        if t.get("priority") == "P0":
            pts += 2
        try:
            age = (now - datetime.fromisoformat(t.get("updated", t.get("created", "")).replace("Z", "+00:00"))).days
        except ValueError:
            age = 0
        pts -= min(age, 30) / 10  # older than a month: likely out of date
        rows.append({"id": t["id"], "world": t.get("world", "hq"), "owner": t.get("owner", "?"), "title": t.get("title", "")[:70],
                     "points": round(pts, 1), "scores": sc, "flags": flags, "age_days": age, "output": t.get("output", "")})
    return sorted(rows, key=lambda r: -r["points"])


def load_tasks(root=ROOT):
    out = []
    for f in sorted(os.listdir(os.path.join(root, "00-hq/tasks"))):
        if f.endswith(".json"):
            q = json.load(open(os.path.join(root, "00-hq/tasks", f), encoding="utf-8"))
            for t in q:
                t.setdefault("world", f[:-5])
            out += q
    return out


def render(rows, n=15):
    worlds = {}
    for r in rows:
        worlds[r["world"]] = worlds.get(r["world"], 0) + 1
    lines = ["# Review queue, best first (made by review_queue.py, A478)", "",
             f"{len(rows)} drafts wait for review: " + ", ".join(f"{w} {c}" for w, c in sorted(worlds.items())) + ".",
             f"{sum(1 for r in rows if r['flags'])} have claim-check flags (fix before use). Read from the top; stop when time runs out.", "",
             "| # | Draft | World | Agent | Score | Flags | Age |", "|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows[:n], 1):
        sc = "/".join(str(v) for v in r["scores"].values()) if r["scores"] else "-"
        lines.append(f"| {i} | [{r['id']}]({os.path.basename(r['output']) or '#'}) {r['title']} | {r['world']} | {r['owner']} | {sc} | "
                     f"{len(r['flags']) or ''} | {r['age_days']} d |")
    return "\n".join(lines) + "\n"


def main(argv):
    rows_lint = {r["id"]: r["issues"] for r in facts_check.scan(ROOT)}
    rows = rank(load_tasks(), lint=rows_lint)
    md = render(rows)
    if "--print" in argv:
        print(md)
    else:
        with open(os.path.join(ROOT, "00-hq/knowledge/REVIEW-QUEUE.md"), "w", encoding="utf-8") as fh:
            fh.write(md)
        print(f"ranked {len(rows)} drafts")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
