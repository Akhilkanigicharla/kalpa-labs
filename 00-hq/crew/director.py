#!/usr/bin/env python3
"""Brain Director: money-first router and simultaneous Claude <-> Antigravity dispatcher (1 Jan 2027, Akhil: any ask to
Claude or Antigravity runs through the brain, assigns each part to who is best at it, runs both simultaneously with cross-
review, and prioritizes making money safely). Standard library only; zero model calls.

  director.py route --title "..." --next "step" [--world b4] [--files ...] [--urgent 1]   preview best split & money score
  director.py intake ID --title "..." --next "step" [--world b4] [--files ...] [--urgent 1]  save & dispatch both sides
  director.py board  |  director.py run [--dry-run]"""
import argparse, datetime as dt, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "brain")]
import answers as A  # noqa: E402
from crew import ID_RX, busy  # noqa: E402
import private  # noqa: E402

PRE, AT_ONCE, STALL_H = "mission-", 3, 24
WORLD_VALUE = {"b1": 5, "b3": 5, "b2": 3, "b4": 3, "b5": 3, "b8": 3, "b6": 2, "marketing": 2, "hq": 1, "legal": 1, "advisory": 1, "b7": 0}
OTHER = {"claude": "antigravity", "antigravity": "claude", "builder": "antigravity", "team": "claude", "akhil": "claude"}
HUMAN_GATE = re.compile(r"\b(pay (?:for|invoice|bill|now)|spend|billing|card|bank|razorpay key|paypal key|stripe|sign up|"
                        r"create account|open account|legal sign[- ]?off|accept terms|go live|deploy live|publish live|"
                        r"send to customers?|dm customers?|real[- ]?money trade|set secret|rotate secret|api key)\b", re.I)
# A step inside a job that only Akhil may say yes to: the job keeps its builder, who prepares it and stops before that step.
HIS_STEP = re.compile(r"\b(?:(?:buy|purchase|subscribe to|donate)\b(?! (?:buttons?|paths?|flows?|pages?|clicks?|boxe?s?)\b)|(?:re)?publish|deploy(?! previews?\b)|"
                      r"merg(?:e|ing)\b(?! conflicts?\b)|(?:delete|wipe|drop) (?:the|all|every|old)|deposit|withdraw|transfer|"
                      r"(?:put|move|add|send) (?:rs\.?|₹|\$|€)? ?[\d,]+|(?:create|open|register|set up|make) (?:an?|the|our|his)? ?(?:\w+ )?(?:accounts?|products?)|"
                      r"(?:raise|lower|change|cut|set) .{0,40}(?:price|[₹$€] ?\d)|(?:post|share|announce|upload|submit|send)\b.{0,60}\b(?:telegram|instagram|facebook|"
                      r"youtube|linkedin|twitter|reddit|whatsapp|store|public|channels?)|(?:e-?mail|message|dm|text|call|write to|contact|whatsapp)\b.{0,30}\b(?:buyers?|customers?|"
                      r"prospects?|leads|clients?|sellers?|strangers|people|channels|owners?))", re.I)
OWN_LANE = re.compile(r"\bgold\b|trading|07-trading", re.I)   # gold's check is blind and its work has its own lane (review_asks.py does the same)
HELD = re.compile(r"^\W*(held|on hold|parked|paused)\b", re.I)
RESTRICTED_PATH = (".github/workflows/", "07-trading/", "00-hq/autoship/policy.json", "00-hq/site/netlify/functions/_apps/catalog.json")
RESTRICTED_TEXT = re.compile(r"\b(price|pricing|checkout|payment|razorpay|paypal|refund|legal|privacy|terms|workflow|07-trading|live site|secret)\b", re.I)
MONEY_HIGH = re.compile(r"\b(checkout|buy button|payment|pay\b|price|pricing|sales?|revenue|conversion|refund|cart|unlock|pro plan|monetiz|earn|money)\b", re.I)
MONEY_MID = re.compile(r"\b(launch|store|chrome web store|seo|traffic|leads?|outreach|landing|signup|onboard|funnel|promo|marketing|demo|buyer)\b", re.I)
MONEY_LOW = re.compile(r"\b(fix|bug|fault|broken|crash|test|reliable|speed|perf|timeout)\b", re.I)
AG_BEST = re.compile(r"\b(ui|ux|css|html|layout|390 ?px|tap sweep|mobile|visual|browser|playwright|design|ui-155|chrome extension|"
                     r"audit|review|red[- ]?team|pentest|loophole|security check|competitor|research|benchmark|paper|verify)\b", re.I)
