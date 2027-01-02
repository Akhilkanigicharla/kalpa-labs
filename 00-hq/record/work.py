#!/usr/bin/env python3
"""The shared work record (31 Dec 2026, Akhil: Claude, Antigravity and the brain must share what work happened, when,
who did it and why, and the brain must give one right answer with its root cause).

Entries: 00-hq/record/entries/<YYYY-MM-DD>/<id>.json, one file each, written once, never edited (a correction is a new
entry with "replaces"). Facts: 00-hq/record/facts/<key>.json, every value the fact has had, one of them current.
The repo is public: nothing private goes here, not even encrypted. Sir's wishes are written in neutral words.

  work.py add --who claude:C65a --known-by session:cse_... --asked "..." --changed "..." --where PR417 --proof run:123 \\
              --result works|fails|partial|unknown [--cause ...] [--purpose ...] [--checked-by fykh] [--replaces id] [--next ...] [--inferred]
  work.py fact KEY [--set VALUE --unit U --period P --kind real|simulated|plan|count --source S --by WRITER --checked-by W]
  work.py check [--base origin/main] [--warn]     every new entry valid; a PR that changes code carries one
Questions (why, who, what happened, figures) are answered by ask.py "<question>" (a model picks, code prints).
Format: README.md in this folder."""
import argparse
import glob
import json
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


SKEW = 60  # seconds an entry's time may be ahead of the clock that checks it
ID = re.compile(r"\d{8}T\d{6}Z-[a-z0-9-]{1,110}")  # 20261231T100000Z-claude-c65a: never a path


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
    if e.get("id") and not ID.fullmatch(str(e["id"])):
        out.append("id must look like 20261231T100000Z-claude-name (letters, digits, dashes)")
    chk = str(e.get("checked_by") or "").strip().lower()
    mine = [str(who.get(k, "")).strip().lower() for k in ("name", "known_by")]
    if chk and (chk == str(who.get("kind", "")).lower() or any(len(x) > 2 and x != "inferred" and x in chk for x in mine)):
        out.append("checked_by may not be the writer")
    if e.get("replaces") and e.get("replaces") == e.get("id"):
        out.append("an entry cannot replace itself")
    if not isinstance(e.get("where"), list) or not isinstance(e.get("proof"), list):
        out.append("where and proof are lists")
    return out


