#!/usr/bin/env python3
"""A527 before/after eval: does "edit the best draft" + legal quote repair beat "rewrite from the fix notes"?

Runs in GitHub Actions (agent-eval.yml, input mode=revise) with the free keys. Nothing is posted or written to the queues.

Cases: evals/golden-revise.json, real past tasks that needed 2+ tries or ended rejected (the hard ones), spread over kinds.
For each case both arms start from the SAME first draft (one writer call, shared), so the only difference is what happens after:
  old = the runner as it was on 21 Dec: a FIX means a fresh draft from the fix notes only; quotes checked as written.
  new = A527: a FIX means the writer edits its best earlier draft (Self-Refine, arXiv 2303.17651; CRITIC, arXiv 2305.11738),
        legal quotes that are nearly word for word go back to the file's exact words in code, and Markdown / Unicode
        hyphens no longer break a correct quote (team_checks.plain V2).
Up to 3 rounds each, like the live runner. Then a blind jury from other model families scores each arm's final draft
(eval_quality.judge: Groq gpt-oss-120b, Groq qwen3.8-27b, Gemini 3.5 Flash-Lite; PoLL, arXiv 2404.18796).
Models: each kind's own ROUTES list minus OpenRouter and the 20-a-day Gemini models, so the eval never eats the live team's
small daily quotas; both arms always use the same list.

--probe: model line-up check for the advice/reasoning cases only: first drafts from the route's first model
(Nemotron 3 Ultra) and from a candidate (default prime-intellect/intellect-4:free, free on OpenRouter since 19 Dec 2026),
same prompt, scored by the same jury. A few OpenRouter calls only.

    python3 00-hq/agents/eval_revise.py [--only ID,ID] [--dry-run] [--probe [model]]
"""
import copy, json, os, re, sys, tempfile, time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner as R  # noqa: E402
import team_checks as T  # noqa: E402
import eval_quality as Q  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
LOW_QUOTA = {"gemini-3.8-flash", "gemini-4-hydrogen"}
WAIT = float(os.environ.get("KL_EVAL_WAIT", 12))


def route(kind):
    keep = [m for m in R.ROUTES[kind] if m[0] != R.OR and m[2] not in LOW_QUOTA]
    return keep or R.ROUTES[kind]


class Counter:
    """Counts answered calls, failed calls (429/413/503) and tokens: prompt, answer, prompt tokens served from the host's cache."""
    def __init__(self):
        self.n, self.errors, self.tok = 0, 0, [0, 0, 0]

    def __call__(self, url, hdr, pay):
        try:
            body = R.http_post(url, hdr, pay)
        except Exception:
            self.errors += 1
            raise
        self.n += 1
        u = body.get("usage") or {}
        det = u.get("prompt_tokens_details") or {}
        for i, v in enumerate((u.get("prompt_tokens"), u.get("completion_tokens"), det.get("cached_tokens") if isinstance(det, dict) else 0)):
            self.tok[i] += int(v or 0)
        return body


def clean(task):
    drop = ("status", "tries", "vigil_notes", "output", "scores", "lint_last", "model", "vmodel", "draft_prev", "best_rank", "last_error")
    t = {k: v for k, v in copy.deepcopy(task).items() if k not in drop}
    t["status"] = "todo"
    return t


def passed(res):
    return bool(res and res.get("verdict") and re.match(r"PASS\b", R.parse_verdict(res["verdict"])[0], re.I))


def run_arm(task, env, first, first_res, new, tmp):
    """Rounds 1-3 of one arm. first = (draft, model) shared by both arms; first_res = its checked result (old checks)."""
    t, post = clean(task), Counter()
    models, rounds, res, best = route(R.task_kind(task)), 0, None, None
    T.NORMALISE_V2 = R.CACHE_ORDER = new
    try:
        while rounds < 3:
            rounds += 1
            if rounds == 1:
                # the shared draft: the old arm reuses its checked result; the new arm re-checks it only where its checks differ
                res = R.work(t, env, post, models=models, revise=new, repair=new, draft=first) if new and R.task_kind(t) == "legal" else first_res
            else:
                time.sleep(WAIT)
                res = R.work(t, env, post, models=models, revise=new, repair=new)
            if res is None:
                break
            if not res.get("verdict"):  # judge unavailable: same as the live runner, the round does not count
                continue
            st = R.apply(t, res, tmp)
            if best is None or R.draft_rank(res, R.parse_verdict(res["verdict"])[1]) >= best[0] or st == "review":
                best = (99 if st == "review" else R.draft_rank(res, R.parse_verdict(res["verdict"])[1]), res)
            if st in ("review", "rejected"):
                break
    finally:
        T.NORMALISE_V2 = R.CACHE_ORDER = True
    final = best[1] if best else res
    return {"passed": passed(final), "rounds": rounds, "calls": post.n, "errors": post.errors, "tokens": post.tok,
            "model": (final or {}).get("model"),
            "repaired": (final or {}).get("repaired", 0), "draft": (final or {}).get("draft", ""),
            "lint": len((final or {}).get("lint") or []), "vigil": R.parse_verdict((final or {}).get("verdict") or "")[1]}


def first_draft(task, env):
    """One writer call + the OLD checks (shared starting point)."""
    T.NORMALISE_V2 = R.CACHE_ORDER = False
    try:
        post = Counter()
        res = R.work(clean(task), env, post, models=route(R.task_kind(task)), revise=False, repair=False)
    finally:
        T.NORMALISE_V2 = R.CACHE_ORDER = True
    return res, post


