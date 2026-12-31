#!/usr/bin/env python3
"""Questions answered by code from the work record (31 Dec 2026): why (the recorded cause, or "none recorded"), who and
when changed something (the entries, with how the writer is known), and figures (the facts: real first, simulated named
as simulated, disputed values all shown). A model may only word these lines; it never adds a number or a cause.

  ask.py "why did the brain's jobs come back empty"     ask.py index   (writes 00-hq/record/index.json for the brain)"""
import json
import math
import os
import re
import sys

from work import ROOT, all_facts, current, entries, fact, datetime, timezone

def say_fact(key, root=ROOT):
    """One plain line, written by code: the value, its unit and period, whether simulated, its source and checker."""
    c = current(key, root)
    if not c:
        return "Not in the record."
    f, bits = fact(key, root) or {}, []
    for v in c["values"]:
        chk = f"checked by {v['checked_by']}" if v.get("checked_by") else "not checked yet"
        bits.append(f"{v['value']}{' ' + v['unit'] if v.get('unit') else ''} ({v['period']}). Source: {v['source']}; {chk}")
    label = f.get("label") or key
    sim = " This is a simulated figure, not a real result." if c["kind"] == "simulated" else ""
    return f"{label}: " + (" Disputed, both shown: " + " | ".join(bits) if c["disputed"] else bits[0]) + "." + sim


def fact_notes(root=ROOT):
    """A fact's correction note is a recorded cause too ("corrects 6047: ..."), so "why" questions find it."""
    out = []
    for f in all_facts(root):
        for v in f["history"]:
            if v.get("note") and v["status"] in ("current", "disputed"):
                out.append({"id": f"fact:{f['key']}@{v['as_of']}", "at": v["as_of"] + "T00:00:00Z", "changed": f"{f['key']} = {v['value']} {v['unit']}",
                            "asked": "", "where": [v["source"]], "cause": v["note"], "checked_by": v.get("checked_by"), "known": "seen",
                            "who": {"kind": "record", "name": "fact " + f["key"]}, "_replaced": False})
    return out


def stem(w):
    """A rough stem, so "pricing", "prices" and "price" meet."""
    for end in ("ing", "es", "ed", "s"):
        if len(w) > len(end) + 3 and w.endswith(end):
            return w[: -len(end)]
    return w


def terms_of(words):
    return [stem(w) for w in re.findall(r"[a-z0-9]{3,}", re.sub(r"(\d),(\d)", r"\1\2", words.lower())) if w not in STOP]


STOP = {"have", "has", "had", "get", "got", "not", "any", "how", "many", "much", "for", "with", "from", "about", "are", "is", "was", "were", "added", "merged", "set", "updated", "removed", "used", "why", "the", "and", "was", "did", "our", "does", "who", "what", "when", "changed", "change", "made", "this", "that", "come", "came", "back", "brain"}


MONTHS = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}
WRITERS = {"antigravity": "antigravity", "claude": "claude", "brain": "brain", "agent": "agent", "agents": "agent", "builder": "agent", "sir": "sir", "akhil": "sir"}


def writer_name(e):
    w = e["who"]
    if w["kind"] == "unknown" and "Antigravity" in w["name"]:
        return "likely Antigravity (not proven: commits carry one GitHub name)"
    return {"claude": "Claude", "agent": "the free builder", "brain": "the brain", "sir": "Sir", "antigravity": "Antigravity"}.get(w["kind"], "not known")


def day_of(words):
    """'27 December' or 'Dec 27' in a question, as YYYY-MM-DD (the record is all 2026-27)."""
    m = re.search(r"\b(\d{1,2})\s*(?:st|nd|rd|th)?\s+([a-z]{3})[a-z]*\b|\b([a-z]{3})[a-z]*\s+(\d{1,2})\b", words.lower())
    if not m:
        return None
    d, mon = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
    if mon not in MONTHS:
        return None
    return f"{2026 if MONTHS[mon] >= 6 else 2027}-{MONTHS[mon]:02d}-{int(d):02d}"


def line(e):
    chk = f"checked by {e['checked_by']}" if e.get("checked_by") else "not checked yet"
    return f"{e.get('when', e['at'])[:10]}, {writer_name(e)}: {e['changed'][:110]} ({chk})"