TEAM_BEST = re.compile(r"\b(draft copy|blog post|reel script|caption|translat|telugu copy|hindi copy|social post|outreach list|lead list|content calendar)\b", re.I)
PR_RX = re.compile(r"\b(?:PR|pull request|#)\s*(\d{1,6})\b", re.I)
COMMIT_RX = re.compile(r"\b(?:commit|sha|at)\s+([0-9a-f]{7,40})\b", re.I)
NEVER = ("Never without Akhil's yes: spend money, open accounts, change prices/secrets/legal/live site, post publicly, "
         "message customers, real-money trades, or merge.")


def _when(text):
    return dt.datetime.fromisoformat(str(text).replace("Z", "+00:00")) if text else None


def _clean(title, next_steps):
    return str(title or "").strip(), [str(s).strip() for s in (next_steps or ()) if str(s).strip()]


def _restricted(text, files, world=""):
    if str(world or "").lower() in ("b7", "legal"):
        return True
    norm = [str(f).lstrip("./") for f in (files or ())]
    return any(f.startswith(RESTRICTED_PATH) for f in norm) or bool(RESTRICTED_TEXT.search(text))


def money_score(title, next_steps=(), world="", files=(), urgent=2):
    """Deterministic revenue priority score: higher means closer to cash in the bank."""
    t, steps = _clean(title, next_steps)
    blob, u, w = f"{t} {' '.join(steps)} {' '.join(str(f) for f in (files or ()))}", max(1, min(3, int(urgent or 2))), str(world or "").lower()
    score = WORLD_VALUE.get(w, 1) + (4 - u) * 2
    reasons = [f"world {w}={WORLD_VALUE.get(w, 1)}"] if world else []
    if MONEY_HIGH.search(blob):
        score += 6; reasons.append("direct revenue/checkout")
    elif MONEY_MID.search(blob):
        score += 4; reasons.append("growth/launch/sales")
    elif MONEY_LOW.search(blob) and WORLD_VALUE.get(w, 0) >= 2:
        score += 2; reasons.append("reliability on earning world")
    reasons.append(f"urgent {u}")
    return score, ", ".join(reasons)


def classify(title, next_steps=(), files=(), world="", has_spec=False, urgent=2, owner=""):
    """Assigns the best primary worker AND simultaneous opposite partner/reviewer, respecting safety boundaries. owner: whoever
    already holds the job keeps it; only the partner is new."""
    t, steps = _clean(title, next_steps)
    blob = f"{t} {' '.join(steps)}"
    score, why_money = money_score(t, steps, world, files, urgent)
    restricted = _restricted(blob, files, world)
    needs_akhil = bool(HUMAN_GATE.search(blob) or HIS_STEP.search(blob) or restricted)
    if HUMAN_GATE.search(blob):
        primary, why = "akhil", "requires Akhil's decision/account/go; Claude prepares the ready-to-tap pack"
        p_role, r_role = "Review the prepared pack and tap Yes/No (human-only gate).", "Prepare minimal draft, proof & checklist in a draft PR so Akhil only taps Yes/No."
    elif restricted:
        primary, why = "claude", "restricted money/workflow/trading/legal/live scope (Antigravity reviews only)"
        p_role = "Build on a branch with tests and open a PR; reply in this thread with PR# and commit SHA."
        r_role = "Simultaneously prepare adversarial attack checklist & edge-case tests; review the PR with the 5-line proof."
    elif has_spec:
        primary, why = "builder", "scoped task with spec; free builder saves Claude & Antigravity quota"
        p_role, r_role = "Execute spec with passing tests and open a draft PR.", "Review builder's draft PR with the 5-line proof; escalate to Claude after 2 failures."
    elif TEAM_BEST.search(blob) and world:
        primary, why = "team", "draft/copy/list work belongs to free agent teams (CLAUDE.md rule 11)"
        p_role, r_role = "Produce draft in the world's team queue.", "Audit draft for factual accuracy, pricing/legal compliance, and conversion clarity."
    elif AG_BEST.search(blob):
        primary, why = "antigravity", "UI/browser/audit/research/red-team task fits Antigravity best"
        p_role = "Build or audit on branch ag/<id> with tests (Worked-by: antigravity) and open a draft PR; post PR# and SHA here."
        r_role = "Simultaneously build restricted/backend glue and prepare integration/security review; review PR with the 5-line proof."
    else:
        primary, why = "claude", "core architecture/backend/system task fits Claude best"
        p_role = "Build on a branch with tests and open a PR; post PR# and commit SHA in this thread."
        r_role = "Simultaneously design adversarial tests and loophole checks; review Claude's PR with the 5-line proof."
    if owner in ("claude", "antigravity") and owner != primary:
        primary, why = owner, f"{owner} already holds this job"
        p_role = "Carry on with your own job; post the PR# and commit SHA in this thread."
        r_role = "Look for the loopholes in it while it is built, then review the PR with the 5-line proof."
    return {"primary": primary, "partner": OTHER[primary], "primary_role": p_role, "partner_role": r_role,
            "needs_akhil": needs_akhil, "money_score": score, "why": f"{why} ({why_money})"}


