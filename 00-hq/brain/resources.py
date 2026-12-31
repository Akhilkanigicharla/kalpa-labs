"""One line for the 8:15 AM report on how fully the company used what it has (25 Dec 2026, Akhil: "use all the compute and
don't let anything idle", and the work must be high quality: high use with weak work is a failure). It shows both sides:
how much of the free AI was used and how the scheduled jobs and tests went. Plain code, read from the brain's own state,
the newest job check and the company record; any part it cannot read says "not read". Standard library only."""
import json, os
from datetime import timedelta

from models import provider_day
from util import now_utc, parse_ts

PROVIDERS = (("Groq", "GROQ_API_KEY"), ("Google", "GEMINI_API_KEY"), ("Cloudflare", "CLOUDFLARE_API_TOKEN"),
             ("OpenRouter", "OPENROUTER_API_KEY"), ("Z.ai", "ZAI_API_KEY"))


def ai_part(brain, now):
    """Which providers' free day the brain found used up (a model cooled for hours), and its own calls today. With no
    count kept today it says "not read", never 0."""
    day = brain.st.d.get("llm") or {}
    if not day.get("calls") and not day.get("cool"):
        return "Free AI (the brain's own use): not read (no count kept today)"
    cool, calls = day.get("cool") or {}, day.get("calls") or {}
    out = []
    for name, key in PROVIDERS:
        mine = [m for m in brain.cfg["llm"]["models"].values() if m.get("key") == key]
        if not mine:
            continue
        shut = [m["model"] for m in mine if cool.get(m["model"]) and parse_ts(cool[m["model"]]) > now + timedelta(hours=2)]
        used = sum(calls.get(m["model"], 0) for m in mine if (day.get("day_of") or {}).get(m["model"]) == provider_day(m, now))
        out.append(f"{name} {used} calls" + (f", {len(shut)} of {len(mine)} models used up" if shut else ""))
    return "Free AI (the brain's own use): " + "; ".join(out)


def jobs_part(brain, now):
    files = sorted(f for f in os.listdir(brain.st.dir) if f.startswith("jobs-") and f.endswith(".json"))
    if not files:
        return "Scheduled jobs: not read (no job check yet)"
    with open(os.path.join(brain.st.dir, files[-1]), encoding="utf-8") as fh:
        d = json.load(fh)
    at = parse_ts(d.get("at") or "2000-01-01T00:00:00Z")
    if at < now - timedelta(hours=26):
        return f"Scheduled jobs: not read (the newest job check is from {d.get('at', 'an unknown time')})"
    jobs = {wf: r for wf, r in d.get("jobs", {}).items() if r.get("state") not in ("not read", "not due", "switched off")}
    unread = sum(1 for r in d.get("jobs", {}).values() if r.get("state") == "not read")
    planned = sum(r.get("planned") or 0 for r in jobs.values())
    on_time = sum(r.get("on_time") or 0 for r in jobs.values())
    bad = sorted(wf[:-4] for wf, r in jobs.items() if r.get("state") in ("late", "silent", "failing"))
    if not jobs and unread:
        return f"Scheduled jobs: not read ({unread} could not be read)"
    text = f"Scheduled jobs: {on_time} of {planned} runs on time" if planned else "Scheduled jobs: none were due"
    text += (f"; late or missed: {', '.join(bad[:5])}" + (f" and {len(bad) - 5} more" if len(bad) > 5 else "")) if bad else "; none late"
    return text + (f"; {unread} not read" if unread else "")


def work_part(brain, now):
    """The last day's finished work from the company record: tests and deploys that ran or failed. A source the record
    could not read says so, never 0."""
    srcs = brain.st.d.get("record_sources") or {}
    last = brain.st.d.get("record_last")
    if not last or parse_ts(last) < now - timedelta(hours=2):  # it writes every 30 minutes: older means it stopped
        return f"Work in 24 h: not read (the company record last ran {last or 'never'})"
    fresh = lambda k: (srcs.get(k) or {}).get("state") == "read" and parse_ts(srcs[k].get("at") or last) > now - timedelta(hours=2)  # noqa: E731
    d = os.path.join(brain.st.dir, "record")
    rows = []
    for back in (0, 1):
        p = os.path.join(d, (now - timedelta(days=back)).strftime("%Y-%m-%d") + ".jsonl")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                rows += [json.loads(x) for x in fh if x.strip()]
    rows = [r for r in rows if r.get("at") and parse_ts(r["at"] if "T" in r["at"] else r["at"] + "T00:00:00Z") > now - timedelta(hours=24)]
    count = lambda kind, res: sum(1 for r in rows if r.get("kind") == kind and r.get("result") == res)  # noqa: E731
    parts = []
    for kind, words in (("tests", ("ran", "failed")), ("installs and deploys", ("done", "failed")), ("failed runs", (None, "failed"))):
        if not fresh(kind):
            parts.append(f"{kind} not read")
        elif words[0]:
            parts.append(f"{kind} {count(kind, 'success')} {words[0]}, {count(kind, 'failure')} {words[1]}")
        else:
            parts.append(f"{count(kind, 'failure')} failed runs")
    return "Work in 24 h: " + "; ".join(parts)


def line(brain, now=None):
    now = now or now_utc()
    parts = []
    for fn in (lambda: ai_part(brain, now), lambda: jobs_part(brain, now), lambda: work_part(brain, now)):
        try:
            parts.append(fn())
        except Exception as e:  # noqa: BLE001  one part unreadable never hides the others
            parts.append(f"not read ({type(e).__name__})")
    return "Resources: " + ". ".join(parts) + "."
