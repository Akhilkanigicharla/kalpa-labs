#!/usr/bin/env python3
"""Two-way communication bridge between Claude, Google Antigravity, the company brain and Akhil.

Stored on the existing `open-work` branch inside `bridge/` so `open_work.py` and `agy_list.py`
keep ignoring it automatically. One immutable JSON file per message (`msg-...json`) and per ack
(`ack-...json`), so concurrent agents never collide. Zero extra servers, zero new secrets.
Every text passes public-repo safety checks (keys, emails, phones, Google tokens, raw IPs, private.py).

  python3 00-hq/crew/bridge.py send --from antigravity --to claude --kind handoff --body "..."
  python3 00-hq/crew/bridge.py inbox --for claude --unread
  python3 00-hq/crew/bridge.py thread crew-bridge
  python3 00-hq/crew/bridge.py ack msg-... --by claude --note "read and queued"
  python3 00-hq/crew/bridge.py status
  python3 00-hq/crew/bridge.py doctor
"""
import argparse, datetime as dt, json, os, re, secrets, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import open_work as W  # noqa: E402
from crew import git, now  # noqa: E402
from review import ADDRESS, SECRET  # noqa: E402

DIR = "bridge"
ACTORS = ("claude", "antigravity", "brain", "akhil")
SENDERS = ACTORS[:3]  # never "akhil": a message can't speak for him, and no message is ever his yes
TO_ALLOWED = (*ACTORS, "any")
KINDS = ("ask", "reply", "handoff", "review_note", "status", "alert")
SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
MSG_ID = re.compile(r"msg-\d{8}T\d{6}Z-[a-z]+-[a-f0-9]{6}")
GOOGLE_KEY = re.compile(r"\b1//0[\w-]{20,}|\bya29\.[\w.-]{10,}")
IPV4 = re.compile(r"(?<!\d)(?:\d{1,3}\.){3}\d{1,3}(?!\d)")
DOOR_FILE = "door-antigravity.json"
SILENT_MIN = 100
MAX_BODY = 2000
MAX_NEXT = 5


def _private():
    path = os.path.join(HERE, "..", "brain")
    if path not in sys.path:
        sys.path.insert(0, path)
    import private
    return private


def _is_ip(text):
    for m in IPV4.finditer(text or ""):
        parts = [int(p) for p in m.group(0).split(".")]
        if all(0 <= p <= 255 for p in parts):
            return True
    return False


def make_id(sender, at=None):
    t = at or now()
    return f"msg-{t:%Y%m%dT%H%M%SZ}-{sender}-{secrets.token_hex(3)}"


def problems(msg):
    """[] when a bridge message is safe and valid for the public `open-work` branch."""
    bad = []
    if msg.get("from") not in SENDERS:
        bad.append(f"unknown sender '{msg.get('from')}'")
    if msg.get("to") not in TO_ALLOWED:
        bad.append(f"unknown recipient '{msg.get('to')}'")
    if msg.get("kind") not in KINDS:
        bad.append(f"unknown kind '{msg.get('kind')}'")
    if not str(msg.get("body") or "").strip():
        bad.append("body is required")
    if len(str(msg.get("body") or "")) > MAX_BODY:
        bad.append(f"body exceeds {MAX_BODY} chars")
    if not SLUG.fullmatch(str(msg.get("thread") or "")):
        bad.append("thread may only use letters, digits, dot, underscore, hyphen")
    if len(msg.get("next") or []) > MAX_NEXT:
        bad.append(f"at most {MAX_NEXT} next items")
    if msg.get("reply_to") and not MSG_ID.fullmatch(str(msg["reply_to"])):
        bad.append("reply_to must be a msg-... id")
    blob = json.dumps({k: v for k, v in msg.items() if k not in ("at", "id", "v", "reply_to")}, ensure_ascii=False)
    if SECRET.search(blob) or GOOGLE_KEY.search(blob):
        bad.append("secret or token found (refused on public branch)")
    if ADDRESS.search(blob):
        bad.append("email address found (refused on public branch)")
    if W.PHONE.search(blob):
        bad.append("phone number found (refused on public branch)")
    if _is_ip(blob):
        bad.append("IPv4 address found (refused on public branch)")
    more = _private().found(blob)
    if more and not any("refused on public branch" in b for b in bad):
        bad.append(f"private data found ({', '.join(more)})")
    return bad


def _read_bridge(root, sha):
    if not sha:
        return [], {}
    r = git(root, "ls-tree", "--name-only", f"{sha}:{DIR}", ok=False)
    if r.returncode != 0:
        return [], {}
    msgs, acks = [], {}
    for name in r.stdout.split():
        if not name.endswith(".json"):
            continue
        try:
            obj = json.loads(git(root, "show", f"{sha}:{DIR}/{name}").stdout)
        except ValueError:
            continue
        if not isinstance(obj, dict):
            continue
        if name.startswith("msg-") and obj.get("id"):
            msgs.append(obj)
        elif name.startswith("ack-") and obj.get("msg_id") and obj.get("by") in SENDERS:   # Akhil's own yes is never read from here
            acks.setdefault(obj["msg_id"], []).append(obj)
    msgs.sort(key=lambda m: (str(m.get("at") or ""), str(m.get("id") or "")))
    return msgs, acks


