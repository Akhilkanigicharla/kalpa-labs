#!/usr/bin/env python3
"""Kalpa marketing swarm: the marketing team works as one company with the legal and advisory teams.

Akhil, 18 Dec 2026: "marketing agents ... assign swarm of agents interact with our legal and other agents ... full
collaboration company ... highest priority". Research behind the design: research/repos-papers-2026-12-18.md.

How it works (no model calls here; the free-model agents run in agents.yml through runner.py):
  1. Start: a campaign per product that passed the production-grade check (autopilot/products.json), and one helpful-tips
     campaign a week per world in rotation (no product, no price).
  2. Stages (crew.json): Sutradhar brief -> Scout proof -> Kavi English posts -> Bhasha Telugu (+ Sutra SEO page and Doot
     outreach for products). Each stage is a task in 00-hq/tasks/marketing.json that reads the earlier outputs; Vigil (a
     different model family) judges every stage, and code checks (facts_check, the brand rubric) run before any judge.
  3. Legal hard stop: the finished pack goes to the legal team (team_watch.py picks up tasks with legal_gate); Vidhi reviews
     it against checks L1-L30. P0/P1 findings or NEEDS LAWYER send the copy back to Kavi once with the findings; a second
     fail stops the campaign and asks for a human.
  4. Cleared posts go to the outbox (00-hq/knowledge/marketing/outbox.json). The autopilot imports them and sends Akhil a
     Post/Skip card; nothing is posted without his tap, and never from his personal accounts.
  Every step is written to the shared board (00-hq/knowledge/board/<team>.jsonl, BOARD.md) that every team reads.

  python3 00-hq/marketing/swarm/swarm.py advance [--date 2026-12-18] [--dry-run]
  python3 00-hq/marketing/swarm/swarm.py status
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
HERE = os.path.join(ROOT, "00-hq", "marketing", "swarm")
QUEUE = os.path.join(ROOT, "00-hq", "tasks", "marketing.json")
KNOW = os.path.join(ROOT, "00-hq", "knowledge")
OUTBOX = os.path.join(KNOW, "marketing", "outbox.json")
PACKS = os.path.join(KNOW, "marketing", "packs")
BOARD = os.path.join(KNOW, "board")
LEGAL_Q = os.path.join(ROOT, "00-hq", "tasks", "legal.json")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
MAX_ACTIVE = 3        # campaigns in flight at once: the free-model quota is shared with every team
NEW_PER_DAY = 1       # new campaigns a day
LEGAL_ROUNDS = 2      # first legal review + one rewrite after its findings
WORLD_DIRS = {"b1": "01-botbhai", "b2": "02-jobcard", "b3": "03-kits", "b4": "04-extensions", "b5": "05-deals",
              "b6": "06-finops", "b8": "08-microapps", "hq": "00-hq"}
NEVER = {"b5", "b7"}  # b5 has its own deals team; b7 trading is never promoted (SEBI)
POST_HEAD = re.compile(r"^\s*\**\s*POST\s+(\d+)(\s+TE|\s+HI)?\s*\|\s*channels?\s*:\s*([a-z ,]+?)\s*\**\s*$", re.I | re.M)
FINDING = re.compile(r"^\s*(?:[-*]\s*)?(?:\*\*)?(?:\d{1,2}[.)]\s*)?(?:\*\*)?\s*(P[01])\b(?!\s*=)", re.M)
CHANNELS = {"telegram", "instagram", "facebook", "threads", "bluesky"}

sys.path.insert(0, os.path.join(ROOT, "00-hq", "marketing", "autopilot"))
import autopilot  # noqa: E402  the product gate lives there (one source of truth)
sys.path.insert(0, os.path.join(ROOT, "00-hq", "marketing"))
from ml import safety, scorer  # noqa: E402  Kavach and Tula: code and small ML models, no model calls
HOOK = re.compile(r"^\s*(?:[-*]\s*)?(?:\*\*)?HOOK\s*\d*\s*[:.)\-]\s*(?:\*\*)?\s*(.+?)\s*$", re.I | re.M)
DRIFT = re.compile(r"^\s*(?:[-*]\s*)?(?:\*\*)?DRIFT\b.*?POST\s+(\d+)\s+(TE|HI)\b", re.I | re.M)
POST_STAGES = (("copy", "en"), ("telugu", "te"), ("hindi", "hi"))


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


def rel(path):
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


# ---------------------------------------------------------------- shared board (blackboard, one file per team)
def board_post(team, kind, ref, note, to=None, at=None, root=None):
    """Append one entry to the team's own board file (no two jobs write the same file). Same (kind, ref) twice = no-op."""
    path = os.path.join(root or BOARD, f"{team}.jsonl")
    seen = set()
    if os.path.isfile(path):
        for line in open(path, encoding="utf-8"):
            try:
                e = json.loads(line)
                seen.add((e.get("kind"), e.get("ref")))
            except ValueError:
                continue
    if (kind, ref) in seen:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    entry = {"at": at or dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "team": team, "kind": kind,
             "ref": ref, "to": to, "note": note[:300]}
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return True


def board_read(root=None):
    out = []
    folder = root or BOARD
    if not os.path.isdir(folder):
        return out
    for name in sorted(os.listdir(folder)):
        if name.endswith(".jsonl"):
            for line in open(os.path.join(folder, name), encoding="utf-8"):
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    return sorted(out, key=lambda e: e.get("at", ""))


def board_digest(root=None, keep=40):
    rows = board_read(root)[-keep:]
    lines = ["# Kalpa company board (every team reads this)", "",
             "Newest last. Written by each team's own job; never edit by hand. Source: 00-hq/knowledge/board/*.jsonl", "",
             "| When (UTC) | Team | What | Item | For | Note |", "|---|---|---|---|---|---|"]
    for e in rows:
        note = (e.get("note") or "").replace("|", "/").replace("\n", " ")
        lines.append(f"| {e.get('at', '')[:16]} | {e.get('team')} | {e.get('kind')} | {e.get('ref')} | {e.get('to') or ''} | {note} |")
    path = os.path.join(root or BOARD, "BOARD.md")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path