def _validate(ask_id, title, next_steps, files):
    t, steps = _clean(title, next_steps)
    bad = ([] if ID_RX.match(str(ask_id or "")) else ["id must hold only letters, numbers and hyphens (2-49 chars)"])
    if not t or not steps:
        bad.append("need both title and at least one next step")
    bad += [f"unsafe file path: {f}" for f in (files or ()) if str(f).startswith("/") or ".." in str(f).split("/")]
    hits = private.found(json.dumps({"id": ask_id, "title": t, "next": steps, "files": list(files or ())}, ensure_ascii=False))
    if hits:
        bad.append(f"private data refused on public branch: {', '.join(hits)}")
    return bad, t, steps


def _mission_body(role_label, ask_id, title, steps, plan, files, peer):
    fl, nxt = (", ".join(str(f) for f in files) if files else "see task")[:300], ("; ".join(steps[:3]))[:400]
    gate = " | Akhil gate: YES (prepare it, then stop before the step that needs his own yes)." if plan["needs_akhil"] else ""
    role = plan["primary_role"] if role_label == "PRIMARY" else plan["partner_role"]
    return (f"[{role_label}] Mission {ask_id} (money_score={plan['money_score']}): {title[:240]}\n"
            f"Why this split: {plan['why'][:260]}. Parallel partner: {peer}.{gate}\nFiles: {fl}\nNext: {nxt}\nYour job: {role}\n{NEVER}")[:1950]


def _already_sent(msgs, thread, to, kind="ask", marker=""):
    return any(m.get("thread") == thread and m.get("to") == to and m.get("kind") == kind and (not marker or marker in str(m.get("body") or "")) for m in msgs)