def _door(root, sha):
    if not sha:
        return None
    r = git(root, "show", f"{sha}:{DOOR_FILE}", ok=False)
    if r.returncode != 0:
        return None
    try:
        return json.loads(r.stdout)
    except ValueError:
        return None


def send(root, sender, to, kind, body, thread="general", reply_to="", job="", pr=0, branch="", commit="", next_steps=None, refs=None):
    at = now()
    mid = make_id(sender, at)
    msg = {"v": 1, "id": mid, "thread": thread, "from": sender, "to": to, "kind": kind,
           "at": at.isoformat(timespec="microseconds"), "reply_to": reply_to, "job": job, "pr": int(pr or 0),
           "branch": branch, "commit": commit, "body": body.strip(),
           "next": [s.strip() for s in (next_steps or []) if s.strip()], "refs": list(refs or [])}
    bad = problems(msg)
    if bad:
        return None, bad
    W.write(root, f"{DIR}/{mid}.json", lambda old: old or msg, f"bridge: {sender}->{to} {kind} ({mid})")
    return msg, []


def ack(root, msg_id, by, note=""):
    if not MSG_ID.fullmatch(msg_id):
        return None, ["invalid msg_id"]
    if by not in SENDERS:   # an ack "by akhil" would look like his yes
        return None, [f"'{by}' can't confirm a message here"]
    rec = {"v": 1, "msg_id": msg_id, "by": by, "at": now().isoformat(timespec="seconds"), "note": note.strip()[:300]}
    if note:
        blob = json.dumps({"note": rec["note"]}, ensure_ascii=False)
        if SECRET.search(blob) or GOOGLE_KEY.search(blob) or ADDRESS.search(blob) or W.PHONE.search(blob) or _is_ip(blob) or _private().found(blob):
            return None, ["private data found in ack note"]
    W.write(root, f"{DIR}/ack-{msg_id}-{by}.json", lambda old: old or rec, f"bridge: ack {msg_id} by {by}")
    return rec, []


def everything(root):
    """Every message with who has given a receipt for it (review_asks.py)."""
    msgs, acks = _read_bridge(root, W.fetch(root))
    return [{**m, "acked_by": [a["by"] for a in acks.get(m["id"], [])]} for m in msgs]


def settled(kind, actor, acked_by):
    """Nothing left to do for the actor: read by them, or an ask or handoff that somebody has taken back. A receipt on a reply takes nothing back."""
    return actor in acked_by or (kind in ("ask", "handoff") and bool(acked_by))


def inbox(root, actor, unread=False):
    return [m for m in everything(root) if m.get("to") in (actor, "any") and m.get("from") != actor and not (unread and settled(m["kind"], actor, m["acked_by"]))]


def thread_view(root, tid):
    msgs, acks = _read_bridge(root, W.fetch(root))
    return [{**m, "acks": acks.get(m["id"], [])} for m in msgs if m.get("thread") == tid]


