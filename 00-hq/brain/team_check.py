"""The CEO's team check (1 Jan 2027, Akhil: "Does brain has latest updates from all 13 teams", then "That's how right
actually ceo needs to run company"). Once a day, plain code (no model, no Claude) reads each of the 13 departments'
newest work from the company map (00-hq/status/company-map.json, the role cards built from the repo's own files) and
the brain's own record (record/<IST date>.jsonl on the server), and says which team is quiet. A team with no job newer
than QUIET_DAYS is asked for its update: one written job on the open-work list (brain-task.yml "ask"), so its gate role
writes what changed, what is blocked and what is next, from named files. The result goes to the brain's state (the
private dashboard reads it), one line in the morning note, and the brain's own Notion page.

  python3 team_check.py --probe "question" ...   one check now, with the brain's answers, to the Notion page only
                                                 (used by brain-probe.yml; the public log shows counts, never text)
"""
import json, os, re, sys
from datetime import timedelta

from util import IST, now_utc, parse_ts

QUIET_DAYS = 2
NAMES = {"exec": "Leadership", "eng": "Engineering", "product": "Product", "design": "Design", "content": "Content",
         "marketing": "Marketing", "sales": "Sales", "customer": "Customer care", "finance": "Finance", "legal": "Legal",
         "security": "Security", "quality": "Quality", "rnd": "Research"}


def teams(cmap, now=None):
    """Per department: its newest job (date, title, result, role), jobs in 14 days, quiet or not. Every one of the 13
    departments is listed, also one with no job at all, so a silent team can never drop out of view."""
    now = now or now_utc()
    out = {d: {"team": NAMES.get(d, d), "date": "", "title": "", "result": "", "role": "", "jobs_14d": 0}
           for d in list(NAMES) + [r.get("dept") for r in (cmap or {}).get("roles", []) if r.get("dept") not in NAMES]}
    for r in (cmap or {}).get("roles", []):
        t, j = out[r["dept"]], r.get("last_job") or {}
        t["jobs_14d"] += int(r.get("jobs_14d") or 0)
        if j.get("date", "") > t["date"]:
            t.update(date=j["date"], title=str(j.get("title", ""))[:90], result=str(j.get("result", ""))[:60], role=r["id"])
    cut = (now.astimezone(IST) - timedelta(days=QUIET_DAYS)).strftime("%Y-%m-%d")
    for t in out.values():
        t["quiet"] = not t["date"] or t["date"] < cut
    return out


def record_lines(state_dir, now=None, days=2):
    """The brain's own record for the last days (server only), newest first."""
    now, rows = now or now_utc(), []
    for back in range(days + 1):
        p = os.path.join(state_dir, "record", f"{(now - timedelta(days=back)).astimezone(IST):%Y-%m-%d}.jsonl")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                rows += [json.loads(x) for x in fh if x.strip()]
    return sorted(rows, key=lambda r: r.get("at") or "", reverse=True)


def holds(rows, words):
    """The newest record line that holds every word (case ignored), or None: is this piece of news in the record?"""
    for r in rows:
        text = " ".join(str(r.get(k) or "") for k in ("what", "where", "result", "next", "source")).lower()
        if all(re.search(r"(?<![\w#])#?" + re.escape(w.lower()) + r"\b", text) for w in words):
            return r
    return None


def age(t, now):
    return (now.astimezone(IST).date() - parse_ts(t["date"] + "T00:00:00+00:00").date()).days if t["date"] else None


def line(ts, now=None):
    """The one line for the morning note."""
    now = now or now_utc()
    quiet = [t["team"] for t in ts.values() if t["quiet"]]
    if not quiet:
        return f"Teams: all {len(ts)} sent work in the last {QUIET_DAYS} days."
    return f"Teams: {len(ts) - len(quiet)} of {len(ts)} sent work in {QUIET_DAYS} days; quiet: {', '.join(quiet)} (asked for an update)."


