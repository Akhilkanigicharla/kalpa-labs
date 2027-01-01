#!/usr/bin/env python3
"""A491: the legal and advisory teams pick up the company's live work by themselves, around the clock.

Runs in agents.yml before each team's queue (twice an hour, same 24/7 schedule as every world), no model calls:
  --team legal     Vidhi reviews each new public draft (posts, pages, listings, offers, emails) that other agents put in
                   review: task L-<id> in 00-hq/tasks/legal.json, newest first, at most WATCH_CAP a day.
  --team advisory  Mantri writes a data brief for each open "decide" item in Akhil's CEO queue (ROADMAP.md): task D-<Cid>
                   in 00-hq/tasks/advisory.json, newest C-number first, at most WATCH_CAP a day.
  --digest legal|advisory  After the run: 00-hq/knowledge/legal/REGISTER.md (P0/P1 findings + NEEDS LAWYER, one place
                   for the lawyer read) or 00-hq/knowledge/advisory/BOARD.md (each brief's verdict).
Each team only writes its own queue file, so the parallel world jobs never conflict. Drafts stay held for Akhil (rule 9).
Usage: python3 00-hq/agents/team_watch.py --team legal [--date 2026-12-13] [--dry-run]
"""
import datetime, json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
WATCH_CAP = {"legal": 4, "advisory": 2}  # per IST day: free-model quota is shared with the 9 worlds
# Marketing swarm packs get their own lane (19 Dec 2026, money autopilot): on 18 Dec a finished pack waited 15 h because the 4
# daily legal slots were used before it arrived, so no post could reach Akhil's Post/Skip card. Packs never use those 4 slots.
PACK_CAP = 2
MAX_OPEN = 8
# 1 Jan 2027: the daily slots go to the newest drafts, so an older one was never reached: 35 public drafts of the product teams
# (the oldest 58 days) waited for a legal check that nobody had made. This lane takes the oldest ones, on top of the 4.
OLDEST_CAP = 2  # a day; KL_LEGAL_OLDEST=0 switches the lane off


def oldest_cap(env=None):
    raw = str((os.environ if env is None else env).get("KL_LEGAL_OLDEST", "")).strip()
    return min(int(raw), 10) if raw.isdigit() else OLDEST_CAP
SOURCE_WORLDS = ["b1", "b2", "b3", "b4", "b5", "b6", "b7", "b8", "hq", "marketing"]  # marketing swarm packs (18 Dec 2026)
CHECKLIST = "00-hq/agents/legal/CHECKLIST.md"
PUBLIC = re.compile(r"\b(post|posts|page|landing|listing|offer|caption|email|emails|faq|script|ad|ads|reel|thread|newsletter|"
                    r"announcement|pitch|outreach|message|messages|whatsapp|store|description|copy|blog|article|tweet|carousel)\b", re.I)
WORLD_DIRS = {"b1": "01-botbhai", "b2": "02-jobcard", "b3": "03-kits", "b4": "04-extensions", "b5": "05-deals",
              "b6": "06-finops", "b7": "07-trading", "b8": "08-microapps", "hq": "00-hq"}


def load(path):
    try:
        return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return []


def made_today(queue, day, prefix):
    return sum(1 for t in queue if t.get("id", "").startswith(prefix) and t.get("created", "").startswith(f"{day:%Y-%m-%d}"))


def legal_candidates(root):
    """Public-facing drafts waiting for Akhil's review in every world, newest first."""
    out = []
    for w in SOURCE_WORLDS:
        for t in load(os.path.join(root, "00-hq/tasks", w + ".json")):
            path = t.get("output") or ""
            if t.get("status") != "review" or not path or not os.path.isfile(os.path.join(root, path)):
                continue
            if t.get("campaign") and not t.get("legal_gate"):
                continue  # a marketing swarm stage: legal reads it inside its campaign's pack (19 Dec 2026: two of the
                          # four daily legal reviews went to single stages while three packs waited)
            if t.get("legal_gate") or t.get("kind") == "copy" or (t.get("kind") not in ("code", "extract") and PUBLIC.search(t.get("title", ""))):
                out.append(t)
    # Marketing swarm packs first (18 Dec 2026): nothing of theirs reaches Akhil's approve-or-skip queue without this review.
    return sorted(out, key=lambda t: (bool(t.get("legal_gate")), t.get("updated", "")), reverse=True)


