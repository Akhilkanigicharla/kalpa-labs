#!/usr/bin/env python3
"""The brain collects Antigravity's answers by itself, and they stand in the shared record (1 Jan 2027, Akhil: "Build automatic thing ... 3 side
communication you brain and gravity everyone on same"). The rules in words: BOTH-WAYS.md. No model runs here.

  run()      twice an hour (carry_on.py). Each answer to a read-<pull request> ask gets the brain's receipt with what it is worth. Its fault and its
             improvement go to the owner of the work, who answers each: a job for Claude, or a note to Antigravity. An answer that only agrees, or
             shows no run, is asked for once more, and counts as "not checked" until then.
  entries()  every ask and answer in the record's own form (00-hq/record), made from the inbox, so nothing is written twice. The record's index
             can read them beside its files:  python3 00-hq/crew/answers.py"""
import datetime as dt, hashlib, json, os, re, sys

READ = re.compile(r"read-(\d+)")
SAID = re.compile(r"(?:result|verdict)\W{1,6}(works|fails|failed|partly works|couldn.?t check|could not check)", re.I)
BARE = re.compile(r"^\W*(works|fails)\b|^\W*(couldn.?t check|could not check)\W*$", re.I | re.M)
FAULT = re.compile(r"worst fault\W{1,6}(?!none|no\b)\S", re.I)
RAN = re.compile(r"\b(?:ran|run|executed)\b[^\n]{0,160}?(?:\bpass|\bfail|\bok\b|\d+ (?:of|tests?)|exit \d|\.py\b|\.m?js\b|\bnode\b|\bpytest\b)", re.I)
NOT_RUN = re.compile(r"\b(?:no tests? (?:was|were) run|did ?n.t run|not run|nothing was run)\b", re.I)
LINE = re.compile(r"[\w./-]+\.[a-z]{1,5}(?::| lines? )\d+")
TRIED = re.compile(r"^\W*tried\W{1,6}(?!none\b|nothing\b)\S[^\n]{14,}", re.I | re.M)
IMPROVE = re.compile(r"^\W*improve(?:ment)?\W{1,6}(?!none\W*$|nothing\W*$|no\W*$)\S[^\n]{14,}", re.I | re.M)
NO_IDEA = re.compile(r"^\W*improve(?:ment)?\W{1,6}(?:none|nothing|no)\b", re.I | re.M)
WAIT_DAYS, CANT = 3, "it couldn't check"
# 1 Jan 2027, Akhil: each side finds the loopholes of the other's work and contributes to it, "this is the standard to every task". Older answers keep the old measure.
SINCE = dt.datetime(2027, 1, 1, 15, 0, tzinfo=dt.timezone.utc)
FORM = ("Result: works, fails or couldn't check. Tried: the ways you tried to break it. Ran: the exact commands and what came out (without a run the result is "
        "couldn't check). Worst fault: file:line and how to see it, or none found. Improve: one change that makes this work better, exact enough to apply, and the "
        "test that shows it helps; if nothing would, none, because and the reason.")
OTHER = {"antigravity": "claude", "claude": "antigravity"}
NAMES = {"antigravity": "Google Antigravity", "claude": "Claude", "brain": "the company brain"}


def when(text):
    return dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))


def worth(body, both=True):
    """One answer -> (works | fails | partial | unknown, why in a few words). "Works" needs a run that is named, the ways it was attacked and an improvement;
    "fails" needs a run, and a fault with only its line is "partial" until somebody saw it happen. both=False is the measure of before SINCE."""
    m = SAID.search(body) or BARE.search(body)
    ran, line = bool(RAN.search(body)) and not NOT_RUN.search(body), bool(LINE.search(body))
    lined = ("partial", "a fault with its line, but no test that shows it") if both else ("fails", "it names a run or the line of code")
    if not m:
        return lined if FAULT.search(body) and line else ("unknown", "it doesn't say works, fails or couldn't check")
    said = next(g for g in m.groups() if g).lower()
    if said.startswith("could"):
        return "unknown", CANT
    if said == "works":
        if not ran:
            return "unknown", "it says works but names no run"
        if both and not TRIED.search(body):
            return "unknown", "it only agrees: it doesn't say how it tried to break the work"
        if both and not IMPROVE.search(body):
            return "unknown", "it brings no improvement, and no reason why none would help"
        return "works", "it names what it ran" + (", what it attacked and what would be better" if both else "")
    return ("fails", "it names what it ran") if ran else lined if line else ("unknown", "it says fails but shows no run and no line of code")


def gives(body):
    """An improvement the owner has to answer."""
    return bool(IMPROVE.search(body)) and not NO_IDEA.search(body)


def whole(msgs, m):
    """An answer can come in parts: all words of the same reader to the same ask from the same note."""
    same = [x for x in msgs if x["from"] == m["from"] and x["thread"] == m["thread"] and x.get("refs") == m.get("refs") and x.get("reply_to") == m.get("reply_to")]
    return "\n".join(x["body"] for x in same) if m.get("refs") else m["body"]


def reads(msgs):
    """Answers of the one who was asked to read. The owner's own words in the same thread are no read of the work."""
    by_id = {m["id"]: m for m in msgs}
    own = {m["thread"] for m in msgs if m.get("kind") == "ask" and m.get("to") == "claude" and READ.fullmatch(str(m.get("thread")))}   # Antigravity's own work
    out = []
    for m in msgs:
        if m.get("from") not in OTHER or m.get("kind") not in ("reply", "review_note") or not READ.fullmatch(str(m.get("thread"))):
            continue
        ask = by_id.get(m.get("reply_to")) or {}
        reader = "claude" if m["thread"] in own else "antigravity"
        if m["from"] == reader and (reader == "antigravity" or (ask.get("kind") == "ask" and ask.get("to") == "claude")):
            out.append(m)
    return out