def ts(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def add(e, root=ROOT, clock=None, past=False):
    """Write one entry; refuses an invalid one. Returns its path. Its time is taken from the clock (clock: a datetime, for
    tests). past=True lets a back-fill give the time a change happened (a merge time); never later than the clock."""
    now = clock or datetime.now(timezone.utc)
    if e.get("at") and not past:
        raise ValueError("at is taken from the clock, never typed (31 Dec 2026)")
    at = ts(e["at"]) if e.get("at") else now
    if (at - now).total_seconds() > SKEW:
        raise ValueError(f"at {e['at']} is later than now")
    e = dict(e, at=at.strftime("%Y-%m-%dT%H:%M:%SZ"))
    if not e.get("id"):  # two entries by one writer in one second: -2, -3 ... (never overwrites)
        base, n = new_id(at, e.get("who") or {"kind": "unknown", "name": "x"}), 1
        e["id"] = base
        while os.path.exists(os.path.join(root, "00-hq/record/entries", e["at"][:10], e["id"] + ".json")):
            n += 1
            e["id"] = f"{base}-{n}"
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


def entries(root=ROOT, data=None):
    """data: an index (ask.py index) instead of the files, for the brain's server, which has no checkout."""
    out = [dict(e) for e in data["entries"]] if data else []
    for p in [] if data else sorted(glob.glob(os.path.join(root, "00-hq/record/entries/*/*.json"))):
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


def all_facts(root=ROOT, data=None):
    if data:
        return list(data["facts"])
    return [json.load(open(p, encoding="utf-8")) for p in sorted(glob.glob(os.path.join(root, "00-hq/record/facts/*.json")))]


def fact(key, root=ROOT, data=None):
    """{key, kind, unit, period, history: [every value, one current or several disputed]}"""
    if data:
        return next((f for f in data["facts"] if f["key"] == key), None)
    p = fact_path(key, root)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def set_fact(key, value, unit, period, kind, source, checked_by=None, as_of=None, note="", dispute=False, root=ROOT, label=None,
             by=None):
    """A new value: the current one becomes replaced (or, with dispute, both stand as disputed). Real and simulated are
    different facts with different keys, so one never replaces the other. by: who wrote it (never its checker)."""
    if kind not in FACT_KINDS:
        raise ValueError(f"kind must be one of {', '.join(FACT_KINDS)}")
    if not all(str(x or "").strip() for x in (value, period, source)):
        raise ValueError("a fact needs a value, a period and a source")
    if by and checked_by and str(by).strip().lower() in str(checked_by).lower():
        raise ValueError("checked_by may not be the writer")
    f = fact(key, root) or {"key": key, "kind": kind, "unit": unit, "period": period, "history": []}
    if f["kind"] != kind:
        raise ValueError(f"{key} is a {f['kind']} fact; a {kind} value needs its own key")
    v = {"value": value, "unit": unit, "period": period, "as_of": as_of or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
         "source": source, "checked_by": checked_by, "note": note, "status": "disputed" if dispute else "current",
         **({"by": by} if by else {})}
    for old in f["history"]:
        if old["status"] in ("current", "disputed"):
            old["status"] = "disputed" if dispute else "replaced"
            if not dispute:
                old["replaced_by"] = v["as_of"]
    f["history"].append(v)
    f.update(unit=unit, period=period, **({"label": label} if label else {}))  # label: the plain words an answer uses
    os.makedirs(os.path.dirname(fact_path(key, root)), exist_ok=True)
    with open(fact_path(key, root), "w", encoding="utf-8") as out:
        json.dump(f, out, indent=1, ensure_ascii=False)
        out.write("\n")
    return f


def current(key, root=ROOT, data=None):
    """The value to give today: one current version, or the disputed ones (all of them, never a silent pick)."""
    f = fact(key, root, data)
    if not f:
        return None
    live = [v for v in f["history"] if v["status"] in ("current", "disputed")]
    return {"key": key, "kind": f["kind"], "values": live, "disputed": len(live) > 1 or any(v["status"] == "disputed" for v in live)}


def changed_files(base, root=ROOT):
    """[(status, path)] from git (A added, M changed, D deleted, R renamed). A git failure stops the check."""
    out = subprocess.run(["git", "diff", "--name-status", "-z", f"{base}...HEAD"], cwd=root, capture_output=True, text=True, check=True)
    parts, rows = out.stdout.split("\0"), []
    while parts and parts[0]:
        st = parts.pop(0)
        paths = [parts.pop(0) for _ in range(2 if st[:1] in "RC" else 1)]
        rows += [(st[:1], paths[0])] + ([("A", paths[1])] if st[:1] in "RC" else [])
    return rows


def _load(p, bad, name):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError) as x:
        bad.append(f"{name}: not readable JSON ({type(x).__name__})")
        return None


def _old(base, path, root):
    out = subprocess.run(["git", "show", f"{base}:{path}"], cwd=root, capture_output=True, text=True)
    return json.loads(out.stdout) if out.returncode == 0 and out.stdout.strip() else None


def _made(path, root):
    """When the commit that added this file was made (its committer time), or None."""
    out = subprocess.run(["git", "log", "--diff-filter=A", "--format=%cI", "-1", "HEAD", "--", path], cwd=root, capture_output=True, text=True)
    return datetime.fromisoformat(out.stdout.strip()).astimezone(timezone.utc) if out.returncode == 0 and out.stdout.strip() else None