def table(ts, now=None):
    now = now or now_utc()
    rows = []
    for d, t in sorted(ts.items(), key=lambda kv: kv[1]["date"]):
        a = age(t, now)
        when = "no job on record" if a is None else f"{t['date']} ({'today' if a == 0 else f'{a} days ago'})"
        rows.append(f"{t['team']}: {when}; {t['title'] or '-'}; {t['result'] or '-'}" + ("  [QUIET]" if t["quiet"] else ""))
    return rows


def ask_id(dept, now=None):
    """The open-work id for one team's update ask: fixed letters, the department and the day (one ask a day at most)."""
    return f"team-update-{dept}-{(now or now_utc()).astimezone(IST):%m%d}"


def run(brain, now=None):
    """The daily habit (brain tick job "teams"): read, ask each quiet team once, keep the result, return the note line."""
    now = now or now_utc()
    ts = teams(json.loads(brain.gh.file("00-hq/status/company-map.json") or "{}"), now)
    asked = brain.st.d.setdefault("team_asks", {})
    for d, t in ts.items():
        jid = ask_id(d, now)
        if t["quiet"] and jid not in asked:
            ok = brain.gh.dispatch("brain-task.yml", inputs={"cmd": "ask", "id": jid, "waits": "team", "world": "hq"})
            asked[jid] = {"at": now.isoformat(), "ok": bool(ok)}
    brain.st.d["team_check"] = {"at": now.isoformat(), "teams": ts, "line": line(ts, now)}
    if getattr(brain, "notion", None):
        brain.notion.append("Team check", "\n".join([line(ts, now)] + table(ts, now)))
    return brain.st.d["team_check"]["line"]


TONIGHT = [("gold relearn over the weekend", ["relearn"]), ("gold rest rule", ["rest"]),
           ("417 jobs name their files", ["417"]), ("455 A1 install fix", ["455"]), ("457 hand-over to Antigravity", ["457"]),
           ("441 one buy button", ["441"]), ("458 fewer tokens for coding agents", ["458"]), ("460 wiki table fix", ["460"]),
           ("weekend timer", ["weekend", "timer"]), ("wiki sync fix", ["wiki"]), ("token findings", ["token"])]


def probe(brain, questions, now=None):
    """One check now for Akhil's question: the 13 teams, tonight's news in the record or not, and the brain's own answers
    to the questions as they come. Written to the brain's Notion page only; returns counts for the public log."""
    now = now or now_utc()
    ts = teams(json.loads(brain.gh.file("00-hq/status/company-map.json") or "{}"), now)
    rows = record_lines(brain.st.dir, now)
    found = [(name, holds(rows, words)) for name, words in TONIGHT]
    out = [line(ts, now), "Newest work per team (company map):"] + table(ts, now)
    out += [f"Record lines in the last 2 days: {len(rows)}. Tonight's news in the brain's record:"]
    out += [f"{name}: " + (f"yes, {r.get('at', '')[:16]} {str(r.get('what', ''))[:80]}" if r else "NOT in the record") for name, r in found]
    for q in questions:
        out.append(f"Asked: {q}")
        out.append(f"Brain: {(brain.answer(q) or '(no answer)')[:600]}")
    for i in range(0, len(out), 35):  # the page takes 40 lines a write: longer checks go in parts, nothing is cut
        brain.notion.append("Team check for Sir's question" + (f" (part {i // 35 + 1})" if len(out) > 35 else ""), "\n".join(out[i:i + 35]))
    return {"teams": len(ts), "quiet": sum(t["quiet"] for t in ts.values()), "record_lines": len(rows),
            "tonight_in_record": sum(1 for _, r in found if r), "tonight_items": len(found), "questions": len(questions)}


if __name__ == "__main__":
    if "--probe" in sys.argv:
        import brain as B
        b = B.build([])
        if not b.notion:
            sys.exit("no Notion page: nothing written (the answers are never printed in a public log)")
        print(json.dumps(probe(b, [a for a in sys.argv[1:] if a != "--probe"])))