def who(words, root=ROOT, n=3):
    """Who changed something and when, or what one writer did on one day: at most three short lines, newest first."""
    day, q = day_of(words), words.lower()
    kind = next((v for k, v in WRITERS.items() if re.search(rf"\b{k}\b", q)), None)
    terms = [t for t in terms_of(words) if t not in WRITERS and t not in MONTHS and not t.isdigit() and t not in ("december", "january")]
    rows = []
    for e in sorted(entries(root), key=lambda e: e["at"], reverse=True):
        if e["_replaced"] or (day and e.get("when", e["at"])[:10] != day):
            continue
        if kind and not (e["who"]["kind"] == kind or (kind == "antigravity" and "Antigravity" in e["who"]["name"])):
            continue
        text = " ".join(str(e.get(k, "")) for k in ("changed", "where")).lower()
        if all(t in text for t in terms) and (terms or day or kind):
            rows.append(e)
    if not rows:
        return ["Not in the record (it starts on 25 Dec 2026)."]
    out = [line(e) for e in rows[:n]]
    return out + ([f"...and {len(rows) - n} more in the record."] if len(rows) > n else [])


def why(words, root=ROOT):
    """Root causes from the entries that match the words, newest first. None recorded: say so; no guessing."""
    terms = terms_of(words)
    hits, es = [], [e for e in entries(root) if not e["_replaced"]] + fact_notes(root)
    texts = [re.sub(r"(\d),(\d)", r"\1\2", " ".join(str(e.get(k, "")) for k in ("changed", "asked", "cause", "where")).lower()) for e in es]
    rare = {t: 1 + math.log((len(es) + 1) / (1 + sum(t in x for x in texts))) for t in terms}  # a rare word counts more
    for e, text in zip(es, texts):
        got = [t for t in terms if re.search(rf"\b{t}", text)]
        need = len(terms) if len(terms) <= 3 else -(-2 * len(terms) // 3)  # all of a short question's words, two thirds of a long one's
        score = sum(rare[t] for t in got) if got and len(got) >= need else 0
        if score:
            hits.append((score, e["at"], dict(e, _matched=got)))
    hits.sort(key=lambda h: (h[0], h[1]), reverse=True)  # best match, then newest
    found = [h[2] for h in hits if h[2].get("cause")][:3]
    if not found:
        return {"cause": None, "line": "No root cause is recorded for this yet; a job to find it is needed.", "entries": [h[2]["id"] for h in hits[:3]]}
    e = found[0]
    chk = f"checked by {e['checked_by']}" if e.get("checked_by") else "not checked yet"
    still = f" Still open: {e['next']}." if e.get("next") else ""
    how = "seen by the writer" if e.get("known") == "seen" else "inferred"
    return {"cause": e["cause"], "entries": [x["id"] for x in found],
            "line": f"{e['cause'].rstrip('.')}.{still} (Recorded {e['at'][:10]} by {writer_name(e)}, {how}, {chk}. Matched on: {', '.join(e.get('_matched') or [])}.)"}


def find_facts(words, root=ROOT):
    """Facts whose key, unit or period hold the question's words; real ones first, then simulated, each named as such."""
    terms = terms_of(words)
    hits = []
    for f in all_facts(root):
        text = " ".join([f["key"].replace(".", " ").replace("_", " "), f.get("unit", ""), f.get("period", "")]).lower()
        got = sum(t in text for t in terms)
        if got and got >= min(len(terms), max(2, len(terms) // 2)):  # two words at least: "gold price" is not a win rate
            hits.append((f["kind"] != "real", -got, f["key"]))
    return [say_fact(k, root) for _, _, k in sorted(hits)]


def index(root=ROOT):
    """Everything the brain needs in one file (00-hq/record/index.json): current entries and every fact."""
    es = [{k: v for k, v in e.items() if not k.startswith("_")} for e in entries(root)]
    return {"built": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "entries": es, "facts": all_facts(root)}


def reply(question, root=ROOT):
    """The record's own answer to a question, written by code, or None when the record has nothing to say.
    Why: the recorded cause or "none recorded". Who/when changed: the entries. Figures: the facts, real first."""
    q = question.lower().strip()
    if re.match(r"why\b", q):
        return why(question, root)["line"]
    if re.match(r"(who|when)\b", q) and re.search(r"\b(change|changed|made|did|built|wrote|merged|added|set|removed|updated)\b", q) \
            or re.match(r"what (did|has) \w+ do", q):
        return "\n".join(who(question, root))
    found = find_facts(question, root)
    return "\n".join(found) if found else None


def main(argv):
    if argv[:1] == ["index"]:
        with open(os.path.join(ROOT, "00-hq/record/index.json"), "w", encoding="utf-8") as f:
            json.dump(index(), f, ensure_ascii=False, separators=(",", ":"))
            f.write("\n")
        print("index written")
    else:
        print(reply(" ".join(argv)) or "The record has nothing on this.")


if __name__ == "__main__":
    main(sys.argv[1:])
