"""The record of one phone call: who said what, how fast we replied, how it ended.

Pure Python, no network. agent.py fills it during the call (callhooks.py does the wiring) and reads
`summary()` and `owner_note()` when the caller hangs up.

Privacy: the caller's number is masked everywhere except `caller` in the row for the business's own
table; each line is capped; nothing here is sent anywhere by this file.
"""
from __future__ import annotations

from datetime import datetime, timezone

MAX_LINES, MAX_CHARS = 200, 500
OUTCOMES = ("booked", "handed_over", "callback", "failed", "info")  # first match wins


def mask(phone: str) -> str:
    """919876543210 -> ********3210. Anything without 4 digits becomes 'hidden'."""
    digits = "".join(ch for ch in str(phone or "") if ch.isdigit())
    return "*" * (len(digits) - 4) + digits[-4:] if len(digits) >= 4 else "hidden"


def percentile(values: list[float], p: float) -> float | None:
    """Nearest-rank percentile; None when there is nothing to measure."""
    if not values:
        return None
    ordered = sorted(values)
    rank = max(1, min(len(ordered), int(-(-p * len(ordered) // 100))))
    return ordered[rank - 1]


def lines_from_context(messages: list[dict]) -> list[tuple[str, str]]:
    """(role, text) for the spoken turns in an LLM context; system and tool traffic are skipped."""
    out = []
    for m in messages or []:
        role, content = m.get("role"), m.get("content")
        if isinstance(content, list):  # some providers store parts
            content = " ".join(str(p.get("text", "")) for p in content if isinstance(p, dict))
        if role in ("user", "assistant") and isinstance(content, str) and content.strip():
            out.append(("caller" if role == "user" else "agent", content.strip()))
    return out


class CallLog:
    def __init__(self, client_id: str, caller: str = "", lang: str = "en", started: datetime | None = None):
        self.client_id, self.caller = str(client_id), "".join(ch for ch in str(caller) if ch.isdigit())
        self.started = started or datetime.now(timezone.utc)
        self.lang, self.langs = lang, [lang]
        self.lines: list[tuple[str, str]] = []
        self.reply_ms: list[int] = []
        self.events: list[dict] = []

    # ---- filled during the call
    def say(self, who: str, text: str):
        if who in ("caller", "agent") and str(text).strip() and len(self.lines) < MAX_LINES:
            self.lines.append((who, str(text).strip()[:MAX_CHARS]))

    def replied_in(self, seconds: float):
        """Time from the caller going quiet to our first sound, as the pipeline measured it."""
        if seconds is not None and 0 <= seconds < 120:
            self.reply_ms.append(int(round(seconds * 1000)))

    def event(self, kind: str, **data):
        self.events.append({"kind": kind, **data})
        if kind == "language" and data.get("to") and data["to"] not in self.langs:
            self.langs.append(data["to"])
        if kind == "language" and data.get("to"):
            self.lang = data["to"]

    def set_lines(self, lines: list[tuple[str, str]]):
        """Replace the transcript with the final one from the LLM context (it is the complete one)."""
        self.lines = []
        for who, text in lines:
            self.say(who, text)

    # ---- read at the end
    def outcome(self) -> str:
        kinds = {e["kind"] for e in self.events}
        return next((o for o in OUTCOMES if o in kinds), "info")

    def stats(self) -> dict:
        return {"replies": len(self.reply_ms), "reply_ms_p50": percentile(self.reply_ms, 50),
                "reply_ms_p95": percentile(self.reply_ms, 95), "reply_ms_max": max(self.reply_ms, default=None)}

    def summary(self, ended: datetime | None = None) -> dict:
        ended = ended or datetime.now(timezone.utc)
        booking = next((e for e in reversed(self.events) if e["kind"] == "booked"), None)
        reason = next((e.get("reason") for e in reversed(self.events) if e["kind"] in ("callback", "handed_over", "failed")), None)
        return {"client_id": self.client_id, "caller": mask(self.caller), "started_at": self.started.isoformat(),
                "seconds": max(0, int((ended - self.started).total_seconds())), "outcome": self.outcome(),
                "languages": list(self.langs), "caller_turns": sum(1 for w, _ in self.lines if w == "caller"),
                "booking": {k: v for k, v in (booking or {}).items() if k != "kind"} or None,
                "reason": reason, **self.stats()}

    def owner_note(self, business: str, ended: datetime | None = None) -> str:
        """One short message for the owner. Plain text, masked number, no transcript."""
        s = self.summary(ended)
        head = {"booked": "Booked on a call", "handed_over": "Call passed to you", "callback": "Call back asked",
                "failed": "Call needs you: the assistant had a problem", "info": "Call answered"}[s["outcome"]]
        parts = [f"{head} · {business}", f"Caller {s['caller']} · {s['seconds']} s · {', '.join(s['languages'])}"]
        if s["booking"]:
            parts.append(", ".join(f"{k}: {v}" for k, v in s["booking"].items()))
        if s["reason"]:
            parts.append(f"Why: {str(s['reason'])[:160]}")
        last = next((t for w, t in reversed(self.lines) if w == "caller"), "")
        if last and s["outcome"] != "booked":
            parts.append(f"Last thing they said: {last[:160]}")
        return "\n".join(parts)

    def row(self, ended: datetime | None = None) -> dict:
        """One row for the business's own call table (see supabase/voice_calls.sql, not applied yet)."""
        s = self.summary(ended)
        return {**s, "caller": self.caller, "caller_masked": s["caller"],
                "transcript": [{"who": w, "text": t} for w, t in self.lines], "events": self.events}
