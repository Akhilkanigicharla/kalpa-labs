"""A530: stars for every agent, like a real company's performance review (Akhil, 22 Dec 2026: "every agent gets something
like stars for their work").

Rebuilt from the task queues each run (no hidden state, nothing to drift). Per finished task, a quality score q in [0, 1]:
  J  judge rubric: mean of the four Vigil scores, (score - 1) / 4            (G-Eval, arXiv 2303.16634)
  O  outcome: passed first try 1.0, second 0.7, third 0.5, rejected 0.0; +0.2 for a real outcome
     the task records ("outcome": "sale" | "lead" | "approved" | "shipped"), capped at 1
  H  Sir's thumb in Telegram or the review queue ("sir_vote": "up" | "down")
  q = 0.4 J + 0.4 O + 0.2 H  (no thumb: 0.5 J + 0.5 O). A thumbs-down caps q at 0.4. An incident the task caused sets q = 0.
Stars = 1 + 4 R, where R shrinks the role's mean toward the company's mean until it has 10 tasks
  R = (n q_mean + m C) / (n + m), m = 10                                      (IMDb weighted rating; help.imdb.com ratings FAQ)
Rank by the Wilson lower bound of the share of good tasks (q >= 0.7), so 3 of 3 does not beat 40 of 45
                                                                              (evanmiller.org/how-not-to-sort-by-average-rating)
Actions: stars < 2.5 with 10+ tasks, or the bottom of its department two weeks running -> "retrain" (its reflections and
playbook lines are rewritten by autoresearch --reflect, then re-tested); a second failed retrain -> "swap" (next free model in
its route, tried in shadow first; the old one is kept). Stars >= 4.5 with 30+ tasks -> work weight 1.5 (its tasks go first)
and it may review its discipline. Ideas it gets shipped count separately (ideas.py), not in the stars.

  python3 00-hq/agents/org/performance.py              rebuild org/performance.json and org/leaderboard.md
  python3 00-hq/agents/org/performance.py --vote ID up|down   record Sir's thumb on a task (from the Telegram approve-or-skip queue)
"""
import glob
import json
import math
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
import org  # noqa: E402

M_PRIOR = 10
GOOD = 0.7
OUTCOME_BONUS = {"sale": 0.2, "lead": 0.2, "approved": 0.2, "shipped": 0.2}
DONE = {"review", "done", "approved", "published", "rejected"}