# ---------------------------------------------------------------- campaigns
def crew():
    return load(os.path.join(HERE, "crew.json"), {"agents": {}, "stages": []})


def camp_version(stages):
    """Crew version a campaign started under (tasks made before v3 carry none: version 2)."""
    return min((t.get("crew_version", 2) for t in stages.values() if "playbook" in t), default=crew().get("version", 1))


def stage_plan(version=None):
    """Stage specs for a campaign of this crew version: a campaign finishes on the stages it started with."""
    c = crew()
    if version is None or version >= c.get("version", 1):
        return c["stages"]
    return c.get("legacy_stages", {}).get(str(version), c["stages"])


def afters(spec):
    a = spec.get("after")
    return [] if a is None else ([a] if isinstance(a, str) else list(a))


def descendants(stage, plan):
    """Every stage that waits, directly or not, on this one (redone when this one is rewritten)."""
    out, todo = [], [stage]
    while todo:
        cur = todo.pop()
        for s in plan:
            if cur in afters(s) and s["stage"] not in out:
                out.append(s["stage"])
                todo.append(s["stage"])
    return out


def week_of(day):
    y, w, _ = day.isocalendar()
    return f"{y}w{w:02d}"


def campaign_tasks(queue):
    """{campaign id: {stage: task}} from the queue (the queue is the campaign state; nothing else to keep in sync)."""
    out = {}
    for t in queue:
        cid = t.get("campaign")
        if cid:
            out.setdefault(cid, {})[t.get("stage")] = t
    return out


def is_closed(stages):
    return any(s in stages for s in ("cleared", "stopped"))


def wanted(day, queue):
    """New campaigns for today: product campaigns first (only promotable products), then the weekly tips campaign."""
    have = campaign_tasks(queue)
    # Only campaigns still writing use the free models; one whose pack waits for legal does not (19 Dec 2026: three packs
    # waiting a day for legal blocked every new campaign).
    active = sum(1 for cid, st in have.items() if not is_closed(st) and "pack" not in st and not re.search(r"-v\d+-old$", cid))
    started_today = sum(1 for cid, st in have.items() if not re.search(r"-v\d+-old$", cid) and not cid.endswith("-launch")
                        and min((t.get("created", "") for t in st.values()), default="").startswith(f"{day:%Y-%m-%d}"))
    when = dt.datetime(day.year, day.month, day.day, tzinfo=IST).astimezone(dt.timezone.utc)
    # Launch campaigns (Akhil, 19 Dec 2026: "Brief them"): written and legal-checked once, before a product is live. Their
    # posts wait in the outbox; the queue skips them until the product passes the production-grade check.
    launch = [{"cid": f"M-{pid}-launch", "product": pid, "world": p["world"], "prelaunch": True}
              for pid, p in autopilot.products()["products"].items()
              if p.get("prelaunch") and p.get("world") not in NEVER and f"M-{pid}-launch" not in have
              and not autopilot.promotable(pid, when)[0]][:max(0, MAX_ACTIVE - active)]
    focus = set(autopilot.products().get("focus") or [])
    week = week_of(day)
    if focus:  # Akhil, 23 Dec 2026: "i want whole marketing to work on it": only the focus product starts, tips wait
        launch = [c for c in launch if c["product"] in focus]
        out = [{"cid": f"M-{pid}-{week}", "product": pid, "world": p["world"]} for pid, p in autopilot.products()["products"].items()
               if pid in focus and p.get("world") not in NEVER and autopilot.promotable(pid, when)[0] and f"M-{pid}-{week}" not in have]
        return (launch + out)[:max(0, MAX_ACTIVE - active)]
    room = min(MAX_ACTIVE - active - len(launch), NEW_PER_DAY - started_today)
    out = list(launch)
    if room <= 0:
        return out
    for pid, p in autopilot.products()["products"].items():
        if p.get("world") in NEVER or not autopilot.promotable(pid, when)[0]:
            continue
        cid = f"M-{pid}-{week}"
        if cid not in have:
            out.append({"cid": cid, "product": pid, "world": p["world"]})
    cal = load(str(autopilot.CALENDAR), {"slots": []})
    social = next((s for s in cal["slots"] if s.get("rotate")), None)
    if social:
        rot = [w for w in social["rotate"] if w not in NEVER]
        world = rot[day.isocalendar()[1] % len(rot)]
        cid = f"M-tips-{world}-{week}"
        if cid not in have:
            out.append({"cid": cid, "product": None, "world": world, "topics": social["topics"].get(world, [])})
    return launch + out[len(launch):][:room]


