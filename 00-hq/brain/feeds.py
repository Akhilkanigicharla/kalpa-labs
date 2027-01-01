"""More sources for the brain's record (1 Jan 2027, Akhil: "All these tools needs to communicate through brain"). Each is
read by plain code every 30 minutes with record.collect, never by a model, and gives the same one-line events:
  shared record   the work record on main (00-hq/record/index.json): what Claude sessions, Antigravity (through the
                  bridge) and the brain wrote, with who and why; and each fact's newest value (gold totals included)
  posts           the marketing queue (00-hq/marketing/autopilot/queue/<day>.json): each post's state, never its text
  wiki            Notion wiki pages changed, from the brain's own private search file (titles only, server only)
Nothing here sends anything anywhere; mail is not read (that needs Akhil's yes). Standard library only."""
import json, os, sqlite3
from datetime import timedelta

import record as R
from util import IST


def _index(brain):
    raw = brain.gh.file("00-hq/record/index.json")
    if not raw:
        raise R.NotRead("the shared record's index is not on main yet")
    return json.loads(raw)


def shared_record(brain, since):
    idx, out = _index(brain), []
    for e in idx.get("entries", []):
        if R.when(e.get("at")) and R.when(e["at"]) > since:
            who = e.get("who") or {}
            name = who.get("name") or who.get("kind") or "?"
            where = e.get("where")
            where = ", ".join(where) if isinstance(where, list) else str(where or "")
            out.append(R.line(e["at"], f"{name}: {e.get('changed', '')}" + (f" Why: {e['cause']}" if e.get("cause") else ""),
                              where[:80] or "work record", f"{who.get('kind', '?')}:{name}", e.get("result", ""),
                              f"entry {e.get('id', '')}", "; ".join(e["next"]) if isinstance(e.get("next"), list) else e.get("next") or ""))
    day = since.astimezone(IST).strftime("%Y-%m-%d")
    for f in idx.get("facts", []):
        h = (f.get("history") or [{}])[-1]
        if (h.get("as_of") or "") >= day:
            out.append(R.line(h["as_of"] + "T12:00:00Z", f"fact {f['key']}: {h.get('value')} {h.get('unit', '')} ({f.get('kind', '')}, "
                              f"{h.get('period', '')})", "work record", str(h.get("checked_by") or "")[:60], f.get("kind", ""),
                              f"fact {f['key']} {h['as_of']}"))
    return out


def posts(brain, since):
    out, read = [], 0
    for back in (0, 1):
        day = (R.now_utc() - timedelta(days=back)).astimezone(IST).strftime("%Y-%m-%d")
        raw = brain.gh.file(f"00-hq/marketing/autopilot/queue/{day}.json")
        if not raw:
            continue
        read += 1
        for it in json.loads(raw).get("items", []):
            ch = ", ".join(it.get("channels") or [])
            out.append(R.line(it.get("due", ""), f"post {it.get('id', '?')} ({it.get('world', '?')}, {ch}): {it.get('status', '?')}",
                              "marketing queue", "marketing team", it.get("status", ""), f"post {it.get('id', '?')}"))
    if not read:
        raise R.NotRead("no marketing queue file for today or yesterday")
    return out


def wiki(brain, since):
    path = brain.notion_db() if hasattr(brain, "notion_db") else ""
    if not path or not os.path.exists(path):
        raise R.NotRead("the brain's wiki search file is not there yet")
    day = since.astimezone(IST).strftime("%Y-%m-%d")
    db = sqlite3.connect(path)
    try:
        rows = db.execute("SELECT DISTINCT title, date FROM kb WHERE kind = 'notion' AND date >= ? ORDER BY date DESC LIMIT 30",
                          (day,)).fetchall()
    finally:
        db.close()
    return [R.line(d + "T12:00:00Z", f"wiki page changed: {t}", "Notion wiki", "wiki", "changed", f"wiki {d}") for t, d in rows]


SOURCES = (("shared record", shared_record), ("posts", posts), ("wiki", wiki))
