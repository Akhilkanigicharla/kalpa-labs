#!/usr/bin/env python3
"""R&D that runs with nobody there (31 Dec 2026, Akhil: "make run company autonomous what about r&d"). No model runs in this file.

What was there: the money scout names ideas from public lists every 30 minutes; from 25 to 31 Dec it ran 292 times and none of its ideas
reached a plan. It never looks at one of our own products, and nobody owns an idea after the first gate. This adds the missing part:
  ask()      once a day, one product (research-desk.json, the one that waited longest): rivals, projects, papers and news, by Antigravity.
  collect()  reads its answers. A proposal needs who pays, days of work, a small test with a pass mark set before it, and three sources on three
             sites that open. What passes goes to our own market validator as a team job, checked by the R&D reviewer; the rest is refused
             with the reason. Never the builder's list: Akhil picks what gets built."""
import datetime as dt, hashlib, json, os, re, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
DESK = os.path.join(HERE, "research-desk.json")
PRE, EVERY_H, WAIT_DAYS, MAX_DAYS, MAX_EACH, SITES = "research-", 20, 3, 10, 3, 3
LINE = re.compile(r"^\s*(?:[-*]\s*)?PROPOSAL\s*\|(.+)$", re.M)
FORM = "PROPOSAL | what to change | who pays and how much more, from which source | days of work | smallest test and the number that passes it | link link link"


def when(text):
    return dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))


def words(p):
    return (f"R&D for {p['name']} ({p['does']}). Read our page or notes first: {', '.join(p['read'])}. Then look worldwide, today's pages only: five rivals, one of "
            "them selling just this feature, with their prices and what their customers complain about; the most used open projects on GitHub with their "
            "licence; papers or official guidance of the last two years; news of the last 30 days. What would make a stranger pay us rather than them? "
            f"Answer in this thread with at most {MAX_EACH} lines in exactly this form, the one that brings money soonest first:\n{FORM}\n"
            "Three links on three different sites for each. Say what you couldn't check. No guessed numbers, nothing copied from a rival, no sign-up anywhere.")


def ask(root, bridge, msgs, now, desk):
    """One research ask a day, never while an earlier one still waits."""
    asks = [m for m in msgs if m.get("kind") == "ask" and str(m.get("thread")).startswith(PRE)]
    answered = {m.get("reply_to") for m in msgs}
    if any(now - when(m["at"]) < dt.timedelta(hours=EVERY_H) or (m["id"] not in answered and not m.get("acked_by") and now - when(m["at"]) < dt.timedelta(days=WAIT_DAYS))
           for m in asks):
        return []
    last = {p["id"]: max([m["at"] for m in asks if m["thread"] == PRE + p["id"]], default="") for p in desk}
    p = min(desk, key=lambda x: last[x["id"]])   # never asked comes first; ties keep the desk's own order
    msg, bad = bridge.send(root, "brain", "antigravity", "ask", words(p), thread=PRE + p["id"])
    return [f"research asked: {p['name']}" if msg else f"research not asked: {'; '.join(bad)}"]


def read(line, opens):
    """One PROPOSAL line -> (proposal, '') or (None, why not). opens(url) says whether a page answers."""
    part = [re.sub(r"\s+", " ", x).strip() for x in line.split("|")]
    if len(part) != 5 or not all(part):
        return None, "not in the agreed form"
    what, pays, days, test, links = part
    n = re.search(r"\d+(?:\.\d+)?", days)
    if not n or not 0 < float(n[0]) <= MAX_DAYS:
        return None, f"no clear days of work, or more than {MAX_DAYS}"
    if not re.search(r"\d", test):
        return None, "the test has no number that passes it"
    sites = {}
    for url in re.findall(r"https://[^\s|<>\"')\]]+", links)[:8]:
        host = (urllib.parse.urlparse(url).hostname or "").removeprefix("www.")
        if host and host not in sites and opens(url):
            sites[host] = url
    if len(sites) < SITES:
        return None, f"only {len(sites)} of {SITES} sources open"
    return {"what": what[:160], "pays": pays[:240], "days": float(n[0]), "test": test[:240], "links": list(sites.values())[:4]}, ""


def job(p, got, at):
    key = hashlib.sha256((p["id"] + got["what"].lower()).encode()).hexdigest()[:6]
    return {"id": f"RND-{p['id']}-{key}", "title": f"R&D check, {p['name']}: {got['what']}", "waits": "team", "world": p["world"], "status": "open", "touched": at,
            "next": [f"Check this proposal, don't believe it. Who pays: {got['pays']}. Work: {got['days']:g} days. Test: {got['test']}. Sources: {' '.join(got['links'])}.",
                     "Open every source and quote the line that shows it, or say it doesn't. End with GO, HOLD or KILL and the one reason that decides."],
            "read": p["read"], "role": "rnd-market-validator", "checker": "rnd-gate", "proof": "a verdict with a quoted line from each source"}


def collect(root, bridge, work, msgs, now, desk, opens):
    """Antigravity's answers -> team jobs. Each answer is read once (the brain's receipt)."""
    did, by = [], {PRE + p["id"]: p for p in desk}
    for m in msgs:
        p = by.get(m.get("thread"))
        if not p or m.get("from") != "antigravity" or "brain" in m.get("acked_by", []):
            continue
        kept, why = 0, []
        for line in LINE.findall(m["body"])[:MAX_EACH]:
            got, no = read(line, opens)
            item = job(p, got, now.isoformat(timespec="seconds")) if got else None
            bad = work.problems(item, root) if item else [no]
            if bad:
                why.append(bad[0])
            else:
                work.save(root, item)
                kept += 1
        note = f"{kept} to check" + (f", {len(why)} refused: {'; '.join(why)}" if why else "")
        bridge.ack(root, m["id"], "brain", note if kept or why else "no proposal in the agreed form")
        did.append(f"{p['name']} research: {note}")
    return did


def page_opens(url):
    sys.path.insert(0, os.path.join(HERE, "..", "money-scout"))
    import score, sources
    try:
        return score.link_ok(url, sources.http)[0]
    except Exception:   # a page that breaks the reader is no source
        return False


def run(root, bridge, work, now, paused=False, opens=page_opens):
    if paused:
        return []
    with open(DESK, encoding="utf-8") as f:
        desk = json.load(f)["desk"]
    msgs = bridge.everything(root)
    return collect(root, bridge, work, msgs, now, desk, opens) + ask(root, bridge, msgs, now, desk)
