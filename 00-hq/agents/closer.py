#!/usr/bin/env python3
"""Closer (Samapti), 22 Dec 2026: free models close the agents' drafts, so nothing waits for Claude.

Akhil, 22 Dec 2026, on the free fact-check note ("Agent drafts ... 655"): "In this draft 655 problem held on claude".
Every agent draft ended in status "review" ("needs Akhil/Claude review") and only a Claude session or Akhil closed it
(factory.py close). With Claude paused, 270 world drafts piled up. This runs in agents.yml after every world run, on free
models and code checks only, and moves each draft on:

  1 file missing ............................................ rejected
  2 claim problems (facts_check.py: invented price, guarantee, placeholder ...)
                     one-off P0/P1 task, first time ........ back to todo with the FIX list (the writer redoes it once)
                     otherwise ............................. rejected, and the writer's lesson is saved (memory.py)
  3 a newer draft of the same recurring job exists ......... rejected (stale)
  4 public copy (post, page, offer, email ...): the legal team reviews it (team_watch.py)
                     legal found P0/P1 or NEEDS LAWYER ..... rejected with legal's notes
                     legal clear ........................... done ("legal clear"): ready for Akhil's Post/Skip, never posted here
                     recurring and 3 days old, no legal yet  rejected (a daily post past its day; tomorrow's recipe writes a new one)
  5 internal work (research, plans, checks, notes): a free judge from another model family than the writer
                     ACCEPT -> done   DROP -> rejected   FIX -> as in 2
Legal checks whose draft is closed are closed too. Decision briefs (advisory) stay for Akhil; marketing swarm stages stay
with the swarm. Nothing is published, sent, priced or merged here.

Usage: python3 00-hq/agents/closer.py [--max-judge 8] [--dry-run]
"""
import argparse, json, os, re, sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner, facts_check, memory  # noqa: E402

ROOT = runner.ROOT
WORLDS = ["b1", "b3", "b6", "b5", "b4", "b8", "b2", "hq", "b7"]   # money worlds first (review_queue.WORLD_VALUE order)
PUBLIC = re.compile(r"\b(post|posts|page|landing|listing|offer|caption|email|emails|faq|script|ad|ads|reel|thread|newsletter|"
                    r"announcement|pitch|outreach|message|messages|whatsapp|store|description|copy|blog|article|tweet|carousel)\b", re.I)
FINDING = re.compile(r"^\s*(?:[-*]\s*)?(?:\*\*)?(?:\d{1,2}[.)]\s*)?(?:\*\*)?\s*(P[01])\b(?!\s*=)", re.M)   # same as the swarm's
LAWYER = re.compile(r"NEEDS LAWYER\s*[-:]", re.I)
STALE_PUBLIC_DAYS = 3

JUDGE = """You are the Kalpa Labs editor. An agent wrote the draft below for the task below. Decide, for its own purpose
(internal research, plan, check or notes for a one-founder company that sells only after Akhil says go):
ACCEPT = useful as it is, grounded in the files, no invented prices, customers, results or dates, nothing unsafe;
FIX = useful but has a specific mistake that must be fixed first; DROP = not useful, off-task, empty or a duplicate.
Reply with exactly two lines:
VERDICT: ACCEPT|FIX|DROP
REASON: <one plain sentence>

TASK: {title}
DETAILS: {details}

DRAFT:
{draft}"""


def now():
    return datetime.now(timezone.utc)


