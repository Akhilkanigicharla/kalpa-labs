#!/usr/bin/env python3
"""How the work record's items are said in plain words (31 Dec 2026), and its index for the brain. Which item answers a
question is picked by pick.py (a model picks by id, another family confirms; no loose word matching).

  ask.py "why did the brain's jobs come back empty"   (picks with free models when their keys are set, else exact
                                                     matches only)
  ask.py index   (writes 00-hq/record/index.json for the brain; needs origin/open-work fetched)"""
import json
import os
import sys

from work import ROOT, all_facts, current, entries, fact, datetime, timezone


def say_fact(key, root=ROOT, data=None):
    """One plain line, written by code: the value, its unit, period and date, whether simulated, its source, checker
    and note (a note says, for example, why an older figure was wrong)."""
    c = current(key, root, data)
    if not c:
        return "Not in the record."
    f, bits = fact(key, root, data) or {}, []
    for v in c["values"]:
        chk = f"checked by {v['checked_by']}" if v.get("checked_by") else "not checked yet"
        note = f" Note: {v['note'].rstrip('.')}." if v.get("note") else ""
        bits.append(f"{v['value']}{' ' + v['unit'] if v.get('unit') else ''} ({v['period']}; as of {v.get('as_of', '?')}). "
                    f"Source: {v['source']}; {chk}.{note}".rstrip("."))
    label = f.get("label") or key
    sim = " This is a simulated figure, not a real result." if c["kind"] == "simulated" else ""
    return f"{label}: " + (" Disputed, both shown: " + " | ".join(bits) if c["disputed"] else bits[0]) + "." + sim


def writer_name(e):
    w = e["who"]
    if w["kind"] == "unknown" and "Antigravity" in w["name"]:
        return "likely Antigravity (not proven: commits carry one GitHub name)"
    return {"claude": "Claude", "agent": "the free builder", "brain": "the brain", "sir": "Sir", "antigravity": "Antigravity"}.get(w["kind"], "not known")


def who_line(e):
    """The writer as recorded, with how that is known (a session or job id, or "inferred")."""
    w, name = e["who"], writer_name(e)
    extra = w.get("name") if w.get("name") and w["name"].lower() not in name.lower() and w["kind"] != "unknown" else ""
    return f"{name}{' (' + extra + ')' if extra else ''}, known by {w.get('known_by', 'not recorded')}"


def line(e):
    chk = f"checked by {e['checked_by']}" if e.get("checked_by") else "not checked yet"
    return f"{e.get('when', e['at'])[:10]}, {who_line(e)}: {e['changed'][:110]} ({chk})"


def index(root=ROOT):
    """Everything the brain needs in one file (00-hq/record/index.json): current entries and every fact."""
    es = [{k: v for k, v in e.items() if not k.startswith("_")} for e in entries(root)]
    return {"built": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "entries": es, "facts": all_facts(root)}


def open_work(root=ROOT):
    """The open-work list from its own branch (00-hq/crew/open_work.py keeps one JSON file per job there)."""
    import subprocess
    names = subprocess.run(["git", "ls-tree", "--name-only", "origin/open-work"], cwd=root, capture_output=True, text=True,
                           check=True).stdout.split()  # no branch fetched: stop, never write an empty "what waits on Akhil"
    out = []
    for n in names:
        if n.endswith(".json"):
            try:
                out.append(json.loads(subprocess.run(["git", "show", f"origin/open-work:{n}"], cwd=root, capture_output=True, text=True,
                                                     check=True).stdout))
            except ValueError:
                continue
    return out


def main(argv):
    if argv[:1] == ["index"]:
        import pick
        idx = index()
        cat = os.path.join(ROOT, "00-hq/site/netlify/functions/_apps/catalog.json")
        idx["lists"] = pick.lists_from(json.load(open(cat, encoding="utf-8")) if os.path.exists(cat) else {}, open_work())
        with open(os.path.join(ROOT, "00-hq/record/index.json"), "w", encoding="utf-8") as f:
            json.dump(idx, f, ensure_ascii=False, separators=(",", ":"))
            f.write("\n")
        print("index written")
    else:
        import evalrun
        import pick
        keys = any(os.environ.get(m[1]) for m in evalrun.MODELS)  # no key: only an exact match answers
        idx = index()
        idx["lists"] = {}
        out = pick.reply(" ".join(argv), idx, evalrun.ask if keys else None, evalrun.check if keys else None)
        print(out[0] + f"\n({out[1]})")


if __name__ == "__main__":
    main(sys.argv[1:])