def context(task):
    return R.read_context(task.get("read"), R.ROOT, R.context_limit(task)) + f"\n{task['title']}\n{task.get('details', '')}"


def mean(rows, arm, key):
    v = [((r.get(arm) or {}).get("score") or {}).get("avg", {}).get(key) for r in rows]
    v = [x for x in v if x is not None]
    return round(sum(v) / len(v), 2) if v else None


def probe(gold, idx, env, cand):
    rows = []
    for tid in gold["ids"]:
        task = idx.get(tid)
        if not task or R.task_kind(task) not in ("advice", "reasoning"):
            continue
        ctx, row = context(task), {"id": tid, "kind": R.task_kind(task)}
        for arm, model in (("current", R.ROUTES[R.task_kind(task)][0]), ("candidate", (R.OR, R.OR_URL, cand))):
            res = R.work(clean(task), env, Counter(), models=[model[:3]])
            row[arm] = {"model": model[2], "answered": bool(res), "passed_checks": passed(res),
                        "score": Q.judge(task, ctx, res["draft"], res["model"], env) if res else None}
            time.sleep(WAIT)
        rows.append(row)
        print(f"{tid} current {mean([row], 'current', 'mean')} | candidate {mean([row], 'candidate', 'mean')} ({cand})", flush=True)
    summary = {arm: {"mean": mean(rows, arm, "mean"), "answered": sum(1 for r in rows if r[arm]["answered"]),
                     "passed_checks": sum(1 for r in rows if r[arm]["passed_checks"])} for arm in ("current", "candidate")}
    summary["candidate_model"], summary["cases"] = cand, len(rows)
    return summary, rows


def main(argv):
    gold = json.load(open(os.path.join(HERE, "evals/golden-revise.json"), encoding="utf-8"))
    only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None
    idx, env = R.facts_check._task_index(R.ROOT), dict(os.environ)
    R.load_usage("eval")
    if only:
        gold["ids"] = [i for i in gold["ids"] if i in only]
    if "--probe" in argv:
        i = argv.index("--probe")
        cand = argv[i + 1] if len(argv) > i + 1 and not argv[i + 1].startswith("--") else "prime-intellect/intellect-4:free"
        summary, rows = probe(gold, idx, env, cand)
        name = "probe"
    else:
        rows, tmp = [], tempfile.mkdtemp()
        for tid in gold["ids"]:
            task = idx.get(tid)
            if not task:
                print(f"{tid}: skipped (not in the queues)")
                continue
            kind = R.task_kind(task)
            if "--dry-run" in argv:
                print("would eval", tid, kind, [m[2] for m in route(kind)])
                continue
            first_res, p1 = first_draft(task, env)
            if not first_res:
                print(f"{tid}: no model answered")
                rows.append({"id": tid, "kind": kind, "no_draft": True})
                continue
            first = (first_res["draft"], first_res["model"])
            row, ctx = {"id": tid, "kind": kind, "owner": task.get("owner"), "first_calls": p1.n, "first_tokens": p1.tok}, context(task)
            for arm, new in (("old", False), ("new", True)):
                a = run_arm(task, env, first, first_res, new, tmp)
                time.sleep(WAIT)
                a["score"] = Q.judge(task, ctx, a.pop("draft"), a["model"] or "", env) if a.get("model") else None
                row[arm] = a
            rows.append(row)
            o, n = row["old"], row["new"]
            print(f"{tid} {kind:10s} old {'PASS' if o['passed'] else 'fail'} r{o['rounds']} c{o['calls']} t{o['tokens']} jury {mean([row], 'old', 'mean')}"
                  f" | new {'PASS' if n['passed'] else 'fail'} r{n['rounds']} c{n['calls']} t{n['tokens']} jury {mean([row], 'new', 'mean')}", flush=True)
        if "--dry-run" in argv:
            return 0
        done = [r for r in rows if not r.get("no_draft")]
        summary = {"cases": len(done), "shared_first_draft_calls": sum(r["first_calls"] for r in done)}
        for arm in ("old", "new"):
            a = [r[arm] for r in done]
            summary[arm] = {"passed": sum(x["passed"] for x in a), "first_round_pass": sum(x["passed"] and x["rounds"] == 1 for x in a),
                            "rounds": sum(x["rounds"] for x in a), "calls_after_first_draft": sum(x["calls"] for x in a),
                            "failed_calls": sum(x["errors"] for x in a),
                            "prompt_tokens": sum(x["tokens"][0] for x in a), "answer_tokens": sum(x["tokens"][1] for x in a),
                            "cached_prompt_tokens": sum(x["tokens"][2] for x in a),
                            "code_flags_left": sum(x["lint"] for x in a),
                            **{k: mean(done, arm, k) for k in ("mean", "accuracy", "usefulness", "complete", "rules", "rework_share")}}
        pairs = [(mean([r], "new", "mean"), mean([r], "old", "mean")) for r in done]
        pairs = [(a, b) for a, b in pairs if a is not None and b is not None]
        summary["new_vs_old"] = {"better": sum(a > b for a, b in pairs), "same": sum(a == b for a, b in pairs), "worse": sum(a < b for a, b in pairs)}
        name = "revise"
    res = {"at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "summary": summary, "rows": rows}
    os.makedirs(os.path.join(HERE, "evals/results"), exist_ok=True)
    with open(os.path.join(HERE, "evals/results", f"{name}-{res['at'][:10]}.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    print("SUMMARY " + json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
