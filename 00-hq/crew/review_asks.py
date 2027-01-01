#!/usr/bin/env python3
"""The brain asks Antigravity to attack and improve Claude's open changes, and Claude to do the same to Antigravity's, without a session (31 Dec 2026, Akhil: "For the whole kalpalabs use antigravity
and fetch and validate everything between the both of your work in between and brain involved"). The rule in words: BOTH-WAYS.md.

Twice an hour carry_on.py calls run(). It looks at the open pull requests, riskiest first (review.py risk: payments, trading, licences,
customer messages, legal pages, databases), and leaves one ask per change in the shared inbox (bridge.py). Everything Antigravity changes is read
by Claude, whatever it touches. An ask names the exact commit; a new
commit is a new ask, at most one a day for each pull request. No model runs here and nothing is merged, closed or commented on."""
import datetime as dt, re

from answers import FORM

LEAST, AT_ONCE, LOOK, FRESH_DAYS, WAIT_DAYS = 60, 4, 30, 14, 3   # 60 = databases and up; 4 = one day of Antigravity's four runs
CLAUDES = 2                                                       # asks that may wait for Claude at the same time
ITS_OWN = re.compile(r"^(ag|agy)/")                               # Antigravity's own work is read by Claude, never by itself
NOT_NOW = re.compile(r"do not merge|research only", re.I)
GOLD = "07-trading/"   # gold keeps its own lane: Antigravity checks those rules blind, and these changes hold our results (1 Jan 2027: 3 of the
                       # first 4 asks were gold, one of them the very change the blind check must not open)


def when(text):
    return dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))


def words(pr, sha, title=True):
    name = f", \"{pr['title'][:140]}\"," if title else ""
    return (f"Read pull request {pr['number']}{name} at commit {sha}. Find its loopholes: the wrong input, the same step twice, a service that is down, a customer "
            "who pays and gets nothing, a claim that isn't true. Put a test behind each fault and run the change's own tests. Then contribute: what would make this "
            "work better for the one who uses or pays for it? Agreeing is no answer. Change nothing in the pull request. A hole that a stranger could use: say only "
            f"that there is one, the details go to the private Doc. Answer in this thread and end with these lines. {FORM}")


def open_asks(msgs, now, to="antigravity"):
    """Asks still waiting. An answer or any receipt closes one; after WAIT_DAYS it no longer holds up the others."""
    answered = {m.get("reply_to") for m in msgs}
    return [m for m in msgs if m.get("kind") == "ask" and m.get("to") == to and m.get("pr") and not m.get("acked_by")
            and m["id"] not in answered and now - when(m["at"]) < dt.timedelta(days=WAIT_DAYS)]


def choose(pulls, msgs, risk, now, free, to="antigravity"):
    """-> [(pull request, commit)], riskiest first, never the same commit twice and one ask a day for each pull request. Nobody gets their own work."""
    asked = [m for m in msgs if m.get("kind") == "ask" and m.get("pr")]
    out = []
    for pr in pulls[:LOOK]:
        no, sha = pr["number"], pr["head"]["sha"][:9]
        mine = [m for m in asked if m["pr"] == no]
        if (bool(ITS_OWN.match(pr["head"]["ref"])) != (to == "claude") or NOT_NOW.search(pr["title"]) or now - when(pr["updated_at"]) > dt.timedelta(days=FRESH_DAYS)
                or any(m.get("commit") == sha or now - when(m["at"]) < dt.timedelta(days=1) for m in mine)):
            continue
        r = risk(no)
        if r >= LEAST or (to == "claude" and r >= 0):
            out.append((r, no, pr, sha))
    return [(pr, sha) for _, _, pr, sha in sorted(out, key=lambda x: (-x[0], x[1]))[:max(0, free)]]


def run(root, bridge, api, risk_of, now, paused=False):
    """Leaves up to AT_ONCE waiting asks in the inbox. -> what it did, in short lines."""
    if paused:
        return []
    msgs = bridge.everything(root)
    room = {to: most - len(open_asks(msgs, now, to)) for to, most in (("antigravity", AT_ONCE), ("claude", CLAUDES))}
    if max(room.values()) <= 0:
        return []
    pulls = api("pulls?state=open&sort=updated&direction=desc&per_page=100")

    def risk(no):
        files = [f["filename"] for f in api(f"pulls/{int(no)}/files?per_page=100")]
        return -1 if any(f.startswith(GOLD) for f in files) else risk_of(files)
    did = []
    for to, free in room.items():
        for pr, sha in choose(pulls, msgs, risk, now, free, to) if free > 0 else []:
            for title in (True, False):   # a title the public inbox refuses is left out, not the ask
                msg, bad = bridge.send(root, "brain", to, "ask", words(pr, sha, title), thread=f"read-{pr['number']}", pr=pr["number"], commit=sha)
                if msg:
                    did.append(f"asked {'Claude ' if to == 'claude' else ''}for a read of {pr['number']} at {sha}")
                    break
            else:
                did.append(f"{pr['number']}: not asked ({'; '.join(bad)})")
    return did