def check(base="origin/main", warn=False, root=ROOT, files=None):
    """Every entry added on this branch is valid and none is edited or deleted; a fact keeps every earlier value; a branch
    that changes code adds at least one entry. warn: report only (the first two days). Returns the exit code.
    files: [(status, path)] or plain paths (taken as added)."""
    rows = changed_files(base, root) if files is None else [x if isinstance(x, tuple) else ("A", x) for x in files]
    bad, new = [], []
    for st, f in rows:
        if f.startswith("00-hq/record/entries/") and f.endswith(".json"):
            if st != "A":
                bad.append(f"{f}: entries are never edited or deleted ({ {'M': 'changed', 'D': 'deleted', 'R': 'renamed'}.get(st, st)}); write a new one with replaces")
                continue
            new.append(f)
            e = _load(os.path.join(root, f), bad, f)
            made = _made(f, root) if files is None else None
            if isinstance(e, dict) and made and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", str(e.get("at"))) and ts(e["at"]) > made:
                bad.append(f"{f}: at {e['at']} is later than the commit that added it ({made:%Y-%m-%dT%H:%M:%SZ})")
            bad += [f"{f}: {x}" for x in problems(e)] if isinstance(e, dict) else ([] if e is None else [f"{f}: not an entry"])
        elif f.startswith("00-hq/record/facts/") and f.endswith(".json"):
            if st == "D":
                bad.append(f"{f}: a fact is never deleted")
                continue
            fa, old = _load(os.path.join(root, f), bad, f), _old(base, f, root) if files is None else None
            hist = fa.get("history") if isinstance(fa, dict) else None
            if fa is not None and (not hist or any(not all(str(v.get(k) or "").strip() for k in ("value", "period", "source")) for v in hist)):
                bad.append(f"{f}: every value needs a value, a period and a source")
            elif old and [(v["value"], v["as_of"]) for v in old.get("history", [])] != [(v.get("value"), v.get("as_of")) for v in hist[:len(old.get("history", []))]]:
                bad.append(f"{f}: an earlier value was changed or removed; add a new one instead")
    code = [f for st, f in rows if not f.startswith(("00-hq/record/", "00-hq/tasks/", "00-hq/knowledge/", "00-hq/log/", "00-hq/agents/usage/", "00-hq/agents/memory/"))]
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
    for k in ("who", "known-by", "asked", "changed", "result", "cause", "purpose", "checked-by", "replaces", "next"):
        a.add_argument("--" + k)
    a.add_argument("--where", action="append", default=[])
    a.add_argument("--proof", action="append", default=[])
    a.add_argument("--inferred", action="store_true")
    f = sub.add_parser("fact")
    f.add_argument("key")
    for k in ("set", "unit", "period", "kind", "source", "checked-by", "as-of", "note", "label", "by"):
        f.add_argument("--" + k)
    f.add_argument("--dispute", action="store_true")
    c = sub.add_parser("check")
    c.add_argument("--base", default="origin/main")
    c.add_argument("--warn", action="store_true")
    o = ap.parse_args(argv)
    if o.cmd == "add":
        kind, _, name = (o.who or "unknown:?").partition(":")
        e = {"who": {"kind": kind, "name": name or kind, "known_by": o.known_by}, "asked": o.asked, "changed": o.changed,
             "where": o.where, "proof": o.proof, "result": o.result, "known": "inferred" if o.inferred else "seen"}
        e.update({k: v for k, v in (("cause", o.cause), ("purpose", o.purpose), ("checked_by", o.checked_by), ("replaces", o.replaces), ("next", o.next)) if v})
        print(add(e))
    elif o.cmd == "fact":
        if o.set is not None:
            set_fact(o.key, o.set, o.unit, o.period, o.kind, o.source, o.checked_by, o.as_of, o.note or "", o.dispute, label=o.label, by=o.by)
        print(ask.say_fact(o.key))
    else:
        return check(o.base, o.warn)
    return 0


if __name__ == "__main__":
    import ask  # noqa: E402  (ask imports work)
    sys.exit(main())
