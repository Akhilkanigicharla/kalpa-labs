#!/usr/bin/env python3
"""Kalpa money scout (A583, 23-24 Dec 2026): a loop that keeps finding ways to earn, worldwide, and learns from results.

Akhil, 23 Dec 2026: "our agent need to come up with ideas like this to earn money ... a sample which I given for self
improving" and "use all the agents". Every 30 minutes (Oracle timer -> money-scout.yml; a new reel note starts it too):

  1 SCOUT     Trend scout reads only what is new: GitHub, Hacker News, Reddit, Hugging Face, arXiv, Akhil's reels (sources.py)
  2 CHECK     every source link must open (no placeholder or internal hosts: two old ideas cited internal.kalpa.com)
  3 CARD      Idea generator names the money idea (free models, no numbers or links from the model) (cards.py)
  4 SCORE     demand, revenue proof, competition, cost, fit, proof, in code; law blocks; copyleft = idea only (score.py)
  5 GATE      >= 3 working sources and a high score: the stage-gate pipeline (00-hq/agents/org/pipeline.py) opens it;
              R&D reviewer signs G0 with the score, Fact checker signs G1 with the 3 links (four eyes, audit trail)
  6 HAND OFF   G2 tasks go to the agent queues: Revenue modeller, FP&A (cost, break-even), Legal (Vidhi), Experiment
              designer (success number + kill rule) and the world's Product manager; Akhil gets one card: Build / Skip
  7 BUILD     his Build tap signs G2 and gives the Prototype engineer (Forge) the build; review, QA, security and release
              follow the normal gates; G8 is always Akhil
  8 MEASURE   14 days after the build starts: the world's real sales (money.json, from the checkout records) against the
              number when it started
  9 LEARN     results tune the score weights and each source's reading budget (weights.json); every result becomes a lesson
              in the agents' shared memory, so all agents read past wins and losses before building
A live view goes to 00-hq/status/money-scout.json (CEO Room "Idea pipeline"). Hot finds reach Akhil on Telegram at once.
Never: posts, payments, accounts, emails or any message to anyone but Akhil's private chat. Free models only.

  python3 scout.py run [--offline] [--now ISO]    python3 scout.py recheck    python3 scout.py products
"""
import argparse, json, os, re, sys, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import cards, score as S, sources  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "00-hq", "agents", "org"))
CFG = json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8"))
LEDGER, WEIGHTS, TAPS = (os.path.join(HERE, f) for f in ("ideas.json", "weights.json", "taps.json"))
DASH = os.path.join(ROOT, "00-hq", "status", "money-scout.json")
PLAN_SCORE, HOT_SCORE, RESEARCH = 55, 70, 6  # RESEARCH: ideas searched for more evidence per run
PM = {"b3": "product-pm-kits", "b4": "product-pm-extensions", "b1": "product-pm-botbhai", "b2": "product-pm-apps",
      "b8": "product-pm-apps", "b6": "product-pm-api", "hq": "product-pm-api", "b5": "product-pm-apps", "b7": "product-pm-api"}
HANDOFF = [  # (role, queue, owner name the runner knows, playbook, what to do)
    ("rnd-revenue-modeller", "hq", "Ganaka", "research-synthesist", "the expected-revenue case from the quoted prices and the demand numbers only"),
    ("fin-fpa", "hq", "Ganit", None, "cost to run on Kalpa's free stack, price, and break-even; say plainly where data is missing"),
    ("legal-compliance", "legal", "Vidhi", "legal-reviewer", "the legal read: consumer law, advertising rules, data protection (DPDP, GDPR), licence of any code"),
    ("rnd-experiment", "hq", "Guru", "business-strategist", "the smallest test, its success number in 14 days and the kill rule, set before the test"),
]


