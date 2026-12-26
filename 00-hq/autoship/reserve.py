"""Akhil's switch for the site deploy kept back for him (25 Dec 2026, his words: "Add switch and go ahead").

control.json "reserve_release": {"by": <whose word, which message>, "at": iso, "expires": iso}. It counts only with a "by"
and before "expires", releases one deploy, and autoship.py cmd_record removes it once that deploy is made, so the next
month-end deploy is kept back again. Tests: test_autoship.py ("no word from Akhil = the reserve stays" and on).
"""
import datetime as dt


def reserve_release(ctl, at=None):
    """The release if it counts now, else None."""
    rel = (ctl or {}).get("reserve_release")
    if not isinstance(rel, dict) or not str(rel.get("by", "")).strip() or not rel.get("expires"):
        return None
    try:
        exp = dt.datetime.fromisoformat(str(rel["expires"]).replace("Z", "+00:00"))
    except ValueError:
        return None
    return rel if (at or dt.datetime.now(dt.timezone.utc)) < exp else None
