#!/usr/bin/env python3
"""The brain collects Antigravity's answers by itself, and they stand in the shared record (1 Jan 2027, Akhil: "Build automatic thing ... 3 side
communication you brain and gravity everyone on same"). The rules in words: BOTH-WAYS.md. No model runs here.

  run()      twice an hour (carry_on.py). Each answer to a read-<pull request> ask gets the brain's receipt with what it is worth. A fault becomes a
             job for Claude. An answer that shows no run and no line of code is asked for once more, and counts as "not checked" until then.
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
WAIT_DAYS, CANT = 3, "it couldn't check"


def when(text):
    return dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))


def worth(body):
    """One answer -> (works | fails | unknown, why in a few words). "Works" needs a run that is named; "fails" a run or a file with its line."""
    m = SAID.search(body) or BARE.search(body)
    ran, line = bool(RAN.search(body)) and not NOT_RUN.search(body), bool(LINE.search(body))
    if not m:
        return ("fails", "it names a fault and its line") if FAULT.search(body) and line else ("unknown", "it doesn't say works, fails or couldn't check")
    said = next(g for g in m.groups() if g).lower()
    if said.startswith("could"):
        return "unknown", CANT
    if said == "works":
        return ("works", "it names what it ran") if ran else ("unknown", "it says works but names no run")
    return ("fails", "it names a run or the line of code") if ran or line else ("unknown", "it says fails but shows no run and no line of code")


def whole(msgs, m):
    """An answer can come in parts: all of Antigravity's words to the same ask from the same note."""
    same = [x for x in msgs if x["from"] == "antigravity" and x["thread"] == m["thread"] and x.get("refs") == m.get("refs") and x.get("reply_to") == m.get("reply_to")]
    return "\n".join(x["body"] for x in same) if m.get("refs") else m["body"]


def reads(msgs):
    return [m for m in msgs if m.get("from") == "antigravity" and m.get("kind") in ("reply", "review_note") and READ.fullmatch(str(m.get("thread")))]


def run(root, bridge, work, now, paused=False):
    if paused:
        return []
    msgs, did, seen = bridge.everything(root), [], set()
    for m in reads(msgs):
        if "brain" in m.get("acked_by", []):
            continue
        result, why = worth(whole(msgs, m))
        bridge.ack(root, m["id"], "brain", f"{result}: {why}")
        no, note = int(READ.fullmatch(m["thread"])[1]), (m["thread"], str(m.get("refs")), m.get("reply_to"))
        if note in seen:
            continue
        seen.add(note)
        did.append(f"{m['thread']}: {result}, {why}")
        if result == "fails":
            item = {"id": f"READ-{no}-{hashlib.sha256(m['id'].encode()).hexdigest()[:5]}", "title": f"Antigravity found a fault in pull request {no}: see it happen, then fix or refuse it",
                    "waits": "claude", "status": "open", "touched": now.isoformat(timespec="seconds"),
                    "next": [f"Read the thread: python3 00-hq/crew/bridge.py thread {m['thread']}", "Make the fault happen. Fixed needs a test that failed before; refused needs the reason. Answer in the same thread."]}
            bad = work.problems(item, root)
            did.append(f"{item['id']} saved for Claude" if not bad and work.save(root, item) is not False else f"no job saved: {'; '.join(bad)}")
        elif result == "unknown" and why != CANT and len([a for a in msgs if a["thread"] == m["thread"] and a["kind"] == "ask" and a.get("commit") == m.get("commit")]) < 2:
            bridge.send(root, "brain", "antigravity", "ask", f"Your answer on {m['thread']} doesn't count yet: {why}. Please answer once more with three lines. "
                        "Result: works, fails or couldn't check. Ran: the exact command and what came out. Worst fault: its file with the line, and how to see it. "
                        "If nothing was run, the result is couldn't check.", thread=m["thread"], reply_to=m["id"], pr=no, commit=m.get("commit", ""))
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
        result, why = worth(body)
        out.append(entry(m, "antigravity", "Google Antigravity", ask.get("body") or f"A second read ({m['thread']})", result, why, body))
    answered = {m.get("reply_to") for m in msgs} | {m["id"] for m in msgs if m.get("acked_by")}
    for a in msgs:
        if a.get("kind") == "ask" and a.get("to") == "antigravity" and a["id"] not in answered and now - when(a["at"]) >= dt.timedelta(days=WAIT_DAYS):
            out.append(entry(a, a["from"], "the company brain" if a["from"] == "brain" else "Claude", a["body"], "unknown", f"Antigravity hasn't answered in {WAIT_DAYS} days", ""))
    return out


def entry(m, kind, name, asked, result, why, body):
    at = when(m["at"])
    pr = [f"PR{m['pr']}"] if m.get("pr") else []
    return {"id": f"{at:%Y%m%dT%H%M%SZ}-{kind}-{re.sub(r'[^a-z0-9]+', '-', m['thread'].lower()).strip('-')[:40]}", "at": f"{at:%Y-%m-%dT%H:%M:%SZ}",
            "who": {"kind": kind, "name": name, "known_by": f"inbox {m['id']}"}, "asked": asked[:400], "changed": "nothing, a second read",
            "where": pr or [f"inbox thread {m['thread']}"], "cause": body[:600] if result == "fails" else "",
            "proof": [f"inbox {m['id']}" + (f", commit {m['commit']}" if m.get("commit") else ""), why], "checked_by": "", "result": result, "replaces": "",
            "next": {"works": "the usual checks and the usual yes", "fails": "Claude makes the fault happen, then fixes or refuses it"}.get(result, "a read that shows what was run"),
            "known": "seen"}


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import bridge
    here = bridge.git(os.getcwd(), "rev-parse", "--show-toplevel").stdout.strip()
    print(json.dumps(entries(bridge.everything(here), dt.datetime.now(dt.timezone.utc)), ensure_ascii=False, indent=1))
