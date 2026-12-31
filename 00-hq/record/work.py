#!/usr/bin/env python3
"""The shared work record (31 Dec 2026, Akhil: Claude, Antigravity and the brain must share what work happened, when,
who did it and why, and the brain must give one right answer with its root cause).

Entries: 00-hq/record/entries/<YYYY-MM-DD>/<id>.json, one file each, written once, never edited (a correction is a new
entry with "replaces"). Facts: 00-hq/record/facts/<key>.json, every value the fact has had, one of them current.
The repo is public: nothing private goes here, not even encrypted. Sir's wishes are written in neutral words.

  work.py add --who claude:C65a --known-by session:cse_... --asked "..." --changed "..." --where PR417 --proof run:123 \\
              --result works|fails|partial|unknown [--cause ...] [--checked-by fykh] [--replaces id] [--next ...] [--inferred]
  work.py fact KEY [--set VALUE --unit U --period P --kind real|simulated|plan|count --source S --checked-by W]
  work.py check [--base origin/main] [--warn]     every new entry valid; a PR that changes code carries one
Format: README.md in this folder."""
import argparse
import glob
import json
import math
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
KINDS = ("claude", "antigravity", "brain", "agent", "sir", "unknown")
RESULTS = ("works", "fails", "partial", "unknown")
FACT_KINDS = ("real", "simulated", "plan", "count", "price", "status")
NEED = ("id", "at", "who", "asked", "changed", "where", "proof", "result", "known")
SLUG = re.compile(r"[^a-z0-9]+")


def slug(s):
    return SLUG.sub("-", str(s).lower()).strip("-")[:40] or "x"


def new_id(at, who):
    return f"{at.strftime('%Y%m%dT%H%M%SZ')}-{slug(who['kind'])}-{slug(who['name'])}"


def problems(e):
    """What makes an entry invalid; [] when it is fine."""
    out = [f"missing {k}" for k in NEED if not e.get(k)]
    who = e.get("who") or {}
    if who.get("kind") not in KINDS:
        out.append(f"who.kind must be one of {', '.join(KINDS)}")
    if not who.get("known_by"):
        out.append('who.known_by: a session or job id, or "inferred"')
    if e.get("result") and e["result"] not in RESULTS:
        out.append(f"result must be one of {', '.join(RESULTS)}")
    if e.get("known") not in ("seen", "inferred"):
        out.append('known must be "seen" or "inferred"')
    chk = str(e.get("checked_by") or "").strip().lower()
    if chk and chk in (str(who.get("name", "")).lower(), str(who.get("kind", "")).lower()):
        out.append("checked_by may not be the writer")
    if not isinstance(e.get("where"), list) or not isinstance(e.get("proof"), list):
        out.append("where and proof are lists")
    return out


