#!/usr/bin/env python3
"""When a used-up free model may be asked again (25 Dec 2026, Akhil: "Why 64 agents ared idel").

Until today one "used up for today" answer closed a model for all 12 teams until 00:00 UTC. No provider but Cloudflare and
OpenRouter works on that clock, so on 25 Dec one refusal at 00:20 UTC closed Groq and Gemini Flash for the next 24 hours, the
checkers among them, and finished drafts sat in the queue as "vigil unavailable":
  * Google: "Requests per day (RPD) quotas reset at midnight Pacific time" (ai.google.dev/gemini-api/docs/rate-limits, 25 Dec 2026),
    which is 1:30 PM IST in winter;
  * Groq: the day's allowance refills all the time; its own header example says x-ratelimit-reset-requests: 2m59.56s for the
    per-day limit, and a 429 carries retry-after in seconds (console.groq.com/docs/rate-limits, 25 Dec 2026);
  * OpenRouter and Cloudflare: 00:00 UTC.
Usage files (00-hq/agents/usage/<world>.json) keep "spent_models" as {"KEY|model": "ask again at, UTC"}; the older list
is dropped (it kept the checkers shut on 25 Dec after this file was already in). Standard library only; imported by runner.py."""
import re
from datetime import datetime, timedelta, timezone, tzinfo

GEMINI, GROQ = "GEMINI_API_KEY", "GROQ_API_KEY"
try:
    from zoneinfo import ZoneInfo
    PACIFIC = ZoneInfo("America/Los_Angeles")
except Exception:
    class _Pacific(tzinfo):
        def _dst_on(self, dt):
            y = dt.year
            mar1 = datetime(y, 3, 1)
            nov1 = datetime(y, 11, 1)
            start = mar1 + timedelta(days=(6 - mar1.weekday()) % 7 + 7, hours=2)
            end = nov1 + timedelta(days=(6 - nov1.weekday()) % 7, hours=1)
            naive = dt.replace(tzinfo=None)
            return start <= naive < end
        def utcoffset(self, dt): return timedelta(hours=-7 if dt and self._dst_on(dt) else -8)
        def dst(self, dt): return timedelta(hours=1 if dt and self._dst_on(dt) else 0)
        def tzname(self, dt): return "PDT" if dt and self._dst_on(dt) else "PST"
    PACIFIC = _Pacific()
DOWN_HOURS = 3       # a 404 on a free model is often the host being away: look again a few times a day, not 48
OLD_MARK = "T23:59:59Z"  # a list turned into dates on 25 Dec; no provider resets at that second, so it is never a real time
GROQ_DEFAULT = 3600  # Groq named a daily limit but no wait
ORG_RX = re.compile(r"\borg_\w+|\b(?:sk|gsk|AIza|cfut)[-_]?\w{8,}")


def utcnow():
    return datetime.now(timezone.utc)


def stamp(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def day(key, now=None):
    """The date the provider counts today's free calls under."""
    return (now or utcnow()).astimezone(PACIFIC if key == GEMINI else timezone.utc).strftime("%Y-%m-%d")


def next_reset(key, now=None):
    zone = PACIFIC if key == GEMINI else timezone.utc
    local = (now or utcnow()).astimezone(zone)
    return datetime(local.year, local.month, local.day, tzinfo=zone) + timedelta(days=1)


def back_at(key, code, wait=None, now=None):
    """The moment this model may be asked again, after an answer that means "not now, and a retry won't help"."""
    now = now or utcnow()
    if code == 404:
        return now + timedelta(hours=DOWN_HOURS)
    if key == GROQ and code == 429:
        return min(now + timedelta(seconds=max(60, wait or GROQ_DEFAULT)), now + timedelta(days=1))
    return next_reset(key, now)


def close(usage, key, model, code, wait=None, now=None):
    if not isinstance(usage.get("spent_models"), dict):
        usage["spent_models"] = {}
    usage["spent_models"][f"{key}|{model}"] = stamp(back_at(key, code, wait, now))


def closed(usage, now=None):
    """The models this usage file still keeps shut: {"KEY|model": "ask again at"}."""
    at, got = stamp(now or utcnow()), usage.get("spent_models") or {}
    if not isinstance(got, dict):  # the list written before 25 Dec says nothing about when: ask again now, one refusal costs one call
        return {}
    return {k: v for k, v in got.items() if str(v) > at and not str(v).endswith(OLD_MARK)}


def current(usage, now=None):
    """One world's file with only what still counts today, each provider on its own clock (so a new Google day starts at 08:00 UTC
    in winter even when the file was last written at 07:00, and a model shut until then stays shut over UTC midnight)."""
    google = usage.get("google_date") or usage.get("date")
    live = {k: (google if k.startswith(GEMINI) else usage.get("date")) == day(k.split("|")[0], now)
            for part in ("calls", "tokens") for k in usage.get(part) or {}}
    return {"calls": {k: n for k, n in (usage.get("calls") or {}).items() if live[k]},
            "tokens": {k: r for k, r in (usage.get("tokens") or {}).items() if live[k]},
            "spent": list(usage.get("spent") or []) if usage.get("date") == day("", now) else [],
            "spent_models": closed(usage, now)}


def why(body):
    """The provider's own reason for one refusal, on one line and with no account id or key (Actions logs are public)."""
    return ORG_RX.sub("***", " ".join(str(body or "").split()))[:220]