def load(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return default


def save(path, rows):
    with open(path, "w", encoding="utf-8") as fh:   # same format as runner.py, so diffs stay small
        json.dump(rows, fh, ensure_ascii=False, indent=1)


def age_days(t, at):
    try:
        return (at - datetime.fromisoformat(str(t.get("updated") or t.get("created") or "").replace("Z", "+00:00"))).days
    except ValueError:
        return 0


def is_public(t):
    return bool(t.get("legal_gate") or t.get("kind") == "copy"
                or (t.get("kind") not in ("code", "extract") and PUBLIC.search(t.get("title", ""))))


def draft_body(t, root):
    p = os.path.join(root, t.get("output") or "")
    if not t.get("output") or not os.path.isfile(p):
        return None
    body = open(p, encoding="utf-8").read()
    return body.split("\n", 3)[-1] if body.startswith("# ") else body   # skip the runner's header lines


def legal_state(t, legal_q, root):
    """('none'|'waiting'|'clear'|'blocked', note) for a public draft, read from the legal team's check L-<id>."""
    lt = next((x for x in legal_q if x.get("id") == "L-" + t["id"]), None)
    if not lt:
        return "none", ""
    if lt.get("status") != "review" or not lt.get("output"):
        return "waiting", ""
    p = os.path.join(root, lt["output"])
    text = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    if FINDING.search(text) or (LAWYER.search(text) and not re.search(r"none needed", text, re.I)):
        lines = [ln.strip() for ln in text.splitlines() if FINDING.search(ln) or LAWYER.search(ln)]
        return "blocked", "; ".join(lines)[:240] or "legal found a P0/P1 problem"
    return "clear", ""


def parse_judge(text):
    m = re.search(r"VERDICT:\s*\**\s*(ACCEPT|FIX|DROP)\b", text or "", re.I)
    r = re.search(r"REASON:\s*(.+)", text or "", re.I)
    return (m.group(1).upper() if m else None), (r.group(1).strip()[:240] if r else "")


# 22 Dec 2026: the editor ran on the review route alone (Nemotron, Groq gpt-oss-120b, Gemini 3.8 Flash, Cloudflare). With
# OpenRouter's 50 a day spent, Groq answering 429, Flash at its 20 a day and the Cloudflare token refused (401), 12 judge
# calls closed 2 drafts and 122 waited. These answered on our keys on 18 Dec (PR 117 probe) and have their own free quotas,
# so they back the list up. The writer's family is still never its own judge.
EDITOR_BACKUP = [(runner.GQ, runner.GQ_URL, "qwen/qwen3.8-27b"), (runner.GM, runner.GM_URL, "gemma-4-31b-it"),
                 (runner.GM, runner.GM_URL, "gemma-4-26b-a4b-it"), (runner.GM, runner.GM_URL, "gemini-3.5-flash-lite"),
                 (runner.OR, runner.OR_URL, "nvidia/nemotron-3.5-super-vl:free", 10),
                 # Cloudflare Workers AI free tier (10,000 neurons a day, resets 00:00 UTC; developers.cloudflare.com/workers-ai/
                 # platform/pricing, checked 22 Dec 2026): GLM 4.7 Flash (Zhipu, a Chinese open model) and gpt-oss-20b.
                 (runner.CF, runner.CF_URL, "@cf/zai-org/glm-4.7-flash"), (runner.CF, runner.CF_URL, "@cf/openai/gpt-oss-20b")]


def judge_models(writer=""):
    base = runner.judges_for(writer) if writer else runner.ROUTES["review"]
    fam, have = runner.family(writer) if writer else None, {m[2] for m in base}
    return list(base) + [m for m in EDITOR_BACKUP if m[2] not in have and runner.family(m[2]) != fam]


def judge(t, body, env, post):
    models = judge_models(t.get("model") or "")
    msg = JUDGE.format(title=t.get("title", "")[:200], details=t.get("details", "")[:1200], draft=body[:9000])
    text, model = runner.call(models, [{"role": "system", "content": runner.RULES}, {"role": "user", "content": msg}], env, post)
    verdict, reason = parse_judge(text)
    return verdict, reason, model


def decide(t, q, legal_q, root, at, env, post, budget):
    """(new_status, note, used_judge) for one review task; new_status None = leave it waiting."""
    body = draft_body(t, root)
    if body is None:
        return "rejected", "draft file missing", False
    if t.get("recurring"):
        newer = [x for x in q if x is not t and x.get("recurring") == t["recurring"] and x.get("status") in ("review", "done")
                 and str(x.get("created", "")) > str(t.get("created", ""))]
        if newer:
            return "rejected", f"stale: a newer draft of this recurring job exists ({newer[-1]['id']})", False
    ctx = runner.read_context(t.get("read"), root, runner.MAX_CONTEXT_CAP) + "\n" + t.get("title", "") + "\n" + t.get("details", "")
    issues = facts_check.check(body, ctx, root, kind=t.get("kind") or "")
    if t.get("world") == "b7" or t["id"].startswith("R-b7-"):   # market prices in research notes are data, not sale prices (b7 is never sold)
        issues = [i for i in issues if not i.startswith("price ")]
    if issues:
        return "fix", "claim problems: " + "; ".join(issues[:4]), False
    if is_public(t):
        state, note = legal_state(t, legal_q, root)
        if state == "blocked":
            return "rejected", "legal: " + note, False
        if state == "clear":
            return "done", "legal clear; ready for Akhil's Post/Skip (nothing posted)", False
        if t.get("recurring") and age_days(t, at) >= STALE_PUBLIC_DAYS:
            return "rejected", f"stale: a daily draft {age_days(t, at)} days old that legal never reached; tomorrow's recipe writes a new one", False
        return None, "waiting for the legal team", False
    if budget <= 0:
        return None, "judge budget used up this run", False
    verdict, reason, model = judge(t, body, env, post)
    if verdict == "ACCEPT":
        return "done", f"free editor accepted ({model}): {reason}", True
    if verdict == "DROP":
        return "rejected", f"free editor dropped ({model}): {reason}", True
    if verdict == "FIX":
        return "fix", f"free editor ({model}): {reason}", True
    return None, "no free model answered", "none"


def apply(t, status, note, at):
    """Mutates the task row; returns the status it ended in."""
    stamp = at.strftime("%Y-%m-%dT%H:%M:%SZ")
    note = memory.scrub(" ".join(note.split()))[:300]
    if status == "fix":
        one_off = not t.get("recurring") and t.get("priority") in ("P0", "P1")
        if one_off and not t.get("editor_fix"):
            t.update(status="todo", editor_fix=1, updated=stamp,
                     details=(t.get("details", "") + "\nEDITOR FIX (redo once): " + note)[:4000])
            return "todo"
        status = "rejected"
    t.update(status=status, reviewed=stamp, review_note=note, closed_by="closer (free models)")
    return status


def run(root=ROOT, env=None, post=runner.http_post, max_judge=8, dry=False, at=None):
    env, at = env or {}, at or now()
    legal_path = os.path.join(root, "00-hq/tasks/legal.json")
    legal_q = load(legal_path, [])
    tally, budget, closed_ids, calls = {"done": 0, "rejected": 0, "todo": 0, "waiting": 0}, max_judge, {}, 0
    for w in WORLDS:
        path = os.path.join(root, "00-hq/tasks", w + ".json")
        q = load(path, [])
        changed = False
        for t in sorted((x for x in q if x.get("status") == "review"), key=lambda x: str(x.get("updated") or x.get("created") or "")):
            status, note, used = decide(t, q, legal_q, root, at, env, post, budget)
            calls += bool(used)
            if used == "none":   # every free model refused: the rest of this run would only wait on the same 429s
                budget = 0
            else:
                budget -= used
            if status is None:
                tally["waiting"] += 1
                continue
            end = apply(t, status, note, at)
            tally[end] += 1
            closed_ids[t["id"]] = end
            changed = True
            print(f"  {w} {t['id']}: {end} · {note[:110]}")
            if end == "rejected" and not dry:
                memory.store(w, t["id"], "Editor rejected '" + str(t.get("title", ""))[:120] + "': " + note, root)
        if changed and not dry:
            save(path, q)
    # legal checks of drafts that are now closed (or were closed before) are finished work too
    all_closed = dict(closed_ids)
    for w in WORLDS:
        for t in load(os.path.join(root, "00-hq/tasks", w + ".json"), []):
            if t.get("status") in ("done", "rejected"):
                all_closed.setdefault(t["id"], t["status"])
    lchanged = 0
    for lt in legal_q:
        src = lt.get("source_task") or (lt.get("id", "")[2:] if lt.get("id", "").startswith("L-") else "")
        if lt.get("status") == "review" and src in all_closed and not lt.get("pack"):
            lt.update(status="done", reviewed=at.strftime("%Y-%m-%dT%H:%M:%SZ"), review_note=f"its draft was closed ({all_closed[src]})",
                      closed_by="closer (free models)")
            lchanged += 1
    if lchanged and not dry:
        save(legal_path, legal_q)
    tally["legal_closed"] = lchanged
    tally["judge_calls"] = calls
    return tally


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-judge", type=int, default=8)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    runner.load_usage("closer")   # the free quota is shared with every world's agents
    tally = run(env=dict(os.environ), max_judge=a.max_judge, dry=a.dry_run)
    if not a.dry_run:
        runner.save_usage("closer")
    print("closer:", json.dumps(tally))
    return 0


if __name__ == "__main__":
    sys.exit(main())