def stage_reads(stage, camp, stages):
    world = camp["world"]
    wdir = WORLD_DIRS.get(world, "00-hq")
    prev = {s: t.get("output") for s, t in stages.items() if t.get("output")}
    brand = f"00-hq/marketing/brands/{world}.json"
    gtm = "00-hq/marketing/gtm/README.md"
    reads = {
        "audience": [brand, f"{wdir}/README.md", gtm, "00-hq/marketing/CONTENT-PLAN.md"],
        "competitor": [prev.get("audience"), f"{wdir}/PLAN.md", gtm] + sorted(
            os.path.relpath(p, ROOT) for p in _glob(os.path.join(ROOT, wdir, "research"), ("compet", "rival", "market"))[:3]),
        "brief": [prev.get("audience"), prev.get("competitor"), brand, "00-hq/marketing/autopilot/products.json", gtm,
                  "00-hq/marketing/CONTENT-PLAN.md", "00-hq/knowledge/advisory/BOARD.md"],
        "proof": [prev.get("brief"), f"{wdir}/README.md", f"{wdir}/PLAN.md"],
        "hooks": [prev.get("brief"), prev.get("proof"), prev.get("audience")],
        "copy": [prev.get("brief"), prev.get("proof"), "00-hq/marketing/skills/brand-voice.md"],
        "carousel": [prev.get("copy"), prev.get("proof"), prev.get("brief")],
        "reel": [prev.get("copy"), prev.get("proof"), prev.get("brief")],
        "image": [prev.get("copy"), prev.get("brief"), brand],
        "telugu": [prev.get("copy"), prev.get("brief")],
        "hindi": [prev.get("copy"), prev.get("brief")],
        "backcheck": [prev.get("copy"), prev.get("telugu"), prev.get("hindi")],
        "seo": [prev.get("brief"), prev.get("proof"), "00-hq/marketing/CONTENT-PLAN.md", "00-hq/design/SEO-CHECKS.md"],
        "outreach": [prev.get("brief"), prev.get("proof")],
    }[stage]
    return [r for r in reads if r and os.path.exists(os.path.join(ROOT, r.split("#")[0]))]


def _glob(folder, words):
    """Files in a folder whose name holds one of the words (the competitor watcher reads our own research only)."""
    try:
        return [os.path.join(folder, f) for f in sorted(os.listdir(folder)) if any(w in f.lower() for w in words)]
    except OSError:
        return []


def stambha_context(camp, root=None):
    """Stambha (code): the trend radar's on-pillar ideas and the confirmed exams coming up, as data for the brief.
    Exam names only, never their dates (tips posts carry no dates)."""
    t = load(os.path.join(root or os.path.join(os.path.dirname(OUTBOX), "ml"), "trends.json"), {})
    ideas = [x["topic"] for x in t.get("topics", [])[:5] if x.get("topic")]
    exams = []
    for e in t.get("exams", []):
        if e.get("exam") and e["exam"] not in exams:
            exams.append(e["exam"])
    out = ""
    if ideas:
        out += "\nTREND IDEAS (data from Nadi, the trend radar; use one only if a helpful study tip fits it; never state it as news): " + "; ".join(ideas) + "."
    if exams:
        out += "\nEXAMS COMING UP (Kalpa's checked calendar; for topic choice only, do not print dates): " + "; ".join(exams[:3]) + "."
    return out


def tula_hooks(stages):
    """Tula (ML scorer): the hook writer's lines ranked by the hook model; the 3 best go to the copywriter."""
    t = stages.get("hooks")
    if not t or not t.get("output"):
        return ""
    text = read_out(t)
    ranked = scorer.rank_hooks(HOOK.findall(text))[:3]
    if not ranked:
        return ""
    model = scorer.active("hook").get("name")
    return ("\nHOOKS RANKED BY TULA (ML model: " + model + "; data, not facts): open POST 1, 2 and 3 with these, in this order; "
            "you may tighten the words but keep only facts from the proof notes:\n" +
            "\n".join(f"{i}. {h}" for i, (_, h) in enumerate(ranked, 1)))


def live_channels():
    """Channels the autopilot can post to now (it records them each run); Telegram alone until it says more."""
    st = autopilot.state()
    return st.get("live_channels") or (["telegram"] if st.get("telegram_channel") else ["telegram"])


OPTIONAL = {"competitor", "seo", "outreach", "carousel", "reel", "image", "telugu", "hindi", "backcheck"}


def reopen_optional_stops(queue, log, legal_q=()):
    """Campaigns stopped before 22 Dec only because a side piece (OPTIONAL) failed 3 times go on without it, and one stopped
    by legal whose last verdict holds only site-wide items (SITE_WIDE_IDS) goes on to the outbox."""
    for cid, stages in campaign_tasks(queue).items():
        stop = stages.get("stopped")
        if not stop or stop.get("reopened"):
            continue
        if "legal reviews" in stop.get("title", ""):
            pack = stages.get("pack")
            if pack and legal_result(pack["id"], list(legal_q))[0] == "clear":
                stop.update(stage="stopped-reopened", reopened=True)
                log.append(f"~ {cid}: reopened, its last legal verdict holds only site-wide items")
            continue
        if "rejected 3 times" not in stop.get("title", ""):
            continue
        bad = {t["stage"] for t in stages.values() if t.get("status") == "rejected"}
        if bad and bad <= OPTIONAL:
            stop.update(stage="stopped-reopened", reopened=True)
            log.append(f"~ {cid}: reopened without {', '.join(sorted(bad))}")


def restart_stale(queue, log):
    """A campaign stopped by a rejected stage gets one fresh start when the crew's playbooks change (crew.json
    "version"), so a playbook fix is used this week instead of next. Its old tasks stay in the queue as history."""
    ver = crew().get("version", 1)
    for cid, stages in campaign_tasks(queue).items():
        stop = stages.get("stopped")
        if not stop or "cleared" in stages or stop.get("crew_version", 1) >= ver or stop.get("restarted"):
            continue
        old = f"{cid}-v{stop.get('crew_version', 1)}-old"
        for t in queue:
            if t.get("campaign") == cid:
                t["campaign"] = old
                t["id"] = f"{t['id']}-v{stop.get('crew_version', 1)}-old"
        stop["restarted"] = True
        log.append(f"~ {cid}: restarted with crew version {ver}")