def load(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return default


def save(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


def free_models(msgs):
    sys.path.insert(0, os.path.join(ROOT, "00-hq", "agents"))
    import runner  # noqa: PLC0415  the agents' free model chain (Groq, OpenRouter free, Gemini) and daily caps
    return runner.call(runner.MODELS, msgs, os.environ, runner.http_post)[0]


def telegram(env, text, buttons=None):
    tok, chat = env.get("MARKETING_BOT_TOKEN") or env.get("TELEGRAM_BOT_TOKEN"), env.get("CEO_CHAT_ID")
    if not (tok and chat):
        print("TELEGRAM (not sent, no token or chat):", text[:300])
        return
    body = {"chat_id": chat, "text": text[:4000], "link_preview_options": {"is_disabled": True},
            **({"reply_markup": {"inline_keyboard": [buttons]}} if buttons else {})}
    req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", json.dumps(body).encode(), {"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=30).read()


def merge(ledger, ideas, now):
    """New ideas get an id; ideas that match one already in the ledger add their finds to it. Returns the touched ids."""
    touched = []
    for idea in ideas:
        w = cards.words(idea["concept"])
        hit = next((k for k, v in ledger["ideas"].items() if w and len(w & cards.words(v["concept"])) / len(w | cards.words(v["concept"])) >= 0.5), None)
        if hit:
            have = {f["url"] for f in ledger["ideas"][hit]["finds"]}
            ledger["ideas"][hit]["finds"] += [f for f in idea["finds"] if f["url"] not in have]
            ledger["ideas"][hit]["lookalikes"] += idea["lookalikes"]
        else:
            ledger["next_id"] = ledger.get("next_id", 0) + 1
            hit = f"MS{ledger['next_id']:04d}"
            f0 = idea["finds"][0]
            ledger["ideas"][hit] = {"id": hit, "concept": idea["concept"], "finds": idea["finds"], "lookalikes": idea["lookalikes"],
                                    "who_pays": f0.get("who_pays", ""), "how_earns": f0.get("how_earns", ""), "kalpa_angle": f0.get("kalpa_angle", ""),
                                    "stage": "new", "found": now.isoformat()}
        it = ledger["ideas"][hit]
        it["money_quote"] = it.get("money_quote") or next((q for q in (S.money_quote(f["text"]) for f in it["finds"]) if q), "")
        touched.append(hit)
    return touched


def research(ledger, get, env, now, limit=RESEARCH):
    """Market validator step: ideas that score well but stand on fewer than 3 working sources get a search for more
    (GitHub + Hacker News sharing their words, links opened in code). Each idea is researched at most once a day."""
    import existing  # noqa: PLC0415
    todo = sorted((v for v in ledger["ideas"].values() if v["stage"] == "watch" and v.get("features", {}).get("proof", 0) < 1
                   and v.get("researched", "") < (now - timedelta(days=1)).isoformat()), key=lambda v: -v.get("score", 0))[:limit]
    for it in todo:
        have = {f["url"] for f in it["finds"]}
        it["finds"] += [f | {"ok": True, "via": "research"} for f in existing.evidence(it["concept"], get, env, now) if f["url"] not in have]
        it["researched"] = now.isoformat()
    return [v["id"] for v in todo]


def task(world, role, owner, playbook, title, details, now, tid):
    path = os.path.join(ROOT, "00-hq", "tasks", world + ".json")
    q = load(path, [])
    if any(t.get("id") == tid for t in q):
        return None
    q.append({"id": tid, "world": world, "priority": "P1", "owner": owner, "role": role, **({"playbook": playbook} if playbook else {}),
              "title": title, "details": details + " Use only the sources listed; mark anything you cannot check as UNVERIFIED. A draft for review; "
              "nothing is published, bought or sent.", "status": "todo", "read": ["00-hq/money-scout/ideas.json"],
              "created": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "from": "money-scout"})
    save(path, q)
    return tid


def hand_off(it, pipe, now):
    """G0 + G1 signed in code with evidence, then the G2 tasks for five roles. Returns the task ids."""
    links = [f["url"] for f in it["finds"] if f.get("ok")]
    pipe.open_item(it["id"], it["concept"][:120], "rnd-trend-scout", it["world"], "money-scout", rice=it["score"], sources=links)
    pipe.sign(it["id"], "rnd-gate", "go", f"money scout score {it['score']} with {json.dumps(it['features'])}")
    pipe.sign(it["id"], "content-fact-checker", "go", links)
    facts = (f"Idea {it['id']}: {it['concept']}. Who pays: {it['who_pays'] or 'unknown'}. How it earns: {it['how_earns'] or 'unknown'}. "
             f"Quoted from a source: {it['money_quote'] or 'none (unproven)'}. Sources: {' '.join(links[:6])}.")
    done = []
    for role, queue, owner, play, what in HANDOFF:
        done.append(task(queue, role, owner, play, f"{it['id']} money idea: {what.split(':')[0][:60]}", f"{facts} Write {what}.", now, f"{it['id']}-{role}"))
    done.append(task(it["world"], PM.get(it["world"], "product-pm-api"), "Disha", "product-manager", f"{it['id']} spec: {it['concept'][:60]}",
                     f"{facts} Write the spec: who it is for, acceptance criteria, risks, and how it fits Kalpa's existing products.", now, f"{it['id']}-spec"))
    return [d for d in done if d]


def apply_taps(ledger, pipe, now, path=None):
    """Akhil's Build / Skip taps (ms: buttons, saved by ms_taps.py through the marketing autopilot)."""
    taps = load(path or TAPS, {"taps": []})["taps"]
    mark = ledger.get("tap_mark", "")
    for t in sorted((t for t in taps if t["at"] > mark), key=lambda t: t["at"]):
        it = ledger["ideas"].get(t["id"])
        if it and it["stage"] == "planned":
            if t["a"] == "y":
                pipe.sign(it["id"], "product-gate", "go", f"spec tasks handed off; Akhil tapped Build {t['at']}")
                task(it["world"], "rnd-prototype", "Forge", None, f"{it['id']} build the smallest test: {it['concept'][:60]}",
                     f"Build the smallest working version of {it['concept']} as the experiment designer's plan says "
                     f"(00-hq/tasks/hq.json task {it['id']}-rnd-experiment). On a branch, free tools only.", now, f"{it['id']}-build")
                it.update(stage="building", build_at=now.isoformat(), baseline=world_sales(it["world"]))
            elif t["a"] == "n":
                pipe.sign(it["id"], "product-gate", "kill", f"Akhil tapped Skip {t['at']}")
                it["stage"] = "skipped"
        mark = max(mark, t["at"])
    ledger["tap_mark"] = mark


def world_sales(world):  # sales in the last 30 days for one world, from the checkout records (ceo_autopilot.py -> money.json)
    return int(load(os.path.join(ROOT, "00-hq", "status", "money.json"), {}).get("money", {}).get("by_world30", {}).get(world, 0) or 0)


def measure(ledger, now, lessons):
    """Ideas built at least measure_days ago: won if the world's sales went up. Each result is a lesson for every agent."""
    out = []
    for it in ledger["ideas"].values():
        if it["stage"] == "building" and now - datetime.fromisoformat(it["build_at"]) >= timedelta(days=CFG["measure_days"]):
            after = world_sales(it["world"])
            won = after > it.get("baseline", 0)
            it.update(stage="won" if won else "lost", result={"metric": f"{it['world']} sales in 30 days", "before": it.get("baseline", 0), "after": after, "won": won})
            out.append({"won": won, "features": it["features"], "sources": {f["source"] for f in it["finds"]}})
            lessons(it["world"], it["id"], f"money idea '{it['concept']}' {'earned' if won else 'did not earn'} in {CFG['measure_days']} days "
                    f"(sales {it.get('baseline', 0)} -> {after}); score was {it['score']} with {it['features']}")
    return out


def lesson(world, item, text):
    sys.path.insert(0, os.path.join(ROOT, "00-hq", "agents"))
    import memory  # noqa: PLC0415  the same lesson memory every agent reads before building (A171)
    try:
        memory.store(world, item, text, ROOT)
    except Exception as e:  # noqa: BLE001  a lesson that can't be saved never stops the loop
        print("lesson not saved:", type(e).__name__)


def dashboard(ledger, weights, budgets_now, notes, now):
    ideas = sorted(ledger["ideas"].values(), key=lambda i: -i.get("score", 0))
    stages = ["new", "watch", "planned", "building", "launched", "won", "lost", "skipped", "blocked"]
    out = {"at": now.isoformat(), "funnel": {"found": len(ledger.get("seen", [])), "ideas": len(ideas),
           **{s: sum(1 for i in ideas if i["stage"] == s) for s in stages}},
           "ideas": [{k: i.get(k) for k in ("id", "concept", "world", "score", "features", "stage", "money_quote", "who_pays", "how_earns",
                                              "blocked_why", "licence_note", "result", "hot")} |
                     {"sources": [{"source": f["source"], "url": f["url"], "title": f["title"][:120], "ok": f.get("ok", False)} for f in i["finds"][:8]]}
                     for i in ideas[:60]],
           "sources": [{"name": k, "budget": budgets_now.get(k), **ledger.get("stats", {}).get(k, {})} for k in CFG["sources"]],
           "weights": weights, "notes": notes[-20:]}
    save(DASH, out)
    return out


def run(a, env=os.environ, ask=free_models, get=sources.http, send=telegram, pipe=None):
    import pipeline  # noqa: PLC0415
    now = datetime.fromisoformat(a.now) if a.now else datetime.now(timezone.utc)
    pipe = pipe or pipeline.Pipeline()
    ledger = load(LEDGER, {"ideas": {}, "seen": [], "stats": {}})
    weights, budgets_now, wdoc = S.load_weights(CFG, WEIGHTS)
    apply_taps(ledger, pipe, now)
    finds, notes = ([], ["offline: no sources read"]) if a.offline else sources.scout(CFG["sources"], budgets_now, now, get, env)
    seen = set(ledger["seen"])
    finds = [f for f in finds if f["url"] not in seen]
    for f in finds:  # finds come from the sources' own APIs, never from a model: check the address is real, not a placeholder
        f["ok"] = True if f["source"] == "reels" else S.link_ok(f["url"])[0]
        st = ledger.setdefault("stats", {}).setdefault(f["source"], {"finds": 0, "planned": 0, "wins": 0})
        st["finds"] += 1
    ledger["seen"] = (ledger["seen"] + [f["url"] for f in finds])[-6000:]
    touched = merge(ledger, cards.group(cards.make_cards(finds, ask)), now) if finds else []
    for k in touched + [k for k, v in ledger["ideas"].items() if v["stage"] in ("new", "watch")]:  # score first, then research
        ledger["ideas"][k].update(S.score(ledger["ideas"][k], CFG, weights))
        if ledger["ideas"][k]["stage"] == "new" and ledger["ideas"][k]["score"] >= PLAN_SCORE:
            ledger["ideas"][k]["stage"] = "watch"
    touched += [] if a.offline else research(ledger, get, env, now)
    hot = []
    for k in set(touched) | {k for k, v in ledger["ideas"].items() if v["stage"] in ("new", "watch")}:
        it = ledger["ideas"][k]
        it.update(S.score(it, CFG, weights))
        if it["blocked_why"]:
            it["stage"] = "blocked"
        elif it["stage"] in ("new", "watch"):
            ready = it["features"]["proof"] >= 1 and it["score"] >= PLAN_SCORE and it["features"]["cost"] > 0
            it["stage"] = "planned" if ready else ("watch" if it["score"] >= PLAN_SCORE else "new")
            if ready:
                it["tasks"] = [] if a.dry_run else hand_off(it, pipe, now)
                for f in it["finds"]:
                    ledger["stats"].setdefault(f["source"], {"finds": 0, "planned": 0, "wins": 0})["planned"] += 1
                if it["score"] >= HOT_SCORE:
                    it["hot"] = True
                    hot.append(it)
    for it in ([] if a.dry_run else hot):  # a dry run (pull request preview) sends nothing
        q = f"\nQuoted: {it['money_quote']}" if it["money_quote"] else "\nNo price or revenue quoted yet (unproven)."
        send(env, f"💡 Money idea {it['id']} · score {it['score']}\n{it['concept']}\nWho pays: {it['who_pays'] or '?'}\nHow it earns: "
                  f"{it['how_earns'] or '?'}{q}\nSources: {len([f for f in it['finds'] if f.get('ok')])} that open\n"
                  f"{it.get('licence_note', '')}\nRevenue, cost, legal and test plans are being written by the agents now.",
             [{"text": "✅ Build the test", "callback_data": f"ms:y:{it['id']}"}, {"text": "⏭ Skip", "callback_data": f"ms:n:{it['id']}"}])
    outcomes = measure(ledger, now, lesson)
    if outcomes:
        weights = S.learn(weights, outcomes, CFG["learning_rate"])
        for o in outcomes:
            for s in o["sources"]:
                ledger["stats"].setdefault(s, {"finds": 0, "planned": 0, "wins": 0})["wins"] += int(o["won"])
    budgets_now = S.budgets({k: v.get("budget", 10) for k, v in CFG["sources"].items()}, ledger["stats"])
    wdoc.update(weights=weights, budgets=budgets_now)
    if outcomes:
        wdoc.setdefault("history", []).append({"at": now.isoformat(), "weights": weights, "outcomes": len(outcomes)})
    if not a.dry_run:
        save(LEDGER, ledger)
        save(WEIGHTS, wdoc)
        pipe.save()
    dash = dashboard(ledger, weights, budgets_now, notes, now)
    print(f"{len(finds)} new finds, {len(touched)} ideas touched, {len(hot)} hot, funnel {dash['funnel']}")
    for n in notes:
        print("note:", n)
    return dash


def main(argv=None):
    ap = argparse.ArgumentParser(description="Kalpa money scout")
    ap.add_argument("cmd", choices=["run", "recheck", "products"])
    ap.add_argument("--now", default="")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        run(a)
    else:
        import existing  # noqa: PLC0415  the one-off re-check of old ideas and the product scores
        print(existing.recheck() if a.cmd == "recheck" else existing.products())
    return 0


if __name__ == "__main__":
    sys.exit(main())
