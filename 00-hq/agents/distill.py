#!/usr/bin/env python3
"""A571 skill distillation: a free open model learns a job from a teacher's reference answer.

Idea and loop from sybil-solutions/skill-distill (MIT, reel 23 Dec 2026): a frontier model (the teacher) did a job well; the
job's skill is rewritten until an open model (the student) matches the teacher's answer. Our port runs inside the agent runner
with free models only; it never runs downloaded code, and it never edits a live skill: it writes a candidate playbook to
distill/out/ for a person to adopt by PR.

Per case (00-hq/agents/distill/cases/<case>/case.json):
  0. check the checks: every regex check must pass on the teacher's reference, else the case is refused (their rule).
  1. baseline: the job as it runs live (no playbook), 3 trials. 2. iteration 1: the teacher's first skill (sops/<playbook>.md).
  3. each later iteration: a free teacher model reads the first divergences and adds at most 3 lines to the skill
     (guards: autoresearch.check_line, no case names, no 6-word run copied from the reference, playbook cap 2500 chars).
Each trial = runner.work() exactly as live (same prompt, files, lessons, Vigil), on the frozen files, then a jury of two free
judges from other model families compares it with the reference: MATCH / CLOSE / MISS / BROKEN, score 0-10, first divergence.
Stops when all trials MATCH, after --max-iter, or after 2 iterations with no gain; the best skill wins (a worse one is reverted).

    python3 00-hq/agents/distill.py --case desk [--max-iter 3] [--trials 3] [--dry-run]
Runs in GitHub Actions (agent-distill.yml) with the free keys. Results: distill/results/<case>-<date>.json, distill/out/.
"""
import json, os, re, sys, time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner as R  # noqa: E402
import autoresearch as A  # noqa: E402
from eval_revise import Counter, clean, route  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "distill")
VERDICTS = ["BROKEN", "MISS", "CLOSE", "MATCH"]
PLAYBOOK_CAP = 2500  # runner.playbook() reads this many characters
WAIT = float(os.environ.get("KL_EVAL_WAIT", 12))
JURY = [(R.GQ, R.GQ_URL, "openai/gpt-oss-120b"), (R.GQ, R.GQ_URL, "qwen/qwen3.8-27b"), (R.GM, R.GM_URL, "gemini-3.5-flash-lite")]
TEACHER = [(R.GQ, R.GQ_URL, "openai/gpt-oss-120b"), (R.GM, R.GM_URL, "gemini-3.5-flash-lite"), (R.GQ, R.GQ_URL, "qwen/qwen3.8-27b")]
JUDGE = ("You compare a TRIAL deliverable with the REFERENCE deliverable a senior analyst wrote for the same TASK and FILES. The "
         "reference is the bar. MATCH = as good as the reference on every acceptance point (you would hand it over instead); CLOSE = "
         "small gaps only; MISS = a wrong or invented fact, a missing required part, a wrong label (e.g. bad news called good), or a "
         "rule broken; BROKEN = off task or mostly invented. Be strict: if you hesitate, pick the lower one. Then the FIRST divergence: "
         "the earliest place the trial goes wrong against the reference, in one line, and one GENERAL instruction that would have "
         "prevented it (no names, numbers or wording from this case). Answer ONLY one line of JSON: "
         '{"verdict":"MATCH|CLOSE|MISS|BROKEN","score":0-10,"divergence":"...","fix":"..."}')
FIXER = ("You improve a SKILL (a playbook an open model follows) so the model's next answers match the REFERENCE. You get the skill, "
         "the task, what 'as good' means, and where the model's trials went wrong first. Write at most 3 NEW lines for the skill, each "
         "general (it must still work tomorrow on a new fact sheet): never a name, number, date or phrase from the reference. Target "
         "the earliest failures. Each line names its section: Steps, Decisions (and why), Don't, or Verify before you say you're done. "
         'Answer ONLY a JSON list: [{"section":"Don\'t","line":"Don\'t ... because ..."}]')


def load_case(name, root=DIR):
    d = os.path.join(root, "cases", name)
    case = json.load(open(os.path.join(d, "case.json"), encoding="utf-8"))
    recipes = {r["key"]: r for r in json.load(open(os.path.join(HERE, "recurring.json"), encoding="utf-8"))["recipes"]}
    rel = os.path.relpath(d, R.ROOT)
    for job in case["jobs"]:
        rec = recipes[job["recipe"]]
        job["task"] = {"id": f"DST-{job['recipe']}", "world": rec["world"], "owner": rec["owner"], "title": rec["title"],
                       "details": rec["details"], "read": [os.path.join(rel, f) for f in case["files"]], "kind": rec.get("kind")}
        job["ref"] = open(os.path.join(d, job["reference"]), encoding="utf-8").read().strip()
    case["dir"], case["name"] = d, name
    return case


def run_checks(job, text):
    """Failed check names (empty = all pass). must / must_not = one regex, must_all = plain strings that must all appear."""
    bad = []
    for c in job.get("checks", []):
        ok = (not c.get("must") or re.search(c["must"], text)) and (not c.get("must_not") or not re.search(c["must_not"], text)) \
            and all(s in text for s in c.get("must_all", []))
        if not ok:
            bad.append(c["name"])
    return bad