def run(root, bridge, work, now, paused=False):
    if paused:
        return []
    msgs, did, seen = bridge.everything(root), [], set()
    for m in reads(msgs):
        if "brain" in m.get("acked_by", []):
            continue
        body, reader = whole(msgs, m), m["from"]
        result, why = worth(body, when(m["at"]) >= SINCE)
        bridge.ack(root, m["id"], "brain", f"{result}: {why}")
        no, note = int(READ.fullmatch(m["thread"])[1]), (m["thread"], str(m.get("refs")), m.get("reply_to"))
        if note in seen:
            continue
        seen.add(note)
        did.append(f"{m['thread']}: {result}, {why}")
        points = [w for w, there in (("the fault", result in ("fails", "partial")), ("the improvement", gives(body))) if there]
        if points and reader == "antigravity":
            item = {"id": f"READ-{no}-{hashlib.sha256(m['id'].encode()).hexdigest()[:5]}", "title": f"Antigravity's read of pull request {no}: answer {' and '.join(points)}",
                    "waits": "claude", "status": "open", "touched": now.isoformat(timespec="seconds"),
                    "next": [f"Read the thread: python3 00-hq/crew/bridge.py thread {m['thread']}", f"Answer {' and '.join(points)} there: done, with a test that failed before, or refused, with the reason."]}
            bad = work.problems(item, root)
            did.append(f"{item['id']} saved for Claude" if not bad and work.save(root, item) is not False else f"no job saved: {'; '.join(bad)}")
        elif points:
            bridge.send(root, "brain", "antigravity", "review_note", f"Claude has read your change {no}: its answer is in this thread. It's your work, so answer {' and '.join(points)} here: "
                        "done, with a test that failed before, or refused, with the reason.", thread=m["thread"], reply_to=m["id"], pr=no, commit=m.get("commit", ""))
            did.append(f"{m['thread']}: Antigravity asked to answer {' and '.join(points)}")
        if result in ("unknown", "partial") and why != CANT and len([a for a in msgs if a["thread"] == m["thread"] and a["kind"] == "ask" and a.get("to") == reader and a.get("commit") == m.get("commit")]) < 2:
            bridge.send(root, "brain", reader, "ask", f"Your answer on {m['thread']} doesn't count yet: {why}. Please answer once more. {FORM}",
                        thread=m["thread"], reply_to=m["id"], pr=no, commit=m.get("commit", ""))
            did.append(f"{m['thread']}: asked once more")
    return did


def entries(msgs, now):
    """Every second read in the record's form. An ask that got no answer in WAIT_DAYS is there too, so nobody takes silence for a pass."""
    out, done = [], set()
    by_id = {m["id"]: m for m in msgs}
    for m in reads(msgs):
        note = (m["thread"], str(m.get("refs")), m.get("reply_to"))
        if note in done:
            continue
        done.add(note)
        ask, body = by_id.get(m.get("reply_to")) or {}, whole(msgs, m)
        result, why = worth(body, when(m["at"]) >= SINCE)
        out.append(entry(m, m["from"], NAMES[m["from"]], ask.get("body") or f"A second read ({m['thread']})", result, why, body))
    answered = {m.get("reply_to") for m in msgs} | {m["id"] for m in msgs if m.get("acked_by")}
    for a in msgs:
        if a.get("kind") == "ask" and (a.get("to") == "antigravity" or a.get("to") == "claude" and READ.fullmatch(str(a.get("thread")))) and a["id"] not in answered and now - when(a["at"]) >= dt.timedelta(days=WAIT_DAYS):
            out.append(entry(a, a["from"], NAMES.get(a["from"], a["from"]), a["body"], "unknown", f"{'Antigravity' if a['to'] == 'antigravity' else 'Claude'} hasn't answered in {WAIT_DAYS} days", ""))
    return out


def entry(m, kind, name, asked, result, why, body):
    at = when(m["at"])
    pr = [f"PR{m['pr']}"] if m.get("pr") else []
    return {"id": f"{at:%Y%m%dT%H%M%SZ}-{kind}-{re.sub(r'[^a-z0-9]+', '-', m['thread'].lower()).strip('-')[:40]}", "at": f"{at:%Y-%m-%dT%H:%M:%SZ}",
            "who": {"kind": kind, "name": name, "known_by": f"inbox {m['id']}"}, "asked": asked[:400], "changed": "nothing, a second read",
            "where": pr or [f"inbox thread {m['thread']}"], "cause": body[:600] if result in ("fails", "partial") else "",
            "proof": [f"inbox {m['id']}" + (f", commit {m['commit']}" if m.get("commit") else ""), why], "checked_by": "", "result": result, "replaces": "",
            "next": {"works": "the owner answers the improvement, then the usual checks and the usual yes", "fails": "the owner makes the fault happen, then fixes or refuses it",
                     "partial": "a test that shows the fault"}.get(result, "a read that attacks the work and shows what was run"),
            "known": "seen"}


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import bridge
    here = bridge.git(os.getcwd(), "rev-parse", "--show-toplevel").stdout.strip()
    print(json.dumps(entries(bridge.everything(here), dt.datetime.now(dt.timezone.utc)), ensure_ascii=False, indent=1))
