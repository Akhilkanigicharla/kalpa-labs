"""Focus mode for the marketing swarm (Akhil, 23 Dec 2026: "first focus on tablife ... show me real traffic" and "i want
whole marketing to work on it"). products.json "focus": [ids] means: only those products start campaigns (one per week
each, the free-model limit MAX_ACTIVE still holds; tips campaigns wait) and their stages go first in the queue (P0).
Kept out of swarm.py, which may only shrink (file_size_check)."""
from __future__ import annotations


def ids(autopilot) -> set:
    return set(autopilot.products().get("focus") or [])


def priority(camp: dict, autopilot) -> str:
    return "P0" if camp.get("product") in ids(autopilot) else "P1"


def wanted(sw, day, queue) -> list:
    """sw.wanted(day, queue) when nothing is in focus; otherwise only focus campaigns (launch ones first)."""
    focus = ids(sw.autopilot)
    if not focus:
        return sw.wanted(day, queue)
    have = sw.campaign_tasks(queue)
    active = sum(1 for cid, st in have.items() if not sw.is_closed(st) and "pack" not in st and not sw.re.search(r"-v\d+-old$", cid))
    when = sw.dt.datetime(day.year, day.month, day.day, tzinfo=sw.IST).astimezone(sw.dt.timezone.utc)
    week, out = sw.week_of(day), []
    for pid, p in sw.autopilot.products()["products"].items():
        if pid not in focus or p.get("world") in sw.NEVER:
            continue
        if p.get("prelaunch") and not sw.autopilot.promotable(pid, when)[0]:
            cid, extra = f"M-{pid}-launch", {"prelaunch": True}
        elif sw.autopilot.promotable(pid, when)[0]:
            cid, extra = f"M-{pid}-{week}", {}
        else:
            continue
        if cid not in have:
            out.append({"cid": cid, "product": pid, "world": p["world"], **extra})
    return out[:max(0, sw.MAX_ACTIVE - active)]