def task_queues(root=ROOT):
    paths = sorted(glob.glob(os.path.join(root, "00-hq", "tasks", "*.json")) + glob.glob(os.path.join(root, "*", "tasks", "*.json")))
    for p in dict.fromkeys(paths):
        try:
            q = json.load(open(p, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        yield p, (q if isinstance(q, list) else q.get("tasks", []))


def quality(t):
    """q in [0, 1] for one finished task, or None if it is not finished."""
    status = t.get("status")
    if status not in DONE:
        return None
    if t.get("incident"):
        return 0.0
    sc = t.get("scores") or {}
    J = (sum(sc.values()) / len(sc) - 1) / 4 if sc else None
    tries = int(t.get("tries") or 0)
    O = 0.0 if status == "rejected" else {0: 1.0, 1: 0.7}.get(tries, 0.5)
    O = min(1.0, O + OUTCOME_BONUS.get(t.get("outcome", ""), 0))
    vote = t.get("sir_vote")
    H = {"up": 1.0, "down": 0.0}.get(vote)
    if J is None:
        J = O
    q = 0.4 * J + 0.4 * O + 0.2 * H if H is not None else 0.5 * J + 0.5 * O
    if vote == "down":
        q = min(q, 0.4)
    return round(max(0.0, min(1.0, q)), 4)


def wilson_lower(good, n, z=1.96):
    if n == 0:
        return 0.0
    p = good / n
    return (p + z * z / (2 * n) - z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)) / (1 + z * z / n)


def build(root=ROOT, path=org.ROLES_PATH, previous=None):
    rs = org.roles(path)
    per = {rid: [] for rid in rs}
    for _, q in task_queues(root):
        for t in q:
            role = rs.get(t.get("role")) or rs.get(org.alias_map(path).get(t.get("owner", "")))
            if not role:
                continue
            v = quality(t)
            if v is not None:
                per[role["id"]].append(v)
    every = [v for vs in per.values() for v in vs]
    C = sum(every) / len(every) if every else 0.6  # the company's mean task score (IMDb's C); no history yet: 3.4 stars
    dept_mean = {}
    for d in org.load(path)["departments"]:
        vals = [v for rid, vs in per.items() if rs[rid]["dept"] == d for v in vs]
        dept_mean[d] = sum(vals) / len(vals) if vals else None
    prev = (previous or {}).get("roles", {})
    out, weights = {}, {}
    for rid, vs in per.items():
        n = len(vs)
        R = (sum(vs) + M_PRIOR * C) / (n + M_PRIOR)
        raw = 1 + 4 * R
        stars = round(raw * 2) / 2  # shown to half a star; the actions below use the unrounded value
        good = sum(1 for v in vs if v >= GOOD)
        p = prev.get(rid, {})
        action, retrains = "keep", p.get("retrains", 0)
        if n >= 10 and raw < 2.5:
            action = "swap" if retrains >= 2 else "retrain"
            if action == "retrain" and p.get("action") != "retrain":
                retrains += 1
        elif n >= 30 and raw >= 4.5:
            action = "more work"
        weights[rid] = 1.5 if action == "more work" else 0.8 if action in ("retrain", "swap") else 1.0
        out[rid] = {"name": rs[rid]["name"], "dept": rs[rid]["dept"], "tasks": n, "good": good, "stars": stars, "score": round(raw, 2),
                    "rank_score": round(wilson_lower(good, n), 4), "provisional": n < M_PRIOR, "action": action, "retrains": retrains}
    at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rej = {rid: 0 for rid in rs}
    for _, q in task_queues(root):
        for t in q:
            role = rs.get(t.get("role")) or rs.get(org.alias_map(path).get(t.get("owner", "")))
            if role and t.get("status") == "rejected":
                rej[role["id"]] += 1
    # the Oracle company brain (PR 184) reads this list for its /agents view and day note, so there is one star system
    agents = [{"agent": r["name"], "role": rid, "dept": r["dept"], "stars": r["stars"] if r["tasks"] else None, "n": r["tasks"],
               "rejected": rej[rid]} for rid, r in out.items()]
    return {"at": at, "agents": agents, "updated": at, "formula": "q=0.4J+0.4O+0.2H; R=(n*q+10*C)/(n+10); stars=1+4R",
            "roles": out, "work_weight": weights, "company_mean": round(C, 3), "dept_mean": {d: (round(v, 3) if v is not None else None) for d, v in dept_mean.items()}}


def stars_text(s):
    return "★" * int(s) + ("½" if s % 1 else "") + f" {s:.1f}"


def leaderboard(perf, path=org.ROLES_PATH):
    depts = org.load(path)["departments"]
    rows = sorted(perf["roles"].items(), key=lambda kv: (-kv[1]["rank_score"], -kv[1]["stars"], -kv[1]["tasks"]))
    lines = ["# Kalpa Labs agent leaderboard", "", f"_Updated {perf['updated']}. Stars from reviewer scores, real outcomes and Sir's "
             "thumbs (formula in `00-hq/agents/org/performance.py`). \"provisional\" = under 10 finished tasks._", "",
             "| # | Agent | Department | Stars | Tasks (good) | Next step |", "|---|---|---|---|---|---|"]
    for i, (rid, r) in enumerate(rows, 1):
        if not r["tasks"]:
            continue
        lines.append(f"| {i} | {r['name']} (`{rid}`) | {depts[r['dept']]['name']} | {stars_text(r['stars'])}{' provisional' if r['provisional'] else ''} "
                     f"| {r['tasks']} ({r['good']}) | {r['action']} |")
    idle = [rid for rid, r in perf["roles"].items() if not r["tasks"]]
    lines += ["", f"{len(idle)} roles have no finished tasks yet (they start at the company average)."]
    return "\n".join(lines) + "\n"


def vote(task_id, value, root=ROOT):
    """Sir's thumb on a task (value 'up' or 'down'); returns the queue file changed, or None."""
    assert value in ("up", "down")
    for p, q in task_queues(root):
        for t in q:
            if t.get("id") == task_id:
                t["sir_vote"] = value
                with open(p, "w", encoding="utf-8") as f:
                    json.dump(q, f, ensure_ascii=False, indent=1)
                    f.write("\n")
                return p
    return None


def main(argv, root=ROOT):
    if "--vote" in argv:
        i = argv.index("--vote")
        print(vote(argv[i + 1], argv[i + 2], root) or "no such task")
        return 0
    pj = os.path.join(HERE, "performance.json")
    prev = json.load(open(pj, encoding="utf-8")) if os.path.exists(pj) else None
    perf = build(root, previous=prev)
    with open(pj, "w", encoding="utf-8") as f:
        json.dump(perf, f, ensure_ascii=False, indent=1)
        f.write("\n")
    with open(os.path.join(HERE, "leaderboard.md"), "w", encoding="utf-8") as f:
        f.write(leaderboard(perf))
    rated = [r for r in perf["roles"].values() if r["tasks"]]
    print(f"{len(rated)} roles rated; retrain {sum(r['action'] == 'retrain' for r in rated)}, swap {sum(r['action'] == 'swap' for r in rated)}, "
          f"more work {sum(r['action'] == 'more work' for r in rated)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
