"""Sales desk taps (23 Dec 2026). The marketing autopilot reads every tap on the Kalpa cards bot; for an sd: button it
calls record() here, which saves only the hashed lead id, the action and the time in taps.json (committed with the
autopilot's state). desk.py applies them on its next run. No address or name is ever written here."""
import json, os, re
from datetime import datetime, timezone

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "taps.json")
NOTES = {"s": "Marked sent: a follow-up card comes if there is no reply", "k": "Skipped",
         "f": "Follow-up marked sent", "r": "Marked replied: no more emails to them", "o": "Stopped: never emailed again"}


def record(action, key, path=PATH, now=None):
    """Save one tap; returns the note shown on the card. Unknown actions or ids are ignored."""
    if action not in NOTES or not re.fullmatch(r"[0-9a-f]{16}", key or ""):
        return "Not a sales desk button"
    doc = json.load(open(path, encoding="utf-8"))
    doc["taps"].append({"id": key, "a": action, "at": (now or datetime.now(timezone.utc)).isoformat()})
    doc["taps"] = doc["taps"][-500:]
    json.dump(doc, open(path, "w", encoding="utf-8"), indent=1)
    return NOTES[action]


def left(data):
    """Buttons that stay on a card after a tap on `data`: once an email is out, a reply or a "no thanks" can come any day."""
    sd, action, key = (data.split(":", 2) + ["", "", ""])[:3]
    if sd != "sd" or action not in ("s", "f"):
        return []
    return [[{"text": "📬 They replied", "callback_data": f"sd:r:{key}"}, {"text": "🚫 Stop", "callback_data": f"sd:o:{key}"}]]
