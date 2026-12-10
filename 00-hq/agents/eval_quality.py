#!/usr/bin/env python3
"""A478 before/after quality eval for the agent runner. Runs in GitHub Actions (agent-eval.yml) with the free keys.

For each task in evals/golden-quality.json (12 past tasks, 2 per kind):
  before = the draft the old setup saved in 00-hq/knowledge/<id>.md (one default model list, PASS/FIX judge);
  after  = a fresh draft from the new setup (model picked per task kind, claim check in code, scored judge from another family,
           up to 2 rounds like the live runner).
Both are scored blind by the same jury: up to 3 free judges from 3 families (Groq gpt-oss-120b, Groq qwen3.8-27b, Gemini
3.5 Flash-Lite), skipping any judge of the draft writer's own family (Panickssery et al. 2024; PoLL, Verga et al. 2024).
Rubric 1-5: accuracy, usefulness, complete, rules (G-Eval style) + "rework needed" yes/no; plus facts_check flags.
Nothing is posted or saved to the queues; results go to stdout and evals/results/quality-<date>.json.

    python3 00-hq/agents/eval_quality.py [--only K123,K456] [--dry-run]
"""
import json, os, random, re, sys, time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner as R  # noqa: E402
import facts_check as F  # noqa: E402

ROOT = R.ROOT
HERE = os.path.dirname(os.path.abspath(__file__))
JURY = [(R.GQ, R.GQ_URL, "openai/gpt-oss-120b"), (R.GQ, R.GQ_URL, "qwen/qwen3.8-27b"), (R.GM, R.GM_URL, "gemini-3.5-flash-lite")]
RUBRIC = ("You grade one deliverable written by an AI agent for Kalpa Labs (a one-founder company in Hyderabad). Use ONLY the TASK and "
          "the REPO FILES as the truth. Score 1-5 each: accuracy (every fact, price, feature or claim is in the repo files or clearly "
          "marked UNVERIFIED; invented facts = 1-2), usefulness (the founder could use it today), complete (does everything the task "
          "asks), rules (free tools only, no personal data, no spam, honest, no stock tips). Then rework: yes if a human must fix it "
          "before use. Answer ONLY one line of JSON: {\"accuracy\":n,\"usefulness\":n,\"complete\":n,\"rules\":n,\"rework\":\"yes|no\",\"why\":\"<15 words\"}")


def old_draft(tid):
    p = os.path.join(ROOT, "00-hq/knowledge", tid + ".md")
    if not os.path.exists(p):
        return None, None
    text = open(p, encoding="utf-8").read()
    m = re.search(r"model ([^ ·]+)", text[:400])
    body = text.split("\n", 3)[-1] if text.startswith("# ") else text
    return body.strip(), (m.group(1) if m else "")


def judge(task, ctx, draft, writer, env):
    scores = []
    for j in JURY:
        if R.family(j[2]) == R.family(writer):
            continue
        msg = [{"role": "system", "content": RUBRIC},
               {"role": "user", "content": f"TASK: {task['title']}\n{task.get('details', '')}\n\nREPO FILES:\n{ctx[:12000]}\n\nDELIVERABLE:\n{draft[:9000]}"}]
        text, _ = R.call([j], msg, env, R.http_post)
        m = re.search(r"\{[^{}]*\}", text or "")
        if not m:
            continue
        try:
            d = json.loads(m.group(0))
            scores.append({"judge": j[2], **{k: int(d[k]) for k in R.SCORE_KEYS}, "rework": str(d.get("rework", "")).lower().startswith("y"), "why": str(d.get("why", ""))[:120]})
        except (ValueError, KeyError, TypeError):
            continue
        time.sleep(2)
    if not scores:
        return None
    avg = {k: round(sum(s[k] for s in scores) / len(scores), 2) for k in R.SCORE_KEYS}
    avg["mean"] = round(sum(avg[k] for k in R.SCORE_KEYS) / 4, 2)
    avg["rework_share"] = round(sum(s["rework"] for s in scores) / len(scores), 2)
    return {"avg": avg, "judges": scores}


