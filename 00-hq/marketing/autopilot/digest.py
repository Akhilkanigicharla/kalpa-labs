"""One approval card for all of the next days' posts (25 Dec 2026).

Akhil was getting one card per post, cards came late and 8 posts expired untapped. Now each plan run sends one message
that lists every new draft with its time and channel, and buttons to approve or skip each post, approve or skip a whole
day, or ask for a new draft. Taps use the same callback data as before (ap:y:<id>, ap:Y:<day>, ...), so poll() needs no
change; after a tap only the tapped post's row (or day's rows) leaves the keyboard, the rest stay tappable.
"""
from datetime import datetime

LIMIT = 4000  # Telegram's message limit is 4096 characters
PER_POST = 700  # longest post text shown in full; the rest is cut with "…"


def cards(items, about):
    """[(text, reply_markup)]: usually one card; more only when the posts don't fit in one message.
    about(item) -> the lines that say when, where, what kind of post and its legal check (autopilot.card_text's head)."""
    items = sorted(items, key=lambda it: it["due"])
    blocks = []
    for n, it in enumerate(items, 1):
        body = it["text"] if len(it["text"]) <= PER_POST else it["text"][:PER_POST].rstrip() + "…"
        blocks.append((n, it, f"{n}. {about(it).strip()}\n{body}"))
    out, cur = [], []
    head = "📣 Posts for approval. Nothing goes out unless you tap ✅.\n\n"
    for b in blocks:
        if cur and len(head + "\n\n".join(x[2] for x in cur + [b])) > LIMIT:
            out.append(cur)
            cur = []
        cur.append(b)
    if cur:
        out.append(cur)
    return [(head + "\n\n".join(x[2] for x in part), _keyboard(part)) for part in out]


def _keyboard(part):
    rows = [[{"text": f"✅ {n}", "callback_data": f"ap:y:{it['id']}"}, {"text": f"⏭ {n}", "callback_data": f"ap:n:{it['id']}"},
             {"text": f"🔁 {n}", "callback_data": f"ap:r:{it['id']}"}] for n, it, _ in part]
    days = sorted({it["id"][:8] for _, it, _ in part})
    for d in days:
        label = datetime.strptime(d, "%Y%m%d").strftime("%a %d %b")
        rows.append([{"text": f"✅ All {label}", "callback_data": f"ap:Y:{d}"}, {"text": f"⏭ All {label}", "callback_data": f"ap:N:{d}"}])
    return {"inline_keyboard": rows}


def after_tap(markup, data, note):
    """The keyboard after one tap: rows that act on the same post (or the same day's posts) leave; a status row is added.
    With no other rows left (a one-post card), only the status row stays, as before."""
    parts = (data or "").split(":", 2)
    key = parts[2] if len(parts) == 3 else ""
    keep = []
    for row in (markup or {}).get("inline_keyboard", []):
        datas = [b.get("callback_data", "") for b in row]
        if any(x == "x:x:x" for x in datas):
            continue  # an earlier status row is replaced by the new one
        hit = any(x.split(":", 2)[-1] == key or (parts[1:2] in (["Y"], ["N"]) and x.split(":", 2)[-1].startswith(key))
                  for x in datas)
        if not hit:
            keep.append(row)
    left = {r[0]["callback_data"].split(":", 2)[-1][:8] for r in keep if r[0]["callback_data"][:5] in ("ap:y:", "ap:n:")}
    keep = [r for r in keep if not (r[0]["callback_data"][:5] in ("ap:Y:", "ap:N:") and r[0]["callback_data"][5:] not in left)]
    return {"inline_keyboard": keep + [[{"text": f"☑ {note}"[:60], "callback_data": "x:x:x"}]]}