def stage_details(stage, camp, extra=""):
    if camp.get("product"):
        p = autopilot.products()["products"][camp["product"]]
        card = (f"PRODUCT CARD (data): {p['name']} - {p.get('pitch', '')} " +
                ("Not live yet: launch posts, LINK_HERE for the link." if p.get("prelaunch") else
                 f"Link: {p.get('link')}. It passed Kalpa's production-grade check.") + " " + WORLDWIDE)
    else:
        card = ("NO PRODUCT: a week of helpful tips for the Kalpa Labs channel. Do not name or sell any product, no prices, "
                "no dates, no numbers. Topics (data): " + "; ".join(camp.get("topics", [])) +
                ". Call to action: join the Kalpa Labs Telegram channel.")
    if stage == "brief":
        card += " Live channels (data, pick only from these): " + ", ".join(live_channels()) + "."
    if stage in ("audience", "brief"):
        card += stambha_context(camp)
    base = {"audience": "Follow your SOP. Write the audience notes for this card from the files only.",
            "competitor": "Follow your SOP. Compare only what our own research files say about other options; no web search.",
            "brief": "Follow your SOP. Files: the audience notes (and competitor notes for a product), then the rest. Write the campaign brief for this card.",
            "proof": "Follow your SOP. The first file is the campaign brief; find its proof points in the other files.",
            "hooks": "Follow your SOP. Files: the brief, the proof notes, the audience notes. Write 10 HOOK lines.",
            "copy": "Follow your SOP. Files: the brief, then the proof notes. Write the 3 posts in the exact POST format.",
            "carousel": "Follow your SOP. The first file holds the English posts; turn POST 1 into one carousel script.",
            "reel": "Follow your SOP. The first file holds the English posts; turn POST 1 into one reel script.",
            "image": "Follow your SOP. The first file holds the English posts; write one image prompt per post.",
            "telugu": "Follow your SOP. The first file holds the English posts; write the Telugu posts in the exact POST TE format.",
            "hindi": "Follow your SOP. The first file holds the English posts; write the Hindi posts in the exact POST HI format.",
            "backcheck": "Follow your SOP. Files: the English posts, the Telugu posts, the Hindi posts. Read each back and mark OK or DRIFT.",
            "seo": "Follow your SOP. Draft the help page for the product in the brief. A draft for the site, not published.",
            "outreach": "Follow your SOP. One outreach message draft. A person approves it before anything is sent."}[stage]
    return (f"{base}\n{card}\nThe first file is this campaign's card: cite it as 'campaign card' for anything you take from it."
            f"\nNothing is posted or sent by you; the legal team and Akhil review first.{extra}")


CARD_STAGES = {"audience", "competitor", "brief", "proof", "hooks", "copy", "carousel", "reel", "image", "seo", "outreach"}


def write_card(camp):
    """The campaign card as a repo file, read first by every writing stage. Vigil (the judge) sees only the task title,
    COMPANY FACTS and the files a task reads, never the task details; so a product card, trend idea or exam name that lived
    only in the details looked invented to it, and the first tracker campaign was rejected 3 times for that (18 Dec 2026).
    Written once per campaign; the product's own fact files are listed in it and read with it."""
    folder = os.path.join(os.path.dirname(OUTBOX), "cards")
    path = os.path.join(folder, f"{camp['cid']}.md")
    if os.path.isfile(path):
        return rel(path)
    lines = [f"# Campaign card {camp['cid']}", "",
             "Written by the marketing swarm from Kalpa's own files. Everything under PRODUCT is checked; TREND IDEAS are ideas,",
             "not facts, and are never stated as news.", ""]
    if camp.get("product") and is_prelaunch(camp["product"]):
        p = autopilot.products()["products"][camp["product"]]
        lines += ["## PRODUCT: LAUNCH POSTS, WRITTEN BEFORE IT IS LIVE (from 00-hq/marketing/autopilot/products.json)",
                  f"- Name: {p['name']}", f"- What it is: {p.get('pitch', '')}", f"- Status: {p.get('evidence', '')}",
                  "- Every product post must contain the word LINK_HERE where the link goes; the queue writes the live "
                  "link in its place at launch. Do not write any other web address for it.",
                  "- Name no prices or plans and no launch date, and never say it is live or available now: write as if "
                  "announcing it (for example 'meet', 'introducing').",
                  "- Use only the facts in its fact file below; the Telugu post may also suit Telugu deals-channel "
                  "readers: plain value first, say it is Kalpa Labs' own product, no fake discount."]
        files = [f for f in p.get("facts_files", []) if os.path.isfile(os.path.join(ROOT, f))]
        if files:
            lines.append("- Its facts (the only ones you may state): " + ", ".join(files) + " (read with this card)")
        lines.append("")
    elif camp.get("product"):
        p = autopilot.products()["products"][camp["product"]]
        lines += ["## PRODUCT (from 00-hq/marketing/autopilot/products.json; passed Kalpa's production-grade check)",
                  f"- Name: {p['name']}", f"- Link: {p.get('link')}", f"- What it is: {p.get('pitch', '')}",
                  f"- Live check ({p.get('checked_at', '')[:10]}): {p.get('evidence', '')}"]
        files = [f for f in p.get("facts_files", []) if os.path.isfile(os.path.join(ROOT, f))]
        if files:
            lines.append("- More facts about it: " + ", ".join(files) + " (read with this card)")
        lines.append("")
    else:
        lines += ["## NO PRODUCT", "A week of helpful study tips: no product name, no prices, no dates, no numbers.",
                  "Topics: " + "; ".join(camp.get("topics", [])) + ".", ""]
    lines += ["## WORLD", f"- {camp['world']} ({WORLD_DIRS.get(camp['world'], '00-hq')}); write only about this world."]
    if camp.get("product"):
        lines.append(f"- {WORLDWIDE}")
    lines.append("")
    extra = "" if is_prelaunch(camp.get("product")) else stambha_context(camp).strip()  # study trends don't fit a launch
    if extra:
        lines += ["## IDEAS AND CONTEXT (data, not facts)", *extra.splitlines(), ""]
    lines += ["## CHANNELS", "- Live channels: " + ", ".join(live_channels()), QUEUE_RULES, ""]
    os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return rel(path)


