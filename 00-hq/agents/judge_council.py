"""A judges council for the agents' high-stakes drafts (24 Dec 2026, Akhil: "Not only question whole company needs to run
on brain", after "setup andrew karpathy to our company brain"). council.py beside it is the A182 decision council.

Karpathy's llm-council (github.com/karpathy/llm-council, read 24 Dec 2026; no licence file, so this is our own code for the
method) has several models answer, rank each other blind, and a chairman decide. For an agent's draft the answer IS the
judgement, so the council here is three judges from three model families (none from the writer's family: judges favour
their own family), asked in parallel. It passes only when most judges say PASS and none scores the rules below 3; the
fixes of every judge who said FIX are merged into one list (the chairman's job, done in code: 0 extra calls).
Only legal reads, money advice and public copy go to the council (3 calls); every other kind keeps one judge (1 call),
so the free daily quotas go where a wrong PASS would cost money or reputation."""
import re
import statistics
from concurrent.futures import ThreadPoolExecutor

from verdict import MIN_SCORE, SCORE_KEYS, parse_verdict

HIGH_STAKES = {"legal", "advice", "copy"}
ZAI = ("ZAI_API_KEY", "https://api.z.ai/api/paas/v4/chat/completions", "glm-4.7-flash")  # free, about 1,000 a day reported


def panel(judges, env, family, size=3):
    """Up to `size` judges with a key, one per model family, in the judges' own order, Z.ai GLM before OpenRouter (whose
    free 50 calls a day are kept for drafting; Nemotron 3 Ultra :free answered 404 on 24 Dec)."""
    out, fams = [], set()
    for j in [j for j in judges if j[0] != "OPENROUTER_API_KEY"] + [ZAI] + [j for j in judges if j[0] == "OPENROUTER_API_KEY"]:
        f = family(j[2])
        if f not in fams and env.get(j[0]):
            out.append(j)
            fams.add(f)
        if len(out) == size:
            break
    return out


def combine(votes):
    """votes: [(verdict text, model)] -> (one verdict text in Vigil's format, label)."""
    read = [(parse_verdict(t), m) for t, m in votes]
    read = [((v, s), m) for (v, s), m in read if v]
    if not read:
        return (votes[0][0] if votes else None), "council: no readable verdict"
    passes = [m for (v, _), m in read if re.match(r"\s*PASS\b", v, re.I)]
    broke = any(s.get("rules", 5) < MIN_SCORE for (_, s), _ in read)
    scores = {k: int(statistics.median(s[k] for (_, s), _ in read if k in s)) for k in SCORE_KEYS
              if any(k in s for (_, s), _ in read)}
    head = ("SCORES " + " ".join(f"{k}={v}" for k, v in scores.items()) + "\n") if scores else ""
    label = f"council: {', '.join(m for _, m in read)} ({len(passes)} of {len(read)} PASS)"
    if len(passes) * 2 > len(read) and not broke:
        return head + "PASS", label
    fixes = []
    for (v, _), _m in read:
        for line in v.splitlines():
            line = line.strip(" -*\t")
            if line and not re.match(r"(FIX:?|PASS|SCORES)\b", line, re.I) and line.lower() not in (f.lower() for f in fixes):
                fixes.append(line)
    return head + "FIX:\n" + "\n".join(f"- {f}" for f in (fixes or ["the council did not agree this is ready"])[:5]), label


def judge(call, judges, messages, env, post, kind, family):
    """Vigil's verdict: one judge for routine kinds, the council for HIGH_STAKES. Returns (verdict text, judge label)."""
    seats = panel(judges, env, family) if kind in HIGH_STAKES else []
    if len(seats) < 2:
        return call(judges, messages, env, post)
    with ThreadPoolExecutor(len(seats)) as pool:
        votes = [v for v in pool.map(lambda j: call([j], messages, env, post), seats) if v and v[0]]
    if len(votes) < 2:  # a council of one is no council: the usual judge chain decides
        return votes[0] if votes else call(judges, messages, env, post)
    return combine(votes)