def shingles(text, n=6):
    w = re.findall(r"[a-z0-9.%+-]+", text.lower())
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def line_problems(line, case, ref, skill):
    probs = A.check_line(line, skill.splitlines())
    hits = [t for t in case.get("private_terms", []) if t.lower() in line.lower()]
    if hits:
        probs.append(f"names this case ({hits[0]}): the skill must stay general")
    if shingles(line) & shingles(ref):
        probs.append("copies words from the reference: teach the step, don't hand over the answer")
    return probs


def add_lines(skill, lines, case, refs):
    """Insert each allowed line at the end of its section; returns (new skill, refused [(line, why)])."""
    refused = []
    for item in lines[:3]:
        line, sec = str(item.get("line", "")).strip(), str(item.get("section", "")).strip()
        probs = line_problems(line, case, refs, skill)
        heads = [m for m in re.finditer(r"^(Steps|Decisions \(and why\)|Don't|Verify before you say you're done)\s*$", skill, re.M)
                 if m.group(1).lower().startswith(sec.lower()[:4])]
        if not heads:
            probs.append(f"unknown section '{sec}'")
        if probs:
            refused.append((line, "; ".join(probs)))
            continue
        nxt = re.search(r"\n\s*\n", skill[heads[0].end():])
        at = heads[0].end() + (nxt.start() if nxt else len(skill) - heads[0].end())
        new = skill[:at].rstrip("\n") + "\n- " + line.lstrip("- ") + skill[at:]
        if len(new) > PLAYBOOK_CAP:
            refused.append((line, f"skill would pass the {PLAYBOOK_CAP}-character playbook cap"))
            continue
        skill = new
    return skill, refused


def parse_json(text, opener="{"):
    m = re.search(r"\{[\s\S]*\}" if opener == "{" else r"\[[\s\S]*\]", text or "")
    try:
        return json.loads(m.group(0)) if m else None
    except ValueError:
        return None


def judge(job, files, trial, writer, env):
    """Two free judges from other families than the writer; verdict = the stricter one, score = mean."""
    marks = []
    for j in [j for j in JURY if R.family(j[2]) != R.family(writer)][:2]:
        msg = [{"role": "system", "content": JUDGE}, {"role": "user", "content": (
            f"TASK: {job['task']['title']}\n{job['task']['details']}\n\nAS GOOD MEANS:\n- " + "\n- ".join(job["acceptance"])
            + f"\n\nFILES:\n{files[:9000]}\n\nREFERENCE:\n{job['ref']}\n\nTRIAL:\n{trial[:9000]}")}]
        text, _ = R.call([j], msg, env, R.http_post)
        d = parse_json(text)
        if d and str(d.get("verdict", "")).upper() in VERDICTS:
            try:
                marks.append({"judge": j[2], "verdict": d["verdict"].upper(), "score": max(0, min(10, float(d.get("score", 0)))),
                              "divergence": str(d.get("divergence", ""))[:300], "fix": str(d.get("fix", ""))[:300]})
            except (TypeError, ValueError):
                pass
        time.sleep(WAIT)
    if not marks:
        return None
    worst = min(marks, key=lambda m: VERDICTS.index(m["verdict"]))
    return {"verdict": worst["verdict"], "score": round(sum(m["score"] for m in marks) / len(marks), 2),
            "divergence": worst["divergence"], "fix": worst["fix"], "marks": marks}


def trial_run(job, skill, playbook, env):
    """One student run, live-exact: runner.work() with the candidate skill served as the task's playbook."""
    task = clean(job["task"])
    if skill is not None:
        task["playbook"] = playbook
    real = R.playbook
    R.playbook = lambda name, root=R.ROOT: skill if (skill is not None and name == playbook) else real(name, root)
    try:
        res = R.work(task, env, Counter(), models=route(R.task_kind(task)))
    finally:
        R.playbook = real
    if not res or not res.get("draft"):
        return {"error": "no model answered"}
    vigil = R.parse_verdict(res.get("verdict") or "")[0]
    return {"model": res["model"], "draft": res["draft"], "checks_failed": run_checks(job, res["draft"]),
            "vigil": "PASS" if re.match(r"PASS\b", vigil or "", re.I) else "FIX", "vmodel": res.get("vmodel")}


def iteration(case, skill, env, trials, label):
    files = "\n".join(open(os.path.join(case["dir"], f), encoding="utf-8").read() for f in case["files"])
    rows = []
    for job in case["jobs"]:
        for k in range(trials):
            t = trial_run(job, skill, case["playbook"], env)
            time.sleep(WAIT)
            if t.get("draft"):
                t["judged"] = judge(job, files, t["draft"], t["model"], env)
            rows.append({"job": job["recipe"], "trial": k + 1, **t})
            j = t.get("judged") or {}
            print(f"[{label}] {job['recipe']} t{k + 1}: {j.get('verdict', 'n/a')} {j.get('score', '')} "
                  f"checks_failed={t.get('checks_failed')} vigil={t.get('vigil')} writer={t.get('model')}", flush=True)
    scored = [r["judged"] for r in rows if r.get("judged")]
    return {"label": label, "skill": skill, "rows": rows, "judged": len(scored), "trials": len(rows),
            "score": round(sum(s["score"] for s in scored) / len(scored), 2) if scored else None,
            "match": sum(s["verdict"] == "MATCH" for s in scored), "close_or_better": sum(s["verdict"] in ("MATCH", "CLOSE") for s in scored),
            "checks_pass": sum(1 for r in rows if r.get("draft") and not r.get("checks_failed")),
            "vigil_pass": sum(1 for r in rows if r.get("vigil") == "PASS")}