def grounding(camp, stage):
    """Card first, then the product's own fact files, for the stages that write about the campaign."""
    if stage not in CARD_STAGES:
        return []
    out = [write_card(camp)]
    if camp.get("product"):
        p = autopilot.products()["products"].get(camp["product"], {})
        out += [f for f in p.get("facts_files", []) if os.path.isfile(os.path.join(ROOT, f))]
    return out


def new_task(camp, stage, day, round_=1, extra="", stages=None, version=None):
    version = version or crew().get("version", 1)
    spec = next(s for s in stage_plan(version) if s["stage"] == stage)
    agent = crew()["agents"][spec["owner"]]
    suffix = "" if round_ == 1 else f"-r{round_}"
    if stage == "copy":
        extra = tula_hooks(stages or {}) + extra
    first = camp.get("product") in set(autopilot.products().get("focus") or [])  # focus product's stages go first
    return {"id": f"{camp['cid']}-{stage}{suffix}", "world": "marketing", "priority": "P0" if first else "P1", "owner": spec["owner"],
            "playbook": agent["sop"], "kind": agent["kind"], "title": f"{spec['title']}: {camp['cid']}",
            "details": stage_details(stage, camp, extra), "status": "todo", "created": f"{day:%Y-%m-%d}T00:00:00Z",
            "campaign": camp["cid"], "stage": stage, "round": round_, "product": camp.get("product"),
            "camp_world": camp["world"], "topics": camp.get("topics", []), "context_chars": 14000,
            "crew_version": version,
            "read": list(dict.fromkeys(grounding(camp, stage) + stage_reads(stage, camp, stages or {})))}


def camp_of(stages):
    t = stages.get("brief") or stages.get("audience") or next(iter(stages.values()))
    return {"cid": t["campaign"], "product": t.get("product"), "world": t.get("camp_world", "hq"), "topics": t.get("topics", [])}


# Checked once per channel against the SITE-WIDE block, never per post (PR 145, Akhil's yes 19 Dec 2026; sources in
# 00-hq/research/legal-social-posts-2026-12-19.md). The free legal models still raised them on every pack through
# 22 Dec, which stopped the tracker and Map Story campaigns, so they no longer count as findings here.
SITE_WIDE_IDS = r"·\s*L(?:1|2|24|26|29)\s*·"


def legal_result(pack_id, legal_queue):
    """(state, text): state is 'waiting', 'clear', 'blocked' or 'failed'."""
    t = next((x for x in legal_queue if x.get("id") == f"L-{pack_id}"), None)
    if not t:
        return "waiting", ""
    if t.get("status") == "rejected":
        return "failed", t.get("vigil_notes", "")
    if t.get("status") != "review" or not t.get("output"):
        return "waiting", ""
    path = os.path.join(ROOT, t["output"])
    text = open(path, encoding="utf-8").read() if os.path.isfile(path) else ""
    lawyer = re.search(r"NEEDS LAWYER\s*[-:]", text) and not re.search(r"none needed", text, re.I)
    real = [ln for ln in text.splitlines() if FINDING.match(ln) and not re.search(SITE_WIDE_IDS, ln)]
    return ("blocked" if real or lawyer else "clear"), text


def legal_reviews(stages, legal_queue):
    """How many of this campaign's packs got a real legal verdict (findings), not a failed review. A campaign stops
    after LEGAL_ROUNDS of these; a review that failed its own checks does not count against the posts."""
    by_id = {x.get("id"): x for x in legal_queue}
    n = 0
    for t in stages.values():
        if not t.get("legal_gate"):
            continue
        verdict = t.get("legal") or ("failed" if by_id.get(f"L-{t['id']}", {}).get("status") == "rejected" else
                                     "blocked" if t.get("stage", "").endswith("-old") else "")
        n += verdict == "blocked"
    return n


def parse_posts(text):
    """[(n, lang, channels, body)] from a POST-format file."""
    heads = list(POST_HEAD.finditer(text or ""))
    out = []
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        body = text[m.end():end].strip()
        body = re.split(r"\n#{1,3} |\n---+\s*$", body, flags=re.M)[0].strip()
        chans = [c.strip().lower() for c in m.group(3).split(",") if c.strip().lower() in CHANNELS]
        lang = (m.group(2) or "").strip().lower() or "en"
        if body and chans:
            out.append((int(m.group(1)), "te" if lang == "te" else ("hi" if lang == "hi" else "en"), chans, body))
    return out


# 19 Dec 2026 (00-hq/research/legal-social-posts-2026-12-19.md): identity, grievance officer and privacy are duties "on
# the platform" (the website), so legal checks them once here, not in every post.
SITE_WIDE = ("## SITE-WIDE (check once for the whole channel; a post that lacks these is not a finding)\n"
             "- Seller identity, support and grievance officer (name, designation, email; 48 h / 1 month): Kalpa Labs, "
             "Hyderabad, on https://kalpalabs.dpdns.org/terms, with /refunds, /shipping and /privacy (policy pages 1.0, "
             "merged 19 Dec 2026). No street address (owner's rule) and no phone.\n"
             "- Channels: Kalpa Labs' own Telegram channel (t.me/kalpalabs). Its description should link to the terms page; "
             "that change waits on Akhil.\n"
             "- Posts collect no personal data; joining a channel happens inside Telegram.")
PACK_STAGES = ("brief", "copy", "telugu", "hindi", "backcheck", "carousel", "reel", "image", "seo", "outreach")
PACK_CAP = 4000  # characters per stage in the pack, so the whole pack fits the legal reviewer's context


