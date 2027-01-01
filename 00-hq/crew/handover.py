#!/usr/bin/env python3
"""The handover to Antigravity when Claude runs out (1 Jan 2027, Akhil: "If you are out of tokens before Monday has it over to antigravity like wise
same for all the tasks"). It works with no Claude session alive, because the notes are written while Claude still works. No model runs here.

Each Claude session keeps one note per piece of work in the shared inbox and saves it again after every finished step; the newest one counts:

  python3 00-hq/crew/handover.py save gold-brain --task "One final gold bot" --urgent 1 --due 2027-01-04 --done "..." --next "step" "step" \\
          --files "branch x, folder y" --ask "none" --never "open the 2026 numbers" [--doc "handover-gold in the gold folder"]
  python3 00-hq/crew/handover.py list            most urgent first, whole notes
  python3 00-hq/crew/handover.py close NAME      the work is finished

The list is public. Gold results, customers, money and keys go in the private Doc, and --doc says which one.
run() is called twice an hour by carry_on.py: after OUT_MIN without a sign of Claude it asks Antigravity to take over, most urgent first. When Claude is
back it takes that ask back. An ask is never Akhil's yes, so the last line of every ask says what nobody may do without him."""
import argparse, datetime as dt, os, re, sys

OUT_MIN, AGAIN_H, TOP, OLD_DAYS = 180, 24, 5, 7
PRE, ASK = "handover-", "handover"
NAME = re.compile(r"[a-z0-9][a-z0-9-]{1,40}")
DAY = re.compile(r"20\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])")
FIELDS = ("Task", "Urgent", "Due", "Done", "Files", "Questions for Akhil", "Never", "Private Doc")
NEVER = ("Never without Akhil's own yes: a real-money account or trade, a change on the demo or on a server, a payment, an account, terms, a secret, a public post, "
         "a message to a customer, a merge, a site deploy.")


def when(text):
    return dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))


def text(f):
    return "\n".join(f"{k}: {str(f[k]).strip()}" for k in FIELDS if str(f.get(k) or "").strip())


def read(m):
    """One saved message -> its fields."""
    f = {}
    for line in str(m.get("body")).split("\n"):
        k, sep, v = line.partition(": ")
        if sep and k in FIELDS:
            f[k] = v.strip()
    return {**f, "name": m["thread"][len(PRE):], "at": m["at"], "id": m["id"], "next": m.get("next") or [], "branch": m.get("branch") or ""}


def faults(name, f, nxt):
    """[] when somebody who knows nothing of the work could go on with it."""
    bad = [] if NAME.fullmatch(name) else ["the name may hold only small letters, numbers and hyphens"]
    bad += [f"say what this is: {k}" for k in ("Task", "Done", "Files", "Questions for Akhil", "Never") if not str(f.get(k) or "").strip()]
    if str(f.get("Urgent")) not in ("1", "2", "3"):
        bad.append("Urgent is 1 (first), 2 or 3")
    if f.get("Due") and not DAY.fullmatch(str(f["Due"])):
        bad.append("write the due day as 2027-01-04")
    if not [n for n in nxt if n.strip()]:
        bad.append("give the next step")
    if "\n" in "".join(str(v) for v in f.values()):
        bad.append("one line for each field")
    return bad


def saved(msgs):
    return [m for m in msgs if m.get("from") == "claude" and m.get("kind") == "handoff" and str(m.get("thread")).startswith(PRE)]


def notes(msgs):
    """The newest note of each piece of work, most urgent first. A closed one is gone."""
    last = {m["thread"]: m for m in saved(msgs)}
    got = [read(m) for m in last.values() if "claude" not in m.get("acked_by", []) and m.get("body") != "closed"]
    return sorted(got, key=lambda f: (f.get("Urgent") or "3", f.get("Due") or "9999", f["at"]))


def save(root, bridge, name, f, nxt, branch=""):
    bad = faults(name, f, nxt)
    if bad:
        return None, bad
    before = [m for m in saved(bridge.everything(root)) if m["thread"] == PRE + name and not m.get("acked_by")]
    msg, bad = bridge.send(root, "claude", "antigravity", "handoff", text(f), thread=PRE + name, branch=branch, next_steps=nxt[:5])
    for m in before if msg else []:   # only the newest stays open for Antigravity
        bridge.ack(root, m["id"], "brain", "a newer note is there")
    return msg, bad