def fix(case, skill, it, env):
    """The free teacher adds up to 3 general lines aimed at the first divergences of this iteration."""
    misses = [f"- {r['job']} trial {r['trial']}: {r['judged']['verdict']}; first divergence: {r['judged']['divergence']}; "
              f"judge's fix: {r['judged']['fix']}" + (f"; failed checks: {', '.join(r['checks_failed'])}" if r.get("checks_failed") else "")
              for r in it["rows"] if r.get("judged") and r["judged"]["verdict"] != "MATCH"]
    if not misses:
        return skill, [], []
    asked = "\n\n".join(f"TASK {j['recipe']}: {j['task']['details']}\nAS GOOD MEANS: " + "; ".join(j["acceptance"]) for j in case["jobs"])
    msg = [{"role": "system", "content": FIXER},
           {"role": "user", "content": f"SKILL:\n{skill}\n\n{asked}\n\nWHERE THE TRIALS WENT WRONG FIRST:\n" + "\n".join(misses[:12])}]
    text, model = R.call(TEACHER, msg, env, R.http_post)
    lines = parse_json(text, "[") or []
    refs = "\n".join(j["ref"] for j in case["jobs"])
    new, refused = add_lines(skill, [x for x in lines if isinstance(x, dict)], case, refs)
    return new, [l for l in new.splitlines() if l not in skill.splitlines()], [{"line": l, "why": w} for l, w in refused]


def main(argv):
    name = argv[argv.index("--case") + 1] if "--case" in argv else "desk"
    max_iter = int(argv[argv.index("--max-iter") + 1]) if "--max-iter" in argv else 3
    trials = int(argv[argv.index("--trials") + 1]) if "--trials" in argv else 3
    case = load_case(name)
    for job in case["jobs"]:  # their rule: a check that fails on the reference is a broken check
        bad = run_checks(job, job["ref"])
        if bad:
            print(f"REFUSED {job['recipe']}: checks fail on the reference: {bad}")
            return 2
    skill0 = open(os.path.join(HERE, "sops", case["playbook"] + ".md"), encoding="utf-8").read()
    if "--dry-run" in argv:
        print(f"case {name}: {len(case['jobs'])} jobs, checks pass on every reference, skill {len(skill0)} chars, "
              f"routes {[m[2] for m in route(R.task_kind(case['jobs'][0]['task']))][:3]}")
        return 0
    env = dict(os.environ)
    R.load_usage("eval")
    hist = [iteration(case, None, env, trials, "baseline (live, no playbook)")]
    best, skill, stale = None, skill0, 0
    for n in range(1, max_iter + 1):
        if not hist[-1]["judged"]:  # 23 Dec run 1: every free judge was at its daily cap, so nothing could be compared
            break
        it = iteration(case, skill, env, trials, f"skill v{n}")
        hist.append(it)
        if best is None or (it["score"] or 0) > (best["score"] or 0):
            best, stale = it, 0
        else:
            stale += 1
            skill = best["skill"]  # revert: the change made it worse or no better
        if it["match"] == it["trials"] or stale >= 2 or n == max_iter:
            break
        skill, added, refused = fix(case, skill, it, env)
        it["added"], it["refused"] = added, refused
        print(f"teacher added {len(added)} line(s), refused {len(refused)}", flush=True)
        if not added:
            break
    base, best = hist[0], best or hist[-1]
    blind = not base["judged"] or not best["judged"]
    summary = {"case": name, "trials_per_job": trials, "iterations": len(hist) - 1,
               **{f"{k}_{p}": it[k] for p, it in (("before", base), ("after", best)) for k in ("score", "match", "close_or_better", "checks_pass", "vigil_pass")},
               "best": best["label"], "trials": best["trials"],
               **({"note": "no free judge answered (daily free quotas used up): no before/after; run again after they reset"} if blind else {})}
    at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    os.makedirs(os.path.join(DIR, "results"), exist_ok=True)
    os.makedirs(os.path.join(DIR, "out"), exist_ok=True)
    with open(os.path.join(DIR, "results", f"{name}-{at[:10]}.json"), "w", encoding="utf-8") as fh:
        json.dump({"at": at, "summary": summary, "iterations": hist}, fh, ensure_ascii=False, indent=1)
    if not blind:
        with open(os.path.join(DIR, "out", case["playbook"] + ".md"), "w", encoding="utf-8") as fh:
            fh.write(best["skill"])
    print("SUMMARY " + json.dumps(summary))
    return 3 if blind else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