def read_out(t):
    path = os.path.join(ROOT, t.get("output") or "")
    if not (t.get("output") and os.path.isfile(path)):
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read()


def campaign_posts(stages):
    """[(post id suffix, lang, channels, body, stage task)] for the English, Telugu and Hindi posts of a campaign."""
    out = []
    for stage, _ in POST_STAGES:
        t = stages.get(stage)
        if t and t.get("output"):
            for n, lang, chans, body in parse_posts(read_out(t)):
                out.append((f"{lang}{n}", lang, chans, body, t))
    return out


def drifted(stages):
    """{(n, lang)} that Setu's back-translation check marked DRIFT (meaning changed): held back from the outbox."""
    t = stages.get("backcheck")
    return {(int(n), lang.lower()) for n, lang in DRIFT.findall(read_out(t))} if t else set()


LAUNCH_LINK = "LINK_HERE"


def is_prelaunch(product):
    return bool(product) and bool(autopilot.products()["products"].get(product, {}).get("prelaunch"))


def launch_flags(body, product):
    """A launch post is written before the product is live: it carries LINK_HERE for the live link and names no price."""
    if not is_prelaunch(product):
        return []
    out = [] if LAUNCH_LINK in body else [f"launch post has no {LAUNCH_LINK} for the live link"]
    if safety.PRICE.search(body):
        out.append(f"launch post names a price before prices are final: '{safety.PRICE.search(body).group(0)}'")
    return out


WORLDWIDE = ("AUDIENCE: buyers anywhere in the world (Akhil, 22 Dec 2026: 'for whole world'): plain English that works in any "
             "country, no India-only framing, no rupee-only prices; the Telugu and Hindi posts are extra, not the main post.")
LAUNCH_URL = "https://kalpalabs.dpdns.org/launch-link/"  # stands in for LINK_HERE when Lens lints a launch post
QUEUE_RULES = ("- Telegram, Facebook and Instagram posts (the queue checks these before Akhil sees them): the first line is one "
               "short line, 16 words or fewer, that names the reader's problem; then 3 numbered steps (1. 2. 3.), each one "
               "thing the reader can do today; sentences of 18 words or fewer; at most one '!'; no 'follow for more' or "
               "'stay tuned'.\n- A no-product post carries no link. A product post names the product and carries its link once.")


def queue_problems(body, chans, product, world):
    """The approve-or-skip queue's own lint (autopilot.lint). A post that fails it is used up at import and never shown,
    so Lens runs the same lint before legal (19 Dec 2026: every waiting pack post lacked the 3 numbered steps)."""
    link = None
    if product and is_prelaunch(product):
        body, link = body.replace(LAUNCH_LINK, LAUNCH_URL), LAUNCH_URL
    elif product:
        link = autopilot.products()["products"].get(product, {}).get("link")
    elif "telegram" not in chans:
        link = (autopilot.state().get("telegram_channel") or {}).get("link")
    known = [c for c in chans if c in autopilot.channels()]
    limit = min(autopilot.channels()[c]["max"] for c in known) if known else 4000
    return autopilot.lint(body, "product" if product else "audience", limit, link, autopilot.brand_cfg(world or "hq"))


def post_problems(stages):
    """['en1: ...'] for every post the queue would refuse."""
    out = []
    for suffix, _, chans, body, t in campaign_posts(stages):
        out += [f"{suffix}: {p}" for p in queue_problems(body, chans, t.get("product"), t.get("camp_world"))]
    return out


def rewrite(camp, stages, order, round_, extra, day, version, add):
    """Kavi redoes the copy and everything made from it; earlier rounds stay in the queue as history."""
    for st in ["copy", *descendants("copy", order)]:
        old = stages.get(st)
        if old:
            old["stage"] = f"{st}-r{round_}-old"
    t = new_task(camp, "copy", day, round_ + 1, extra, stages=stages, version=version)
    add(t)
    return t


def product_link(product):
    if not product:
        return ()
    p = autopilot.products()["products"].get(product, {})
    return (p.get("link"),) if p.get("link") else ()


def code_checks(stages, product):
    """Kavach flags and Tula scores for every post, printed in the pack for the legal reviewer."""
    lines = []
    for suffix, lang, chans, body, _ in campaign_posts(stages):
        f = safety.flags(body, chans, product=bool(product), extra_links=product_link(product)) + launch_flags(body, product) \
            + [f"queue: {p}" for p in queue_problems(body, chans, product, _.get("camp_world"))]
        lines.append(f"- POST {suffix}: Tula score {scorer.score_post(body, chans):.2f}; Kavach: " + ("; ".join(f) if f else "clear"))
    return lines


def write_pack(cid, stages, round_):
    parts = [f"# Marketing pack {cid} (round {round_})", "",
             "Everything below is a DRAFT for review. Posts go only to Kalpa Labs' own brand accounts, after Akhil's tap.", "",
             SITE_WIDE, ""]
    for stage in PACK_STAGES:
        t = stages.get(stage)
        text = read_out(t) if t and t.get("status") != "rejected" else ""
        if text.strip():
            body = text.strip()
            if len(body) > PACK_CAP:
                body = body[:PACK_CAP] + "\n[... cut for length; the full draft is in " + t["output"] + "]"
            parts += [f"## {stage.upper()} ({t.get('owner')})", "", body, ""]
    product = next((t.get("product") for t in stages.values() if t.get("product")), None)
    checks = code_checks(stages, product)
    if checks:
        parts += ["## CODE CHECKS (Kavach safety screen and Tula ML score; no model calls)", "", *checks, ""]
    path = os.path.join(PACKS, f"{cid}-r{round_}.md")
    os.makedirs(PACKS, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(parts) + "\n")
    return rel(path)