def words(last, got, now):
    lines = [f"Claude is out of time: no sign of it since {last:%Y-%m-%dT%H:%MZ}. Take over its work, most urgent first. Read the whole note before you start "
             "(python3 00-hq/crew/handover.py list), and say in its thread what you take."]
    for i, f in enumerate(got[:TOP], 1):
        old = " (an old note, check it first)" if now - when(f["at"]) > dt.timedelta(days=OLD_DAYS) else ""
        lines.append(f"{i}. {f['name']}{old}: {f.get('Task', '')[:70]}. Next: {f['next'][0][:110] if f['next'] else 'see the note'}" + (f" Private Doc: {f['Private Doc'][:60]}." if f.get("Private Doc") else ""))
    lines.append("Work on a branch ag/<name> or as a patch in the private Doc, with tests. Save what you did in the same thread, so Claude can attack and improve it when it is back.")
    return "\n".join([*lines, NEVER])


def run(root, bridge, now, last, paused=False):
    """-> what it did. Asked once per stop, and once more for each further day that Claude stays away."""
    if paused or not last:
        return []
    msgs = bridge.everything(root)
    asked = [m for m in msgs if m.get("from") == "brain" and m.get("kind") == "ask" and m.get("thread") == ASK]
    waiting = [m for m in asked if not m.get("acked_by")]
    if (now - last).total_seconds() / 60 < OUT_MIN:
        back = [m for m in waiting if when(m["at"]) < last]
        for m in back:
            bridge.ack(root, m["id"], "brain", "Claude is back: finish the step you are in, save it in its thread, and leave the rest")
        return ["Claude is back, the ask is taken back"] if back else []
    got = notes(msgs)
    if not got or any(now - when(m["at"]) < dt.timedelta(hours=AGAIN_H) and when(m["at"]) > last for m in asked):
        return []
    for m in waiting:
        bridge.ack(root, m["id"], "brain", "a newer list is there")
    msg, bad = bridge.send(root, "brain", "antigravity", "ask", words(last, got, now), thread=ASK)
    return [f"asked Antigravity to take over, {got[0]['name']} first" if msg else f"not asked: {'; '.join(bad)}"]


def show(got):
    return "\n\n".join(f"## {f['name']} (saved {f['at'][:16]}Z)\n" + "\n".join(f"{k}: {f[k]}" for k in FIELDS if f.get(k)) + (f"\nBranch: {f['branch']}" if f["branch"] else "")
                       + "".join(f"\n{i}. {n}" for i, n in enumerate(f["next"], 1)) for f in got) + f"\n\n{NEVER}" if got else "No handover note is open."


def main(argv=None):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import bridge
    p = argparse.ArgumentParser(description="Handover notes for Antigravity")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("save")
    s.add_argument("name")
    for k in ("task", "done", "files", "never"):
        s.add_argument(f"--{k}", required=True)
    s.add_argument("--ask", required=True, help="questions that only Akhil can answer, or none")
    s.add_argument("--next", nargs="+", required=True)
    s.add_argument("--urgent", required=True, choices=("1", "2", "3"))
    for k in ("due", "doc", "branch"):
        s.add_argument(f"--{k}", default="")
    sub.add_parser("list")
    sub.add_parser("close").add_argument("name")
    a = p.parse_args(argv)
    root = bridge.git(os.getcwd(), "rev-parse", "--show-toplevel").stdout.strip()
    if a.cmd == "list":
        print(show(notes(bridge.everything(root))))
        return 0
    if a.cmd == "close":
        mine = [m for m in saved(bridge.everything(root)) if m["thread"] == PRE + a.name]
        for m in mine[-1:]:
            bridge.ack(root, m["id"], "claude", "finished")
        print("closed" if mine else "no such note")
        return 0 if mine else 1
    f = {"Task": a.task, "Urgent": a.urgent, "Due": a.due, "Done": a.done, "Files": a.files, "Questions for Akhil": a.ask, "Never": a.never, "Private Doc": a.doc}
    msg, bad = save(root, bridge, a.name, f, a.next, a.branch)
    print("\n".join("- " + b for b in bad) if bad else f"Saved {a.name} ({msg['id']})")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