def ceo_decisions(root):
    """Open CEO-queue items that ask Akhil to decide or choose: (C-number, line number, text), newest first."""
    out = []
    lines = open(os.path.join(root, "00-hq/ROADMAP.md"), encoding="utf-8").read().splitlines()
    for i, line in enumerate(lines, 1):
        m = re.match(r"- \[ \] \*\*(C\d+)\*\*\s*(.*)", line)
        if m and re.search(r"\b(decide|choice|choose|reply one|reply:|pick)\b", m.group(2), re.I) and not re.search(r"do not do|do NOT", m.group(2)):
            out.append((m.group(1), i, m.group(2)))
    return sorted(out, key=lambda c: int(c[0][1:]), reverse=True)


def decision_reads(text, root):
    """Files the CEO-queue line names in `backticks`, plus the newest research note of its world."""
    reads = []
    w = re.match(r"\s*(b\d|hq)", text)
    wdir = WORLD_DIRS.get(w.group(1) if w else "hq", "00-hq")
    for p in re.findall(r"`?\b([0-9A-Za-z_.-]+(?:/[0-9A-Za-z_.\[\]-]+)*\.(?:md|json|html|csv|py|js))\b`?", text):  # `path` or a bare file name
        if not os.path.isfile(os.path.join(root, p)):  # "offers/x.md" written relative to the world: find it there
            hits = sorted(os.path.relpath(os.path.join(dp, f), root) for dp, _, fs in os.walk(os.path.join(root, wdir))
                          for f in fs if os.path.relpath(os.path.join(dp, f), root).endswith("/" + p))
            p = hits[0] if len(hits) == 1 else p
        if os.path.isfile(os.path.join(root, p)) and p not in reads:
            reads.append(p)
    rdir = os.path.join(root, wdir, "research")
    if os.path.isdir(rdir):
        notes = sorted((f for f in os.listdir(rdir) if f.endswith(".md")), key=lambda f: (re.findall(r"\d{4}-\d{2}-\d{2}", f) or [""])[0], reverse=True)
        reads += [os.path.relpath(os.path.join(rdir, f), root) for f in notes[:1]]
    return reads[:4]


def watch(team, day, root=ROOT):
    path = os.path.join(root, "00-hq/tasks", team + ".json")
    queue = load(path)
    ids = {t.get("id") for t in queue}
    open_n = sum(1 for t in queue if t.get("status") == "todo")
    prefix = "L-" if team == "legal" else "D-"
    today = f"{day:%Y-%m-%d}"
    packs_today = sum(1 for t in queue if t.get("id", "").startswith(prefix) and t.get("pack") and t.get("created", "").startswith(today))
    oldest_today = sum(1 for t in queue if t.get("lane") == "oldest" and t.get("created", "").startswith(today))
    room = min(WATCH_CAP[team] - (made_today(queue, day, prefix) - packs_today - oldest_today), MAX_OPEN - open_n)
    added, stamp = [], f"{day:%Y-%m-%d}T00:00:00Z"
    pack_room = PACK_CAP - packs_today if team == "legal" else 0
    old_room = min(oldest_cap() - oldest_today, MAX_OPEN - open_n - max(room, 0)) if team == "legal" else 0
    if room <= 0 and pack_room <= 0 and old_room <= 0:
        return queue, added, path
    if team == "legal":
        n_other = n_pack = 0
        drafts, lane = [t for t in legal_candidates(root) if "L-" + t["id"] not in ids], {}
        for t in drafts:
            pack = bool(t.get("legal_gate"))
            if (pack and n_pack >= pack_room) or (not pack and n_other >= room):
                continue
            n_pack, n_other = n_pack + pack, n_other + (not pack)
            lane[t["id"]] = "pack" if pack else "new"
        for t in [t for t in reversed(drafts) if t["id"] not in lane and not t.get("legal_gate")][:max(0, old_room)]:
            lane[t["id"]] = "oldest"
        for t in (t for t in drafts if t["id"] in lane):
            tid, pack = "L-" + t["id"], lane[t["id"]] == "pack"
            queue.append({"id": tid, "world": "legal", "priority": "P1", "owner": "Vidhi", "playbook": "legal-reviewer", "kind": "legal",
                          "title": f"Legal check of {t['id']} ({t.get('world', '?')}): {t.get('title', '')[:70]}",
                          "details": "Follow your SOP. The first file is the draft to check (written by "
                                     f"{t.get('owner', 'an agent')}); quote its exact words. Nothing is published or sent.",
                          "read": [t["output"], CHECKLIST], "context_chars": 16000, "status": "todo", "created": stamp,
                          "source_task": t["id"], **({"pack": True} if pack else {}),
                          **({"lane": "oldest"} if lane[t["id"]] == "oldest" else {})})
            added.append(tid)
    else:
        for cid, ln, text in ceo_decisions(root):
            tid = "D-" + cid
            if tid in ids or len(added) >= room:
                continue
            queue.append({"id": tid, "world": "advisory", "priority": "P1", "owner": "Mantri", "playbook": "decision-brief", "kind": "advice",
                          "title": f"Decision brief for {cid}: {re.sub(r'[`*]', '', text)[:80]}",
                          "details": f"Akhil's open decision {cid} is the first file (ROADMAP.md line {ln}). Follow your SOP: data from the "
                                     "files only, bull vs bear, pre-mortem, then RECOMMEND / DON'T / INSUFFICIENT DATA. Advice only.",
                          "read": [f"00-hq/ROADMAP.md#L{ln}-L{ln}"] + decision_reads(text, root), "context_chars": 16000,
                          "status": "todo", "created": stamp, "source_task": cid})
            added.append(tid)
    return queue, added, path


