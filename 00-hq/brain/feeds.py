"""More sources for the brain's record (1 Jan 2027, Akhil: "All these tools needs to communicate through brain"). Each is
read by plain code every 30 minutes with record.collect, never by a model, and gives the same one-line events:
  shared record   the work record on main (00-hq/record/index.json): what Claude sessions, Antigravity (through the
                  bridge) and the brain wrote, with who and why; and each fact's newest value (gold totals included)
  posts           the marketing queue (00-hq/marketing/autopilot/queue/<day>.json): each post's state, never its text
  wiki            Notion wiki pages changed, from the brain's own private search file (titles only, server only)
Nothing here sends anything anywhere; mail is not read (that needs Akhil's yes). Standard library only.
2 Jan 2027 (bridge thread's attack on 467): posts and facts are kept as they stand now, one per id, newest state only,
timed when that state was first seen (standing()); the log gets a line only when a state changes, so an old state never
sits beside the new one with the same time, and planned posts get one short line of their own instead of crowding news."""
import json, os, sqlite3
from datetime import timedelta

import record as R
from util import IST, iso, parse_ts

WINDOW = timedelta(hours=48)  # record.collect reads every source with since = now - 48 h
WAITING = ("waiting", "queued", "planned", "scheduled")


def _now(brain):
    return brain.st.d.setdefault("feed_now", {"posts": {}, "facts": {}})


def _change(store, key, state, at, **extra):
    """Keeps one state per id; returns the old state when it changed (None when new), or False when it is the same."""
    cur = store.get(key)
    if cur and cur["state"] == state:
        return False
    store[key] = {"state": state, "seen": iso(at), **extra}
    return cur["state"] if cur else None


def _file(brain, path):
    """A file on main, or None when GitHub says it isn't there (brain.gh.file raises on a 404); other errors still raise."""
    try:
        return brain.gh.file(path)
    except RuntimeError as e:
        if "GitHub 404" in str(e):
            return None
        raise


def _index(brain):
    raw = _file(brain, "00-hq/record/index.json")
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
    day, now, store = since.astimezone(IST).strftime("%Y-%m-%d"), since + WINDOW, _now(brain)["facts"]
    for f in idx.get("facts", []):
        h = (f.get("history") or [{}])[-1]
        val = f"{h.get('value')} {h.get('unit', '')}".strip()
        text = f"{val} ({f.get('kind', '')}, {h.get('period', '')}; as of {h.get('as_of', '?')})"
        first = R.when(f"{h.get('as_of')}T12:00:00Z") if f["key"] not in store else None  # a fact met for the first time dates from its as_of
        old = _change(store, f["key"], text, first or now, value=val)
        if old is not False and (old is not None or (h.get("as_of") or "") >= day):  # a new fact, or a new value of one
            out.append(R.line(store[f["key"]]["seen"], f"fact {f['key']}: {text}" + (f" (was {old.split(' (')[0]})" if old else ""),
                              "work record", str(h.get("checked_by") or "")[:60], f.get("kind", ""), f"fact {f['key']} {iso(now)}"))
    return out


def posts(brain, since):
    out, read, now, store, present = [], 0, since + WINDOW, _now(brain)["posts"], set()
    for back in (0, 1):
        day = (R.now_utc() - timedelta(days=back)).astimezone(IST).strftime("%Y-%m-%d")
        raw = _file(brain, f"00-hq/marketing/autopilot/queue/{day}.json")  # today's may not exist yet: yesterday's still counts
        if not raw:
            continue
        read += 1
        for it in json.loads(raw).get("items", []):
            pid, st, ch = it.get("id", "?"), it.get("status", "?"), ", ".join(it.get("channels") or [])
            present.add(pid)
            old = _change(store, pid, st, now, due=it.get("due", ""), name=f"post {pid} ({it.get('world', '?')}, {ch})")
            if old is False or (old is None and st in WAITING):
                continue  # the same state, or a new plan: shown as it stands now by standing(), not as news
            out.append(R.line(iso(now), f"post {pid} ({it.get('world', '?')}, {ch}): " + (f"{old} -> {st}" if old else st),
                              "marketing queue", "marketing team", st, f"post {pid} {st}"))
    if not read:
        raise R.NotRead("no marketing queue file for today or yesterday")
    for pid in [p for p in store if p not in present]:
        store.pop(pid)  # older than yesterday's file: its last state is already in the log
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
    return [R.line(d + "T12:00:00Z", f"wiki page changed: {t}", f"Notion wiki: {t[:60]}", "wiki", "changed", f"wiki {d} {t[:60]}")
            for t, d in rows]  # each page its own source, so an answer can point to it


def standing(brain, now, limit=8):
    """Posts and facts as they stand now: one line per id, its newest state, timed when first seen; planned posts in one line."""
    st, out = brain.st.d.get("feed_now") or {}, []
    posts = sorted((st.get("posts") or {}).items(), key=lambda kv: kv[1]["seen"], reverse=True)
    plan = [v for _, v in posts if v["state"] in WAITING and R.when(v.get("due")) and R.when(v["due"]) > now]
    done = [v for _, v in posts if v not in plan]
    out += [f"post now · {v['name']}: {v['state']} (since {parse_ts(v['seen']).astimezone(IST):%d %b %H:%M} IST)" for v in done[:limit]]
    if plan:
        nxt = min(R.when(v["due"]) for v in plan)
        out.append(f"posts planned: {len(plan)}, next at {nxt.astimezone(IST):%d %b %H:%M} IST")
    facts = sorted((st.get("facts") or {}).items(), key=lambda kv: kv[1]["seen"], reverse=True)
    out += [f"fact now · {k}: {v['state']} (current since {parse_ts(v['seen']).astimezone(IST):%d %b %H:%M} IST)"
            for k, v in facts if parse_ts(v["seen"]) > now - WINDOW][:limit]
    return out


SOURCES = (("shared record", shared_record), ("posts", posts), ("wiki", wiki))