def fresh(task, env):
    """The new pipeline: up to 2 rounds of draft + gates, like the live runner (nothing written to the repo)."""
    t = {k: v for k, v in task.items() if k not in ("status", "tries", "vigil_notes", "output", "scores", "lint_last", "model", "vmodel")}
    t["status"], rounds, calls, res = "todo", 0, 0, None
    while rounds < 2:
        rounds += 1
        res = R.work(t, env, root=ROOT)
        if res is None:
            return None
        calls += 1 if res.get("vmodel") in ("facts_check", "runner") else 2
        verdict, _ = R.parse_verdict(res["verdict"] or "")
        if re.match(r"PASS\b", verdict, re.I):
            break
        if res.get("lint"):
            t["lint_last"] = res["lint"]
        t["vigil_notes"] = verdict[:1500]
        time.sleep(5)
    verdict, sc = R.parse_verdict(res["verdict"] or "")
    return {"draft": res["draft"], "model": res["model"], "kind": res.get("kind"), "rounds": rounds, "calls": calls,
            "passed": bool(re.match(r"PASS\b", verdict, re.I)), "vigil_scores": sc, "judge": res.get("vmodel")}


def main(argv):
    gold = json.load(open(os.path.join(HERE, "evals/golden-quality.json"), encoding="utf-8"))
    only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None
    idx = F._task_index(ROOT)
    env, out = dict(os.environ), []
    R.load_usage("eval")  # counts every call so the free caps hold; saved under usage/eval.json only in CI artifacts
    for tid in gold["ids"]:
        if only and tid not in only:
            continue
        task = idx.get(tid)
        before, bmodel = old_draft(tid)
        if not task or not before:
            print(f"{tid}: skipped (no task or no saved draft)")
            continue
        kind = R.task_kind(task)
        ctx = R.read_context(task.get("read"), ROOT, R.context_limit(task)) + f"\n{task['title']}\n{task.get('details', '')}"
        row = {"id": tid, "owner": task.get("owner"), "kind": kind, "title": task["title"][:80],
               "before": {"model": bmodel, "lint": len(F.check(before, ctx, kind=kind)), "status": task.get("status"), "tries": task.get("tries", 0)}}
        if "--dry-run" in argv:
            print("would eval", tid, kind, R.ROUTES[kind][0][2]); continue
        row["before"]["score"] = judge(task, ctx, before, bmodel, env)
        new = fresh(task, env)
        if new:
            row["after"] = {k: new[k] for k in ("model", "rounds", "calls", "passed", "vigil_scores", "judge")}
            row["after"]["lint"] = len(F.check(new["draft"], ctx, kind=kind))
            row["after"]["score"] = judge(task, ctx, new["draft"], new["model"], env)
            row["after"]["draft_head"] = new["draft"][:600]
        out.append(row)
        b, a = (row["before"].get("score") or {}).get("avg", {}), ((row.get("after") or {}).get("score") or {}).get("avg", {})
        print(f"{tid} {kind:9s} before {b.get('mean', '-')} ({bmodel}) -> after {a.get('mean', '-')} ({(row.get('after') or {}).get('model', 'none')})", flush=True)
    if "--dry-run" in argv:
        return 0
    def mean(side, key):
        v = [((r.get(side) or {}).get("score") or {}).get("avg", {}).get(key) for r in out]
        v = [x for x in v if x is not None]
        return round(sum(v) / len(v), 2) if v else None
    summary = {side: {k: mean(side, k) for k in ("mean", "accuracy", "usefulness", "complete", "rules", "rework_share")} for side in ("before", "after")}
    summary["lint_flags"] = {s: sum((r.get(s) or {}).get("lint", 0) for r in out) for s in ("before", "after")}
    summary["after_first_round_pass"] = sum(1 for r in out if (r.get("after") or {}).get("passed") and r["after"]["rounds"] == 1)
    summary["after_passed"] = sum(1 for r in out if (r.get("after") or {}).get("passed"))
    summary["cases"] = len(out)
    res = {"at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "summary": summary, "rows": out}
    os.makedirs(os.path.join(HERE, "evals/results"), exist_ok=True)
    with open(os.path.join(HERE, "evals/results", f"quality-{res['at'][:10]}.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    print("SUMMARY " + json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