def add(e, root=ROOT):
    """Write one entry; refuses an invalid one. Returns its path."""
    at = datetime.now(timezone.utc) if not e.get("at") else datetime.strptime(e["at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    e = dict(e, at=at.strftime("%Y-%m-%dT%H:%M:%SZ"))
    e.setdefault("id", new_id(at, e.get("who") or {"kind": "unknown", "name": "x"}))
    bad = problems(e)
    if bad:
        raise ValueError("; ".join(bad))
    d = os.path.join(root, "00-hq/record/entries", e["at"][:10])
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, e["id"] + ".json")
    if os.path.exists(path):
        raise ValueError(f"{e['id']} exists; entries are never edited, write a new one with replaces")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(e, f, indent=1, ensure_ascii=False)
        f.write("\n")
    return path


def entries(root=ROOT):
    out = []
    for p in sorted(glob.glob(os.path.join(root, "00-hq/record/entries/*/*.json"))):
        try:
            out.append(json.load(open(p, encoding="utf-8")))
        except (OSError, ValueError):
            continue
    replaced = {e.get("replaces") for e in out if e.get("replaces")}
    for e in out:
        e["_replaced"] = e["id"] in replaced
        e["_checked"] = bool(e.get("checked_by"))
    return out


def fact_path(key, root=ROOT):
    if not re.fullmatch(r"[a-z0-9_.-]{3,80}", key):
        raise ValueError("fact key: lower-case letters, digits, dot, dash, underscore")
    return os.path.join(root, "00-hq/record/facts", key + ".json")


def fact(key, root=ROOT):
    """{key, kind, unit, period, current: version or None, disputed: [versions], history: [...]}"""
    p = fact_path(key, root)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def set_fact(key, value, unit, period, kind, source, checked_by=None, as_of=None, note="", dispute=False, root=ROOT):
    """A new value: the current one becomes replaced (or, with dispute, both stand as disputed). Real and simulated are
    different facts with different keys, so one never replaces the other."""
    if kind not in FACT_KINDS:
        raise ValueError(f"kind must be one of {', '.join(FACT_KINDS)}")
    f = fact(key, root) or {"key": key, "kind": kind, "unit": unit, "period": period, "history": []}
    if f["kind"] != kind:
        raise ValueError(f"{key} is a {f['kind']} fact; a {kind} value needs its own key")
    v = {"value": value, "unit": unit, "period": period, "as_of": as_of or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
         "source": source, "checked_by": checked_by, "note": note, "status": "disputed" if dispute else "current"}
    for old in f["history"]:
        if old["status"] in ("current", "disputed"):
            old["status"] = "disputed" if dispute else "replaced"
            if not dispute:
                old["replaced_by"] = v["as_of"]
    f["history"].append(v)
    f.update(unit=unit, period=period)
    os.makedirs(os.path.dirname(fact_path(key, root)), exist_ok=True)
    with open(fact_path(key, root), "w", encoding="utf-8") as out:
        json.dump(f, out, indent=1, ensure_ascii=False)
        out.write("\n")
    return f


def current(key, root=ROOT):
    """The value to give today: one current version, or the disputed ones (all of them, never a silent pick)."""
    f = fact(key, root)
    if not f:
        return None
    live = [v for v in f["history"] if v["status"] in ("current", "disputed")]
    return {"key": key, "kind": f["kind"], "values": live, "disputed": len(live) > 1 or any(v["status"] == "disputed" for v in live)}


def say_fact(key, root=ROOT):
    """One plain line, written by code: the value, its unit and period, whether simulated, its source and checker."""
    c = current(key, root)
    if not c:
        return f"{key}: not in the record."
    bits = []
    for v in c["values"]:
        chk = f"checked by {v['checked_by']}" if v.get("checked_by") else "not checked yet"
        bits.append(f"{v['value']} {v['unit']} ({c['kind']}, {v['period']}; source {v['source']}; {chk}; as of {v['as_of']})")
    return f"{key}: " + (" vs ".join(bits) + " - disputed, both shown" if c["disputed"] else bits[0])


def fact_notes(root=ROOT):
    """A fact's correction note is a recorded cause too ("corrects 6047: ..."), so "why" questions find it."""
    out = []
    for p in glob.glob(os.path.join(root, "00-hq/record/facts/*.json")):
        f = json.load(open(p, encoding="utf-8"))
        for v in f["history"]:
            if v.get("note") and v["status"] in ("current", "disputed"):
                out.append({"id": f"fact:{f['key']}@{v['as_of']}", "at": v["as_of"] + "T00:00:00Z", "changed": f"{f['key']} = {v['value']} {v['unit']}",
                            "asked": "", "where": [v["source"]], "cause": v["note"], "checked_by": v.get("checked_by"), "known": "seen",
                            "who": {"kind": "record", "name": "fact " + f["key"]}, "_replaced": False})
    return out


STOP = {"why", "the", "and", "was", "did", "our", "does", "who", "what", "when", "changed", "change", "made", "this", "that", "come", "came", "back", "brain"}


def who(words, root=ROOT, n=5):
    """Who changed something and when: the newest matching entries, with how the writer is known and the checker."""
    terms = [w for w in re.findall(r"[a-z0-9]{3,}", words.lower()) if w not in STOP]
    out = []
    for e in sorted(entries(root), key=lambda e: e["at"], reverse=True):
        text = " ".join(str(e.get(k, "")) for k in ("changed", "where")).lower()
        if terms and all(t in text for t in terms):
            chk = f"checked by {e['checked_by']}" if e.get("checked_by") else "not checked yet"
            out.append(f"{e['at'][:16].replace('T', ' ')} UTC: {e['who']['kind']} ({e['who']['name']}; known by {e['who']['known_by']}, "
                       f"{e['known']}, {chk}): {e['changed']}")
    return out[:n] or ["Nothing in the record matches; the record starts on 25 Dec 2026."]


def why(words, root=ROOT):
    """Root causes from the entries that match the words, newest first. None recorded: say so; no guessing."""
    terms = [w for w in re.findall(r"[a-z0-9]{3,}", words.lower()) if w not in STOP]
    hits, es = [], [e for e in entries(root) if not e["_replaced"]] + fact_notes(root)
    texts = [re.sub(r"(\d),(\d)", r"\1\2", " ".join(str(e.get(k, "")) for k in ("changed", "asked", "cause", "where")).lower()) for e in es]
    rare = {t: 1 + math.log((len(es) + 1) / (1 + sum(t in x for x in texts))) for t in terms}  # a rare word counts more
    for e, text in zip(es, texts):
        got = [t for t in terms if re.search(rf"\b{t}", text)]
        need = len(terms) if len(terms) <= 2 else (len(terms) + 1) // 2  # all of a short question's words, half of a long one's
        score = sum(rare[t] for t in got) if got and len(got) >= need else 0
        if score:
            hits.append((score, e["at"], e))
    hits.sort(key=lambda h: (h[0], h[1]), reverse=True)  # best match, then newest
    found = [h[2] for h in hits if h[2].get("cause")][:3]
    if not found:
        return {"cause": None, "line": "No root cause is recorded for this yet; a job to find it is needed.", "entries": [h[2]["id"] for h in hits[:3]]}
    e = found[0]
    chk = f"checked by {e['checked_by']}" if e.get("checked_by") else "not checked yet"
    return {"cause": e["cause"], "entries": [x["id"] for x in found],
            "line": f"{e['cause']} (recorded {e['at'][:10]} by {e['who']['kind']} {e['who']['name']}, {e['known']}, {chk})"}


def changed_files(base, root=ROOT):
    out = subprocess.run(["git", "diff", "--name-only", f"{base}...HEAD"], cwd=root, capture_output=True, text=True)
    return [f for f in out.stdout.split() if f]


def check(base="origin/main", warn=False, root=ROOT, files=None):
    """Every entry added on this branch is valid, and a branch that changes code adds at least one entry. warn: report
    only (the first two days, so waiting fixes are not stopped). Returns the exit code."""
    files = changed_files(base, root) if files is None else files
    new = [f for f in files if f.startswith("00-hq/record/entries/") and f.endswith(".json")]
    bad = []
    for f in new:
        p = os.path.join(root, f)
        if os.path.exists(p):
            bad += [f"{f}: {x}" for x in problems(json.load(open(p, encoding="utf-8")))]
    code = [f for f in files if not f.startswith(("00-hq/record/", "00-hq/tasks/", "00-hq/knowledge/", "00-hq/log/", "00-hq/agents/usage/", "00-hq/agents/memory/"))]
    if code and not new:
        bad.append(f"{len(code)} changed files and no work entry: add one with python3 00-hq/record/work.py add ...")
    for b in bad:
        print(("warning: " if warn else "error: ") + b)
    print(f"work record: {len(new)} new entries, {len(bad)} problems" + (" (warning only)" if warn else ""))
    return 0 if warn or not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    for k in ("who", "known-by", "asked", "changed", "result", "cause", "checked-by", "replaces", "next", "at"):
        a.add_argument("--" + k)
    a.add_argument("--where", action="append", default=[])
    a.add_argument("--proof", action="append", default=[])
    a.add_argument("--inferred", action="store_true")
    f = sub.add_parser("fact")
    f.add_argument("key")
    for k in ("set", "unit", "period", "kind", "source", "checked-by", "as-of", "note"):
        f.add_argument("--" + k)
    f.add_argument("--dispute", action="store_true")
    w = sub.add_parser("why")
    w.add_argument("words")
    h = sub.add_parser("who")
    h.add_argument("words")
    c = sub.add_parser("check")
    c.add_argument("--base", default="origin/main")
    c.add_argument("--warn", action="store_true")
    o = ap.parse_args(argv)
    if o.cmd == "add":
        kind, _, name = (o.who or "unknown:?").partition(":")
        e = {"who": {"kind": kind, "name": name or kind, "known_by": o.known_by}, "asked": o.asked, "changed": o.changed,
             "where": o.where, "proof": o.proof, "result": o.result, "known": "inferred" if o.inferred else "seen"}
        e.update({k: v for k, v in (("cause", o.cause), ("checked_by", o.checked_by), ("replaces", o.replaces), ("next", o.next), ("at", o.at)) if v})
        print(add(e))
    elif o.cmd == "fact":
        if o.set is not None:
            set_fact(o.key, o.set, o.unit, o.period, o.kind, o.source, o.checked_by, o.as_of, o.note or "", o.dispute)
        print(say_fact(o.key))
    elif o.cmd == "why":
        print(why(o.words)["line"])
    elif o.cmd == "who":
        print("\n".join(who(o.words)))
    else:
        return check(o.base, o.warn)
    return 0


if __name__ == "__main__":
    sys.exit(main())