def status(root):
    sha = W.fetch(root)
    msgs, acks = _read_bridge(root, sha)
    door = _door(root, sha)
    door_age = None
    if door and door.get("at"):
        try:
            t = dt.datetime.fromisoformat(str(door["at"]).replace("Z", "+00:00"))
            door_age = int((now() - t).total_seconds() // 60)
        except ValueError:
            door_age = None
    unread = {}
    for a in ACTORS:
        unread[a] = sum(1 for m in msgs if m.get("to") in (a, "any") and m.get("from") != a and not settled(m["kind"], a, [x.get("by") for x in acks.get(m["id"], [])]))
    latest = {}
    for a in ACTORS:
        mine = [m for m in msgs if m.get("from") == a]
        if mine:
            latest[a] = {"id": mine[-1]["id"], "at": mine[-1]["at"], "kind": mine[-1]["kind"], "thread": mine[-1]["thread"]}
    return {"branch": W.BRANCH, "sha": sha[:7] if sha else "", "messages": len(msgs), "unread": unread, "latest": latest,
            "door": {"state": (door or {}).get("state", "missing"), "age_min": door_age, "stale": door_age is None or door_age > SILENT_MIN,
                     "left": (door or {}).get("left", {})}}


def doctor(root):
    sha = W.fetch(root)
    if not sha:
        return ["open-work branch not found or empty"]
    issues = []
    r = git(root, "ls-tree", "--name-only", f"{sha}:{DIR}", ok=False)
    if r.returncode == 0:
        for name in r.stdout.split():
            if not name.endswith(".json"):
                continue
            try:
                obj = json.loads(git(root, "show", f"{sha}:{DIR}/{name}").stdout)
            except ValueError:
                issues.append(f"corrupt JSON: {DIR}/{name}")
                continue
            if name.startswith("msg-"):
                issues += [f"{name}: {b}" for b in problems(obj)]
            elif name.startswith("ack-") and (not isinstance(obj, dict) or obj.get("by") not in SENDERS
                                              or name != f"ack-{obj.get('msg_id')}-{obj['by']}.json"):
                issues.append(f"{name}: not written by one of {', '.join(SENDERS)}, ignored")
    st = status(root)
    if st["door"]["state"] == "missing":
        issues.append("door-antigravity.json missing (worker not switched on yet)")
    elif st["door"]["stale"]:
        issues.append(f"door-antigravity.json stale ({st['door']['age_min']} min old)")
    return issues


def _fmt(m):
    tag = f" [acked: {', '.join(m['acked_by'])}]" if m.get("acked_by") else ""
    meta = " ".join(p for p in (f"pr=#{m['pr']}" if m.get("pr") else "", f"job={m['job']}" if m.get("job") else "",
                                f"branch={m['branch']}" if m.get("branch") else "") if p)
    lines = [f"{m['id']} ({m['at']}) {m['from']} -> {m['to']} [{m['kind']}] #{m['thread']}{tag}" + (f" ({meta})" if meta else ""),
             f"  {m['body']}"]
    if m.get("next"):
        lines.append("  next: " + " | ".join(m["next"]))
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description="Two-way Claude <-> Antigravity <-> Brain bridge on open-work.")
    sub = p.add_subparsers(dest="cmd", required=True)
    ps = sub.add_parser("send")
    ps.add_argument("--from", dest="sender", required=True, choices=SENDERS)
    ps.add_argument("--to", required=True, choices=TO_ALLOWED)
    ps.add_argument("--kind", required=True, choices=KINDS)
    ps.add_argument("--thread", default="general")
    ps.add_argument("--reply-to", default="")
    ps.add_argument("--job", default="")
    ps.add_argument("--pr", type=int, default=0)
    ps.add_argument("--branch", default="")
    ps.add_argument("--commit", default="")
    ps.add_argument("--body", required=True)
    ps.add_argument("--next", nargs="*", default=[])
    ps.add_argument("--refs", nargs="*", default=[])
    pi = sub.add_parser("inbox")
    pi.add_argument("--for", dest="actor", required=True, choices=ACTORS)
    pi.add_argument("--unread", action="store_true")
    pi.add_argument("--json", action="store_true")
    pt = sub.add_parser("thread")
    pt.add_argument("thread_id")
    pt.add_argument("--json", action="store_true")
    pa = sub.add_parser("ack")
    pa.add_argument("msg_id")
    pa.add_argument("--by", required=True, choices=SENDERS)
    pa.add_argument("--note", default="")
    pst = sub.add_parser("status")
    pst.add_argument("--json", action="store_true")
    sub.add_parser("doctor")
    a = p.parse_args(argv)
    root = git(os.getcwd(), "rev-parse", "--show-toplevel").stdout.strip()
    if a.cmd == "send":
        msg, bad = send(root, a.sender, a.to, a.kind, a.body, a.thread, a.reply_to, a.job, a.pr, a.branch, a.commit, a.next, a.refs)
        print("\n".join("- " + b for b in bad) if bad else f"Sent {msg['id']} ({msg['from']} -> {msg['to']}, #{msg['thread']})")
        return 1 if bad else 0
    if a.cmd == "inbox":
        got = inbox(root, a.actor, a.unread)
        print(json.dumps(got, ensure_ascii=False, indent=1) if a.json else ("\n\n".join(_fmt(m) for m in got) or "Inbox empty."))
        return 0
    if a.cmd == "thread":
        got = thread_view(root, a.thread_id)
        print(json.dumps(got, ensure_ascii=False, indent=1) if a.json else ("\n\n".join(_fmt(m) for m in got) or "Thread empty."))
        return 0
    if a.cmd == "ack":
        _, bad = ack(root, a.msg_id, a.by, a.note)
        print("\n".join("- " + b for b in bad) if bad else f"Acked {a.msg_id} by {a.by}")
        return 1 if bad else 0
    if a.cmd == "status":
        st = status(root)
        print(json.dumps(st, ensure_ascii=False, indent=1) if a.json else
              f"open-work {st['sha']} | msgs={st['messages']} | unread={st['unread']} | door={st['door']['state']} (age={st['door']['age_min']}m)")
        return 0
    issues = doctor(root)
    print("\n".join("- " + i for i in issues) if issues else "Bridge doctor: OK")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