FINDING = re.compile(r"^\s*(?:[-*]\s*)?(?:\*\*)?(?:\d{1,2}[.)]\s*)?(?:\*\*)?\s*(P[01])\b(?!\s*=)")


def digest(team, root=ROOT, keep=30):
    """One page Akhil (and the lawyer) can read: newest outputs first."""
    queue = [t for t in load(os.path.join(root, "00-hq/tasks", team + ".json")) if t.get("output") and t.get("status") in ("review", "done")]
    queue.sort(key=lambda t: t.get("updated", ""), reverse=True)
    rows = []
    for t in queue[:keep]:
        try:
            body = open(os.path.join(root, t["output"]), encoding="utf-8").read()
        except OSError:
            continue
        if team == "legal":
            hits = [l.strip() for l in body.splitlines() if FINDING.match(l) or re.search(r"NEEDS LAWYER", l)]
            hits = [h for h in hits if not re.search(r"lawyer read\s*:\s*none", h, re.I)]
            if hits:
                rows.append(f"### {t['id']} · {t.get('title', '')[:90]}\n_{t.get('updated', '')} · `{t['output']}`_\n" + "\n".join(f"- {h[:300]}" for h in hits[:10]))
        else:
            v = re.search(r"^\s*\**\s*verdict\s*\**\s*:\s*(.+)$", body, re.I | re.M)
            rows.append(f"- **{t['id']}** {t.get('title', '')[:90]} → {v.group(1).strip()[:200] if v else 'no verdict line'} (`{t['output']}`)")
    if team == "legal":
        head = ("# Legal register (legal team, A491)\n\nP0/P1 findings and NEEDS LAWYER points from the legal team's checks, newest first. "
                "Drafts only: nothing here is legal advice; a real lawyer decides (CEO queue C23/C133). Rebuilt after every run.\n\n")
        out_path = os.path.join(root, "00-hq/knowledge/legal/REGISTER.md")
    else:
        head = ("# Advisory board (advisory team, A491)\n\nEach brief's verdict, newest first. Advice from repo data only; Akhil decides. "
                "Rebuilt after every run.\n\n")
        out_path = os.path.join(root, "00-hq/knowledge/advisory/BOARD.md")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    text = head + ("\n\n".join(rows) if rows else "Nothing yet.") + "\n"
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return out_path, len(rows)


def main(argv):
    if "--digest" in argv:
        team = argv[argv.index("--digest") + 1]
        if team not in WATCH_CAP:
            print("unknown team", team); return 2
        path, n = digest(team)
        print(team, "digest:", n, "entries →", os.path.relpath(path, ROOT))
        return 0
    team = argv[argv.index("--team") + 1] if "--team" in argv else ""
    if team not in WATCH_CAP:
        print("usage: team_watch.py --team legal|advisory | --digest legal|advisory"); return 2
    day = (datetime.date.fromisoformat(argv[argv.index("--date") + 1]) if "--date" in argv else datetime.datetime.now(IST).date())
    queue, added, path = watch(team, day)
    print(team, "watch added", added or "nothing")
    if added and "--dry-run" not in argv:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(queue, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