def intake(root, bridge, open_work, ask_id, title, next_steps, world="", files=(), urgent=2, branch="", pr=0, has_spec=False, check_claims=True, now=None, owner=""):
    """Single Brain entry door: validates, scores by money, preserves existing job fields, dispatches primary + partner."""
    bad, t, steps = _validate(ask_id, title, next_steps, files)
    if bad:
        return None, bad
    if check_claims and files and (held := busy(root, list(files), mine=ask_id)):
        return None, held
    plan = classify(t, steps, files, world, has_spec=has_spec, urgent=urgent, owner=owner)
    thread, stamp = PRE + ask_id, (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds")
    patch = {"id": ask_id, "title": t, "next": steps, "waits": plan["primary"], "status": "open", "touched": stamp, "world": world,
             "money_score": plan["money_score"], "partner": plan["partner"], "needs_akhil": plan["needs_akhil"],
             "director": {"why": plan["why"], "thread": thread}, **({"pr": int(pr)} if pr else {}), **({"files": list(files)} if files else {})}
    if ow_bad := open_work.problems(patch, root):
        return None, ow_bad
    open_work.write(root, ask_id + ".json", lambda old: {**(old or {}), **patch, "at": (old or {}).get("at") or stamp}, f"open work: director {ask_id}")
    msgs, sent = bridge.everything(root), []
    for who, label, peer in ((plan["primary"], "PRIMARY", plan["partner"]), (plan["partner"], "PARTNER", plan["primary"])):
        if who not in ("claude", "antigravity") or _already_sent(msgs, thread, who, "ask", f"[{label}]"):
            continue
        msg, err = bridge.send(root, "brain", who, "ask", _mission_body(label, ask_id, t, steps, plan, files, peer),
                               thread=thread, job=ask_id, pr=int(pr or 0), branch=branch, next_steps=steps[:3])
        if err:
            return None, err
        sent.append(msg["id"])
    return {"plan": plan, "thread": thread, "sent": sent}, []


def _parse_intake(body):
    lines = [ln.strip() for ln in str(body or "").splitlines() if ln.strip()]
    f = {k.strip().lower(): v.strip() for ln in lines for k, sep, v in [ln.partition(":")] if sep and k.strip().lower() in ("title", "next", "world", "files", "urgent")}
    title = f.get("title") or (lines[0][:140] if lines else "")
    nxt = [x.strip() for x in f.get("next", "").split(";") if x.strip()] or ([lines[1][:140]] if len(lines) > 1 else [title])
    return title, nxt, f.get("world", ""), [x.strip() for x in f.get("files", "").split(",") if x.strip()], int(f["urgent"]) if f.get("urgent", "").isdigit() else 2


def _latest_pr_ref(msgs, thread, primary, pulls):
    ask_id = thread[len(PRE):]
    for m in reversed(msgs):
        if m.get("thread") == thread and m.get("from") == primary and m.get("kind") in ("reply", "handoff", "status"):
            pr = int(m.get("pr") or 0) or (int(h.group(1)) if (h := PR_RX.search(str(m.get("body") or ""))) else 0)
            sha = str(m.get("commit") or "") or (h.group(1)[:9] if (h := COMMIT_RX.search(str(m.get("body") or ""))) else "")
            if pr or sha:
                return pr, sha
    for p in pulls if isinstance(pulls, list) else []:
        if ask_id.lower() in str((p.get("head") or {}).get("ref") or "").lower() or ask_id.lower() in str(p.get("title") or "").lower():
            return int(p.get("number") or 0), str((p.get("head") or {}).get("sha") or "")[:9]
    return 0, ""


def run(root, bridge, open_work, now, pulls=None, paused=False):
    """Autonomous Brain Director heartbeat (twice an hour, no model): intake -> money-ranked dual dispatch -> cross-review -> stall alert."""
    if paused:
        return []
    msgs, did = bridge.everything(root), []
    for m in msgs:
        t = str(m.get("thread") or "")
        if m.get("to") == "brain" and m.get("kind") == "ask" and t.startswith(PRE) and "brain" not in m.get("acked_by", []):
            ask_id = t[len(PRE):]
            title, nxt, world, files, urg = _parse_intake(m.get("body"))
            res, bad = intake(root, bridge, open_work, ask_id, title, nxt, world=world, files=files, urgent=urg,
                              branch=m.get("branch", ""), pr=int(m.get("pr") or 0), check_claims=False, now=now)
            if res:
                bridge.ack(root, m["id"], "brain", f"routed: {res['plan']['primary']} + {res['plan']['partner']}")
                did.append(f"intake {ask_id}: {res['plan']['primary']} + {res['plan']['partner']} (score {res['plan']['money_score']})")
            else:
                did.append(f"intake {ask_id} refused: {'; '.join(bad)}")
    jobs = [j for j in open_work.items(root) if isinstance(j, dict) and j.get("id") and open_work.started(j) and not HELD.search(str(j.get("title") or ""))
            and not OWN_LANE.search(json.dumps([j["id"], j.get("title"), j.get("next"), j.get("files")]))]
    scored = sorted(jobs, key=lambda j: (-money_score(j.get("title"), j.get("next"), j.get("world", ""), j.get("files", ()), 2)[0], str(j.get("at"))))
    msgs = bridge.everything(root)
    active = sum(1 for j in scored if any(m.get("thread") == PRE + j["id"] and m.get("from") == "brain" and m.get("kind") == "ask" and not m.get("acked_by") for m in msgs))
    for j in scored:
        jid, thread = j["id"], PRE + j["id"]
        plan = classify(j.get("title"), j.get("next"), j.get("files", ()), j.get("world", ""), bool(j.get("spec")))
        primary = j.get("waits") if j.get("waits") in OTHER else plan["primary"]
        partner = OTHER[primary] if (j.get("partner") or plan["partner"]) == primary else (j.get("partner") or plan["partner"])
        has_mission = any(m.get("thread") == thread and m.get("from") == "brain" and m.get("kind") == "ask" for m in msgs)
        if not has_mission and primary in ("claude", "antigravity") and active < AT_ONCE:
            res, _ = intake(root, bridge, open_work, jid, j.get("title"), j.get("next"), world=j.get("world", ""),
                            files=j.get("files", ()), pr=int(j.get("pr") or 0), has_spec=bool(j.get("spec")), check_claims=False, now=now, owner=primary)
            if res:
                active += 1
                did.append(f"dispatched {jid}: {res['plan']['primary']} + {res['plan']['partner']} (score {res['plan']['money_score']})")
                msgs = bridge.everything(root)
            continue
        if not has_mission:
            continue
        pr_no, sha = _latest_pr_ref(msgs, thread, primary, pulls)
        tag = f"CROSS-REVIEW {pr_no or sha}"
        if (pr_no or sha) and partner in ("claude", "antigravity") and not _already_sent(msgs, thread, partner, "review_note", tag):
            note = f"[{tag}] {primary} submitted PR #{pr_no or '?'} ({sha or 'latest'}) for {jid}. Attack it, run tests, and reply in this thread with the five lines:\n{A.FORM}"
            if bridge.send(root, "brain", partner, "review_note", note, thread=thread, job=jid, pr=pr_no, commit=sha)[0]:
                did.append(f"cross-review {jid} -> {partner} (PR {pr_no or sha})"); msgs = bridge.everything(root)
        t_msgs = [m for m in msgs if m.get("thread") == thread]
        last_at = max((_when(m.get("at")) for m in t_msgs if _when(m.get("at"))), default=None)
        recent_alert = any(m.get("kind") == "alert" and _when(m.get("at")) and (now - _when(m["at"])).total_seconds() < STALL_H * 3600 for m in t_msgs)
        if plan["money_score"] >= 8 and last_at and (now - last_at).total_seconds() >= STALL_H * 3600 and not recent_alert:
            if bridge.send(root, "brain", "any", "alert", f"Stalled high-money mission {jid} (score {plan['money_score']}, >{STALL_H}h quiet): {str(j.get('title', ''))[:120]}", thread=thread, job=jid)[0]:
                did.append(f"stalled alert {jid}"); msgs = bridge.everything(root)
    return did


def board(root, open_work):
    rows = sorted(((p["money_score"], j["id"], j.get("waits") or p["primary"], j.get("partner") or p["partner"], p["needs_akhil"], str(j.get("title", ""))[:70])
                   for j in open_work.items(root) for p in [classify(j.get("title"), j.get("next"), j.get("files", ()), j.get("world", ""), bool(j.get("spec")))]),
                  key=lambda x: (-x[0], x[1]))
    return "\n".join(f"[{sc:2d}] {jid} | primary={pri} | partner={par}{' | AKHIL-GATE' if ak else ''} | {title}" for sc, jid, pri, par, ak, title in rows) or "No open missions."


def main(argv=None):
    import bridge, open_work
    p = argparse.ArgumentParser(description="Brain Director: money-first simultaneous Claude <-> Antigravity dispatcher")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("route", "intake"):
        s = sub.add_parser(name)
        if name == "intake":
            s.add_argument("id")
        s.add_argument("--title", required=True); s.add_argument("--next", nargs="+", required=True)
        s.add_argument("--world", default=""); s.add_argument("--files", nargs="*", default=[])
        s.add_argument("--urgent", type=int, default=2, choices=(1, 2, 3)); s.add_argument("--pr", type=int, default=0); s.add_argument("--branch", default="")
    sub.add_parser("board"); sub.add_parser("run").add_argument("--dry-run", action="store_true")
    a = p.parse_args(argv)
    if a.cmd == "route":
        print(json.dumps(classify(a.title, a.next, a.files, a.world, urgent=a.urgent), indent=2)); return 0
    if a.cmd == "board":
        print(board(ROOT, open_work)); return 0
    if a.cmd == "intake":
        res, bad = intake(ROOT, bridge, open_work, a.id, a.title, a.next, world=a.world, files=a.files, urgent=a.urgent, branch=a.branch, pr=a.pr)
        print("\n".join("- " + b for b in bad) if bad else json.dumps(res, indent=2)); return 1 if bad else 0
    if a.dry_run:
        print(board(ROOT, open_work)); return 0
    did = run(ROOT, bridge, open_work, dt.datetime.now(dt.timezone.utc))
    print("\n".join(did) if did else "nothing to dispatch"); return 0


if __name__ == "__main__":
    sys.exit(main())
