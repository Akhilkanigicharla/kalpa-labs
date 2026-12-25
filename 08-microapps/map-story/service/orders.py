"""The paid video orders in Blobs: which ones to work on next, and what must be deleted. The worker (worker.py) does the work.

Order states: queued -> drafting -> rendering -> ready -> revise (one free change) -> ... ; needs_help = a person finishes it by
hand; expired = deleted 30 days after delivery, as the order page and the privacy notice promise."""
from datetime import datetime, timedelta, timezone

UNPAID_HOURS = 48
STUCK = timedelta(minutes=90)   # a run may last 60 minutes; an order still "being drawn" after this lost its run


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ms(t):
    return int(t.timestamp() * 1000)


def stamp(v):
    """Order and brief times: the site writes ms since 1970; the worker writes ISO text. Read both."""
    if isinstance(v, (int, float)):
        return datetime.fromtimestamp(v / 1000, timezone.utc)
    try:
        return datetime.strptime(str(v), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def waiting(order, now):
    """The step to do next for this order ("queued" or "revise"), or None when nothing is to be done."""
    state = order.get("state")
    if state in ("queued", "revise"):
        return state
    began = stamp(order.get("worker_at"))
    if state in ("drafting", "rendering") and (began is None or now - began > STUCK):
        return "revise" if order.get("ready_at") else "queued"   # delivered once already: it was making the change
    return None


def queue(blobs, now=None):
    """Orders to work on, oldest first, with the step to do as their state."""
    now, items = now or datetime.now(timezone.utc), []
    for key in blobs.list("order:"):
        o, etag = blobs.get(key)
        step = waiting(o, now) if o else None
        if step:
            items.append((o.get("change_at") or o.get("at"), key, {**o, "state": step}, etag))
    items.sort(key=lambda x: (stamp(x[0]) or datetime.max.replace(tzinfo=timezone.utc)))
    return [(k, o, e) for _, k, o, e in items]


def cleanup(blobs, now=None, log=print):
    """Keep only what we need: the promise on the order page and in the privacy line."""
    now = now or datetime.now(timezone.utc)
    gone = 0
    for key in blobs.list("brief:"):
        b, _ = blobs.get(key)
        t = stamp((b or {}).get("at"))
        if b is None or b.get("state") == "paid" or (t and now - t > timedelta(hours=UNPAID_HOURS)):
            blobs.delete(key)
            gone += 1
    for key in blobs.list("order:"):
        o, etag = blobs.get(key)
        if not o or o.get("state") not in ("ready", "needs_help"):   # needs_help: its change failed after a delivered video
            continue
        t = stamp(o.get("expires_at"))
        if t and t <= now:
            if o.get("video_key"):
                blobs.delete(o["video_key"])
            slim = {"state": "expired", "at": o.get("at"), "ready_at": o.get("ready_at"), "expired_at": iso(now),
                    "revisions": o.get("revisions", 0), "item": o.get("item")}
            blobs.set(key, slim, etag)
            gone += 1
    log(f"cleanup: {gone} item(s) removed")
    return gone
