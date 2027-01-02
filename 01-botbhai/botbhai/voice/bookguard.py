"""Stops a wrong booking in code, whatever the language model does.

Found by the 20 test calls (31 Dec 2026): a model will sometimes send a booking before it has the
caller's name, before the caller has said yes, or twice. Instructions lower that; they do not stop it.
So every booking passes through here first. Pure Python, standard library only.

    guard = BookGuard(now)
    stop = guard.check(args, last_caller(messages))   # None = go ahead; otherwise give `stop` to the model
    ...book...
    guard.record(args, result)
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

# Words a model puts in the name field when it has no name, and honorifics it mistakes for one.
_NO_NAME = re.compile(r"^(unknown|user|caller|customer|client|guest|name|your name|n/?a|none|null|tbd|anonymous|sir|madam|ma'?am|andi|garu|ji|bhai|anna|akka)$", re.I)
# The caller agreeing, as people say it on a call in English, Hindi and Telugu (their scripts and English letters).
_YES = re.compile(
    r"\b(yes|yeah|yep|yup|ok|okay|sure|confirm(ed)?|go ahead|book (it|that|this)|please (do|book|confirm)|do it|correct|right|fine|done|"
    r"ha+n|haa|ji|theek|thik|kar d[oe]|kar dijiye|kar dena|avunu|avnu|sare|cheyyandi|cheyandi|chey+i|cheseyandi)\b"
    r"|అవును|సరే|చేయండి|చెయ్యండి|హా|ఓకే|हाँ|हां|जी|ठीक|कर दीजिए|कर दो|कर दें|बुक कर|ओके", re.I)
MAX_DAYS_AHEAD = 90


def last_caller(messages: list) -> str:
    """The caller's latest words from the model's context (text or a list of text parts)."""
    for m in reversed(messages or []):
        if isinstance(m, dict) and m.get("role") == "user":
            c = m.get("content")
            if isinstance(c, list):
                c = " ".join(str(p.get("text", "")) for p in c if isinstance(p, dict))
            return str(c or "")
    return ""


def real_name(name) -> bool:
    n = " ".join(str(name or "").split()).strip(" .,-")
    return bool(n) and not any(ch in n for ch in "[]<>{}") and not _NO_NAME.match(n)


def said_yes(text: str) -> bool:
    return bool(_YES.search(str(text or "")))


_CLOCK = re.compile(r"^(\d{1,2})(?:[:.](\d{2}))?\s*([ap])\.?m\.?$", re.I)


def _norm(value) -> str:
    return " ".join(str(value or "").lower().split())


def canon(value, choices: list[str]) -> str | None:
    """The offered choice the model meant ("4 pm" is "4:00 PM", "hair spa" is "Hair spa"), or None."""
    want = _norm(value)
    for c in choices:
        if _norm(c) == want:
            return c
    clock = _CLOCK.match(want)
    if clock:
        for c in choices:
            other = _CLOCK.match(_norm(c))
            if other and (int(other[1]), int(other[2] or 0), other[3].lower()) == (int(clock[1]), int(clock[2] or 0), clock[3].lower()):
                return c
    return None


class BookGuard:
    def __init__(self, now: datetime | None = None, choices: dict[str, list[str]] | None = None):
        self.now = now or datetime.now(timezone(timedelta(hours=5, minutes=30)))  # same clock as prompt.py
        self.choices = choices or {}        # field -> what the business offers (services, time slots)
        self.done: dict[tuple, dict] = {}   # bookings that went through on this call
        self.stopped: list[dict] = []       # every booking this guard held back, with the reason

    @staticmethod
    def _key(args: dict) -> tuple:
        return tuple(sorted((k, " ".join(str(v).lower().split())) for k, v in args.items()))

    def _stop(self, why: str, say: str, args: dict) -> dict:
        self.stopped.append({"why": why, "args": dict(args)})
        return {"status": "not_booked", "why": why, "say": say}

    def check(self, args: dict, caller_said: str) -> dict | None:
        """None means the booking may go ahead. Anything else is the answer the model gets instead.
        Values the business offers are put into their exact offered form in `args` ("4 pm" becomes "4:00 PM")."""
        for field, offered in self.choices.items():
            if field in args:
                exact = canon(args[field], offered)
                if exact is None:
                    return self._stop(f"{field} not offered", f"Nothing was booked. For {field} the business offers only: {', '.join(offered)}. Ask the caller to choose one.", args)
                args[field] = exact
        key = self._key(args)
        if key in self.done:  # the same booking again: answer as before, book nothing
            self.stopped.append({"why": "same booking sent again", "args": dict(args)})
            return {**self.done[key], "note": "This is already booked. Do not book it again."}
        if "name" in args and not real_name(args.get("name")):
            return self._stop("no name yet", "Nothing was booked. Ask the caller's name, read the details back, and book after they say yes.", args)
        if args.get("date"):
            try:
                day = datetime.fromisoformat(str(args["date"])[:10]).date()
            except ValueError:
                return self._stop("date not understood", "Nothing was booked. Ask the caller which day they want.", args)
            if not self.now.date() <= day <= self.now.date() + timedelta(days=MAX_DAYS_AHEAD):
                return self._stop("date out of range", "Nothing was booked. That day is in the past or too far ahead. Ask the caller which day they want.", args)
        if not said_yes(caller_said):
            return self._stop("the caller has not said yes", "Nothing was booked. Read the details back in one sentence and ask the caller to confirm.", args)
        return None

    def record(self, args: dict, result: dict):
        if isinstance(result, dict) and result.get("status") == "booked":
            self.done[self._key(args)] = result
