"""Money scout taps (A583). The marketing autopilot reads every tap on the Kalpa cards bot; for an ms: button (Build / Skip
on a money idea card) it calls record() here, which saves the idea id, y or n and the time in taps.json. scout.py applies
them on its next run (G2 signed + a build task for the Prototype engineer, or the idea is stopped)."""
import json, os, re
from datetime import datetime, timezone

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "taps.json")
NOTES = {"y": "Build: the Prototype engineer gets the smallest test; results in 14 days", "n": "Skipped: the scout learns from it"}


def record(action, key, path=PATH, now=None):
    if action not in NOTES or not re.fullmatch(r"MS\d{4}", key or ""):
        return "Not a money scout button"
    doc = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"taps": []}
    doc["taps"] = (doc["taps"] + [{"id": key, "a": action, "at": (now or datetime.now(timezone.utc)).isoformat()}])[-500:]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    return NOTES[action]
