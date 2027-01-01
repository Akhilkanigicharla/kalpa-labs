"""One approval card for all of the next days' posts (25 Dec 2026).

Akhil was getting one card per post, cards came late and 8 posts expired untapped. Now each plan run sends one message
that lists every new draft whole (with its time, channels, legal check and any shorter cut), and buttons to approve or
skip each post, approve or skip a whole day, or ask for a new draft. Nothing is shortened: posts that don't fit in one
Telegram message go on more messages. Pictures follow the card, one numbered picture per post that has one.

A tap counts only for the words he saw: the card stores a fingerprint of each post, and a post that changed after its card
went out is not approved by the tap; it goes back to draft and a new card goes out on the next plan run.
Taps use the same callback data as before (ap:y:<id>, ap:Y:<day>, ...), so poll() reads them unchanged.
"""
import hashlib
import json
from datetime import datetime

RENEW_HOURS = 20  # an untapped card this old gets a fresh card, while the post is still more than MIN_LEAD_HOURS away
MIN_LEAD_HOURS = 2
TAPPED = None  # message id of the card being tapped (set by autopilot.poll); a tap counts only on the post's newest card
LIMIT = 4000  # Telegram's message limit is 4096 characters
HEAD = "📣 Posts for approval. Nothing goes out unless you tap ✅.\n\n"


def fingerprint(it):
    """Everything that would be posted: words, shorter cuts, picture, channels and time."""
    keep = {k: it.get(k) for k in ("text", "variants", "image", "channels", "due")}
    return hashlib.sha256(json.dumps(keep, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def renew(it, now):
    """True when a waiting post's card went out more than RENEW_HOURS ago and the post is still due later than MIN_LEAD_HOURS:
    it gets a new card (25 Dec 2026: 13 posts expired because their only card was days old). Only a tap on the new card counts."""
    if it.get("status") != "waiting" or not it.get("asked_at"):
        return False
    asked, due = datetime.fromisoformat(it["asked_at"]), datetime.fromisoformat(it["due"])
    return (now - asked).total_seconds() > RENEW_HOURS * 3600 and (due - now).total_seconds() > MIN_LEAD_HOURS * 3600


def decide(it, new):
    """The status a tap sets. An approval of words that changed after the card went out doesn't count: back to draft.
    A tap on an older card of the post (not its newest) changes nothing."""
    if TAPPED is not None and it.get("card") not in (None, TAPPED):
        return it["status"]
    if new == "approved" and it.get("card_fp") and it["card_fp"] != fingerprint(it):
        return "draft"
    return new


def cards(items, block):
    """[(text, reply_markup or None, [(number, item)])] in sending order. block(item) -> the whole post as it will be shown
    (autopilot.card_text without its first and last line). Messages without buttons carry the start of a very long post."""
    items = sorted(items, key=lambda it: it["due"])
    out, cur, size = [], [], len(HEAD)
    for n, it in enumerate(items, 1):
        b = f"{n}. {block(it).strip()}"
        if cur and size + 2 + len(b) > LIMIT:
            out.append(_msg(cur))
            cur, size = [], len(HEAD)
        if len(HEAD) + len(b) > LIMIT:  # one post longer than a message: its start goes on messages of its own
            while len(HEAD) + len(b) > LIMIT:
                cut = b.rfind("\n", 0, LIMIT - len(HEAD)) if b.rfind("\n", 0, LIMIT - len(HEAD)) > 0 else LIMIT - len(HEAD)
                out.append((HEAD + b[:cut] + "\n(continued below)", None, []))
                b = b[cut:].lstrip("\n")
        cur.append((n, it, b))
        size += 2 + len(b)
    if cur:
        out.append(_msg(cur))
    return out


def _msg(part):
    return HEAD + "\n\n".join(b for _, _, b in part), _keyboard(part), [(n, it) for n, it, _ in part]


def _keyboard(part):
    rows = [[{"text": f"✅ {n}", "callback_data": f"ap:y:{it['id']}"}, {"text": f"⏭ {n}", "callback_data": f"ap:n:{it['id']}"},
             {"text": f"🔁 {n}", "callback_data": f"ap:r:{it['id']}"}] for n, it, _ in part]
    for d in sorted({it["id"][:8] for _, it, _ in part}):
        label = datetime.strptime(d, "%Y%m%d").strftime("%a %d %b")
        rows.append([{"text": f"✅ All {label}", "callback_data": f"ap:Y:{d}"}, {"text": f"⏭ All {label}", "callback_data": f"ap:N:{d}"}])
    return {"inline_keyboard": rows}


def after_tap(markup, data, note):
    """The keyboard after one tap: rows that act on the same post (or the same day's posts) leave; a status row is added.
    A day row leaves too once none of its posts is left on the card."""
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
