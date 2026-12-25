"""One shared count of every free AI call the company makes (25 Dec 2026, Akhil: "use all the resources"). Each caller
adds its calls to the brain-watch Worker (00-hq/brain-watch, D1 table ai_usage): the brain and other server jobs with the
BEAT_KEY they already hold, GitHub runs of our own repository with their short-lived OIDC token (the workflow needs
"permissions: id-token: write"), so no key is copied into GitHub. Reading it tells every caller what the whole company used
today on each model, and which models a provider closed for the day. A count that cannot be sent or read never stops
the caller's work: note() returns False and today() returns None. Standard library only.

  note("GROQ_API_KEY", "openai/gpt-oss-120b", "agents-b8", tok_in=900, tok_out=300)
  note(key, model, who, calls=0, refused=1, closed_until=<unix time of the provider's reset>)
  today() -> [{"day", "key", "model", "who", "calls", "tok_in", "tok_out", "refused", "closed_until"}, ...] or None
"""
import json, os, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

URL = "https://kalpa-brain-watch.kalpalabs.workers.dev"
AUD = "kalpa-brain-watch"
PACIFIC = ZoneInfo("America/Los_Angeles")
_token = {"v": "", "at": 0.0}


def provider_day(key, now=None):
    """The day a provider counts in: Google's free day ends at midnight Pacific, the others at 00:00 UTC."""
    now = now or datetime.now(timezone.utc)
    return (now.astimezone(PACIFIC) if key == "GEMINI_API_KEY" else now.astimezone(timezone.utc)).strftime("%Y-%m-%d")


def _auth(env):
    if len(env.get("BEAT_KEY", "")) >= 24:
        return env["BEAT_KEY"]
    req_url, req_tok = env.get("ACTIONS_ID_TOKEN_REQUEST_URL"), env.get("ACTIONS_ID_TOKEN_REQUEST_TOKEN")
    if not (req_url and req_tok):
        return ""
    if _token["v"] and time.time() - _token["at"] < 240:  # GitHub's token lives about 5 minutes
        return _token["v"]
    sep = "&" if "?" in req_url else "?"
    r = urllib.request.Request(f"{req_url}{sep}audience={AUD}", headers={"Authorization": f"Bearer {req_tok}"})
    with urllib.request.urlopen(r, timeout=5) as resp:
        _token.update(v=json.load(resp)["value"], at=time.time())
    return _token["v"]


def _call(method, path, body=None, env=None, opener=urllib.request.urlopen):
    env = os.environ if env is None else env
    try:
        auth = _auth(env)
        if not auth:
            return None
        url = env.get("BRAIN_WATCH_URL", URL).rstrip("/") + path
        req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, method=method,
                                     headers={"Authorization": f"Bearer {auth}", "Content-Type": "application/json",
                                              "User-Agent": "kalpa-ai-count"})
        with opener(req, timeout=5) as resp:
            return resp.status, resp.read()
    except Exception:  # noqa: BLE001  the count is a help; it never stops the work
        return None


def note(key, model, who, calls=1, tok_in=0, tok_out=0, refused=0, closed_until=None, env=None, opener=urllib.request.urlopen):
    got = _call("POST", "/usage", {"day": provider_day(key), "key": key, "model": model, "who": who[:40], "calls": calls,
                                   "tok_in": tok_in, "tok_out": tok_out, "refused": refused, "closed_until": closed_until},
                env, opener)
    return bool(got and got[0] == 204)


def today(env=None, opener=urllib.request.urlopen, now=None):
    """Every caller's count for today on each provider's clock (UTC and Pacific days both asked)."""
    days = sorted({provider_day("GEMINI_API_KEY", now), provider_day("GROQ_API_KEY", now)})
    got = _call("GET", "/usage?" + urllib.parse.urlencode([("day", d) for d in days]), None, env, opener)
    if not got or got[0] != 200:
        return None
    try:
        rows = json.loads(got[1])["rows"]
    except (ValueError, KeyError):
        return None
    return [r for r in rows if r["day"] == provider_day(r["key"], now)]