def to_outbox(cid, stages, legal_ref, day):
    """Legal-cleared posts, best Tula score first within the campaign; Kavach flags and Setu's DRIFT marks hold a post back."""
    box = load(OUTBOX, {"posts": []})
    box.setdefault("held", [])
    have = {p["id"] for p in box["posts"]} | {h["id"] for h in box["held"]}
    drift = drifted(stages)
    rows = []
    for suffix, lang, chans, body, t in campaign_posts(stages):
        pid = f"{cid}-{suffix}"
        if pid in have:
            continue
        product = t.get("product")
        why = safety.flags(body, chans, product=bool(product), extra_links=product_link(product)) + launch_flags(body, product) \
            + [f"queue: {p}" for p in queue_problems(body, chans, product, t.get("camp_world"))]
        if (int(re.sub(r"\D", "", suffix)), lang) in drift:
            why.append("Setu: the meaning drifted from the English post")
        if why:
            box["held"].append({"id": pid, "campaign": cid, "why": why, "on": f"{day:%Y-%m-%d}"})
            continue
        rows.append({"id": pid, "campaign": cid, "product": product, "world": t.get("camp_world"),
                     "kind": "product" if product else "audience", "lang": lang, "channels": chans, "text": body,
                     "score": round(scorer.score_post(body, chans), 4), "scorer": scorer.active("post").get("name"),
                     "legal": legal_ref, "cleared": f"{day:%Y-%m-%d}"})
    rows.sort(key=lambda r: -r["score"])
    box["posts"] += rows
    save(OUTBOX, box)
    write_assets(cid, stages)
    return len(rows)


def write_assets(cid, stages):
    """Carousel, reel and image-prompt drafts that legal read in the pack: saved for the video and picture makers."""
    parts = []
    for stage in ("carousel", "reel", "image"):
        t = stages.get(stage)
        text = read_out(t) if t else ""
        if text.strip():
            parts += [f"## {stage} ({t.get('owner')})", "", text.strip(), ""]
    if not parts:
        return None
    folder = os.path.join(os.path.dirname(OUTBOX), "assets")  # next to the outbox: 00-hq/knowledge/marketing/assets
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{cid}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"# Legal-cleared creative drafts: {cid}\n\nNot posted by anyone yet; Akhil's tap is still needed for any post.\n\n" + "\n".join(parts))
    return rel(path)


def advance(day, dry=False):
    queue = load(QUEUE, [])
    legal_q = load(LEGAL_Q, [])
    log = []
    restart_stale(queue, log)  # before ids, so a restarted campaign can reuse its task ids
    reopen_optional_stops(queue, log, load(LEGAL_Q, []))
    ids = {t["id"] for t in queue}

    def add(t):
        if t["id"] not in ids:
            queue.append(t)
            ids.add(t["id"])
            log.append(f"+ {t['id']} ({t['owner']})")

    for camp in wanted(day, queue):
        for spec in stage_plan():
            if not afters(spec) and not (spec.get("product_only") and not camp.get("product")):
                add(new_task(camp, spec["stage"], day))
        if not dry:
            board_post("marketing", "start", camp["cid"], f"campaign started for {camp.get('product') or 'tips, ' + camp['world']}",
                       to="advisory" if camp.get("product") else None)
    for cid, stages in campaign_tasks(queue).items():
        if is_closed(stages):
            continue
        camp = camp_of(stages)
        version = camp_version(stages)
        order = stage_plan(version)
        # A side piece (competitor notes, SEO page, outreach, carousel, reel, image, translations) that fails 3 times is left
        # out; only the core (audience, brief, proof, hooks, copy) stops a campaign (22 Dec 2026: PinVeil stopped over its SEO
        # page, the tracker over its competitor notes, and neither piece is a post).
        dropped = {t["stage"] for t in stages.values() if t.get("status") == "rejected" and t.get("stage") in OPTIONAL}
        if any(t.get("status") == "rejected" for t in stages.values()
               if t.get("stage") in {s["stage"] for s in order} - OPTIONAL):
            queue.append({"id": f"{cid}-stopped", "world": "marketing", "priority": "P2", "status": "done", "campaign": cid, "stage": "stopped",
                          "crew_version": crew().get("version", 1), "owner": "Lens", "title": f"Stopped: a stage was rejected 3 times ({cid})", "created": f"{day:%Y-%m-%d}T00:00:00Z"})
            log.append(f"x {cid}: stopped (a stage was rejected)")
            if not dry:
                board_post("marketing", "blocked", cid, "a stage failed its checks 3 times; needs a human look", to="hq")
            continue
        skip = {s["stage"] for s in order if s.get("product_only") and not camp.get("product")} | dropped
        for spec in order:
            st = spec["stage"]
            if st in stages or st in skip:
                continue
            need_first = [a for a in afters(spec) if a not in skip]
            befores = [stages.get(a) for a in need_first]
            if need_first and all(b and b.get("status") == "review" for b in befores):
                add(new_task(camp, st, day, max(b.get("round", 1) for b in befores), stages=stages, version=version))
                if not dry:
                    board_post("marketing", "handoff", f"{cid}-{st}", " + ".join(b["owner"] for b in befores) + f" -> {spec['owner']}",
                               to=spec["owner"])
        need = [s["stage"] for s in order if s["stage"] not in skip]
        done = all(stages.get(s, {}).get("status") == "review" for s in need)
        pack = stages.get("pack")
        if pack and not pack.get("lint_checked") and not any(x.get("id") == f"L-{pack['id']}" for x in legal_q):
            pack["lint_checked"] = True       # a pack made before Lens ran the queue's lint, not yet with legal
            if post_problems(stages) and not any(t.get("lint_fix") for t in stages.values()):
                pack.update(stage=f"pack-r{pack.get('round', 1)}-old", legal="skipped", legal_gate=False)
                pack, done = None, True
        if done and not pack:
            round_ = max(t.get("round", 1) for t in stages.values() if t.get("stage") in {s["stage"] for s in order})
            probs = post_problems(stages)
            if probs and not any(t.get("lint_fix") for t in stages.values()):
                extra = ("\nTHE QUEUE'S CHECKS REFUSED THESE POSTS; REWRITE EVERY POST TO PASS THEM:\n" + "\n".join(probs[:12])
                         + "\n" + QUEUE_RULES)
                rewrite(camp, stages, order, round_, extra, day, version, add)["lint_fix"] = True
                if not dry:
                    board_post("marketing", "handoff", f"{cid}-copy-r{round_ + 1}", "queue checks back to Kavi before legal", to="Kavi")
                continue
            path = write_pack(cid, stages, round_) if not dry else f"(dry) {cid}"
            add({"id": f"{cid}-pack-r{round_}", "world": "marketing", "priority": "P1", "status": "review", "owner": "Lens", "kind": "copy",   # every queue task has a priority (test_runner)
                 "title": f"Marketing pack for legal review: posts, page and outreach ({cid})", "output": path,
                 "legal_gate": True, "lint_checked": True, "campaign": cid, "stage": "pack", "round": round_, "product": camp.get("product"),
                 "camp_world": camp["world"], "created": f"{day:%Y-%m-%d}T00:00:00Z", "updated": f"{day:%Y-%m-%d}T00:00:00Z"})
            if not dry:
                board_post("marketing", "request", f"{cid}-pack-r{round_}", "legal review of the full pack (posts, page, outreach)", to="legal")
            continue
        if pack:
            state, text = legal_result(pack["id"], legal_q)
            if state == "clear":
                n = to_outbox(cid, stages, f"L-{pack['id']}", day) if not dry else 0
                add({"id": f"{cid}-cleared", "world": "marketing", "priority": "P2", "status": "done", "campaign": cid, "stage": "cleared",
                     "owner": "Vidhi", "title": f"Legal cleared {cid}: {n} posts to Akhil's approve-or-skip queue",
                     "created": f"{day:%Y-%m-%d}T00:00:00Z"})
                if not dry:
                    board_post("marketing", "result", cid, f"legal clear; {n} posts sent to the approval queue", to="autopilot")
            elif state == "failed" and not pack["id"].endswith("-retry"):
                # The legal reviewer's own answer failed its checks (19 Dec 2026: Vidhi misplaced a finding 3 times on the
                # tips pack). That says nothing about the posts, so the same pack goes back to legal once instead of
                # a full rewrite that would also use up one of the two legal rounds.
                round_ = pack.get("round", 1)
                pack["stage"], pack["legal"] = f"pack-r{round_}-legalfail", "failed"
                add({**{k: pack[k] for k in ("world", "priority", "owner", "kind", "title", "output", "campaign", "round",
                                             "product", "camp_world") if k in pack},
                     "id": f"{pack['id']}-retry", "status": "review", "legal_gate": True, "stage": "pack",
                     "created": f"{day:%Y-%m-%d}T00:00:00Z", "updated": f"{day:%Y-%m-%d}T00:00:00Z"})
                if not dry:
                    board_post("marketing", "request", f"{pack['id']}-retry", "legal review again: the first review failed its own checks", to="legal")
            elif state in ("blocked", "failed"):
                round_ = pack.get("round", 1)
                pack["legal"] = state
                if legal_reviews(stages, legal_q) >= LEGAL_ROUNDS:
                    add({"id": f"{cid}-stopped", "world": "marketing", "priority": "P2", "status": "done", "campaign": cid, "stage": "stopped",
                         "crew_version": crew().get("version", 1), "owner": "Vidhi", "title": f"Stopped after {round_} legal reviews: needs a human ({cid})",
                         "created": f"{day:%Y-%m-%d}T00:00:00Z"})
                    if not dry:
                        board_post("marketing", "blocked", cid, "legal still found P0/P1 after a rewrite; needs a human", to="hq")
                    continue
                notes = "\n".join(line for line in text.splitlines() if FINDING.match(line) or "NEEDS LAWYER" in line)[:1500]
                extra = f"\nTHE LEGAL TEAM (Vidhi) FOUND THESE; FIX EACH ONE:\n{notes or 'the review could not be completed; keep only claims in the proof notes'}"
                pack["stage"] = f"pack-r{round_}-old"
                rewrite(camp, stages, order, round_, extra, day, version, add)
                if not dry:
                    board_post("marketing", "handoff", f"{cid}-copy-r{round_ + 1}", "legal findings back to Kavi", to="Kavi")
    if not dry:
        for t in queue:  # every queue row needs a priority (test_real_queues_are_valid); status rows had none
            t.setdefault("priority", "P1")
        save(QUEUE, queue)
        board_digest()
    return log


def status():
    queue = load(QUEUE, [])
    lines = []
    for cid, stages in campaign_tasks(queue).items():
        state = "cleared" if "cleared" in stages else "stopped" if "stopped" in stages else \
            ("legal review" if "pack" in stages else "writing")
        prog = ", ".join(f"{s}:{t.get('status')}" for s, t in stages.items() if not s.endswith("-old"))
        lines.append(f"{cid}: {state} ({prog})")
    box = load(OUTBOX, {"posts": []})
    lines.append(f"outbox: {len(box['posts'])} legal-cleared posts")
    return "\n".join(lines) or "no campaigns yet"


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["advance", "status"])
    ap.add_argument("--date")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    day = dt.date.fromisoformat(a.date) if a.date else dt.datetime.now(IST).date()
    if a.cmd == "advance":
        print("\n".join(advance(day, a.dry_run)) or "nothing to advance")
    else:
        print(status())
    return 0


if __name__ == "__main__":
    sys.exit(main())
