#!/usr/bin/env python3
"""Who may use how much of a free model's day (24 Dec 2026). On 23-24 Dec the 12 drafting teams made about 1,750 calls in 9
hours, about 1,450 of them refused, and left the brain, the CEO job and the builder with "none answered". So:
  * drafting teams stop at TEAM_SHARE of every known daily cap; the rest is kept for PRIORITY users;
  * models without a published cap that the brain needs get a team cap here (TEAM_CAP), Cloudflare's shared pool too;
  * a "used up for today" answer (daily 429, 402 credits, 404 model gone) ends that model for everyone until 00:00 UTC,
    instead of a 30 s wait and a retry every half hour.
Standard library only; imported by runner.py."""
import re

PRIORITY = {"autoship", "ceo", "brain", "recipes"}  # the free builder (00-hq/autoship), the daily CEO job, the company brain,
# and the written jobs (31 Dec 2026: they get first call on the shared allowance; the 12 drafting teams stop at 60%)
TEAM_SHARE = 0.6
# 25 Dec 2026: the free builder and the CEO job stop at 85%, so the last 15% of every free day is left for Akhil's own
# questions to the brain (00-hq/brain/shared_quota.py reads these files and keeps the same 15% back from its own jobs).
PRIORITY_SHARE = 0.85
# Marketing's own share (25 Dec 2026, Akhil: marketing must keep working on customers and promotion without Claude): the other
# drafting teams stop at OTHER_SHARE of a day, so the last part of the teams' share is left for the marketing team alone.
MARKETING = {"marketing"}
OTHER_SHARE = 0.45
# Cloudflare: 10,000 free neurons a day for the whole account; one 7K-in / 2K-out gpt-oss-120b answer is about 360 neurons at
# its listed price, so about 28 answers a day. Gemini Flash and Flash-Lite: about 20 a day reported (Google publishes none).
TEAM_CAP = {"CLOUDFLARE_API_TOKEN": 16}
TEAM_CAP_MODEL = {"gemini-3.5-flash-lite": 12, "gemini-3.6-flash": 12}
DAILY_RX = re.compile(r"per[- ]?day|daily", re.I)
# Customer orders first (2 Jan 2027). A paid Map Story video (08-microapps/map-story/service/worker.py: writer Groq gpt-oss-120b,
# fact check Groq qwen3.8-27b, Cloudflare as backup) waited on 1 Jan night because the agents had spent every free model's day.
# A moving part of each day is kept for it, and no agent, builder, CEO job or brain job may use it (Akhil's own questions to the
# brain always get through; 00-hq/brain/shared_quota.py keeps the same numbers):
#   * always room for SPARE full videos, each with one retry, so a new order starts at once;
#   * while paid orders are open (the site's count, LOAD_URL), room for every open order plus SPARE;
#   * in the last RELEASE_HOURS before 00:00 UTC, when the day resets, only what open orders still need.
# PER_ORDER = what one full video (writer drafts, code checks, fact check) used at most in the 2 Jan 2027 test runs on a GitHub
# runner (runs 53236129866 and 53237316811): (calls, tokens) per Groq model; for Cloudflare (calls, neurons). Kept x2: one retry.
PER_ORDER = {"GROQ_API_KEY|openai/gpt-oss-120b": (3, 14_000), "GROQ_API_KEY|qwen/qwen3.8-27b": (2, 4_000), "CLOUDFLARE_API_TOKEN": (5, 650)}
SPARE, RELEASE_HOURS = 1, 3
LOAD_URL = "https://kalpalabs.dpdns.org/map-story/api/load"
KEPT = SPARE   # full videos (each with one retry) kept right now; refresh() sets it once per run


def orders_kept(open_orders, hour_utc):
    """Full videos to keep room for: open orders plus SPARE, or only the open ones close to the reset."""
    return max(0, open_orders) + (0 if hour_utc >= 24 - RELEASE_HOURS else SPARE)


def refresh(fetch=None, now=None):
    """Read how many paid orders are open and set KEPT. If the count can't be read (the site is down, or not updated yet),
    no open order is assumed, so SPARE still keeps room for one."""
    global KEPT
    import datetime, json as _json, urllib.request
    now = now or datetime.datetime.now(datetime.timezone.utc)
    try:
        body = fetch(LOAD_URL) if fetch else urllib.request.urlopen(urllib.request.Request(LOAD_URL, headers={"User-Agent": "kalpa-agents"}), timeout=5).read()
        n = int(_json.loads(body)["open"])
    except Exception:  # noqa: BLE001
        n = 0
    KEPT = orders_kept(n, now.hour)
    return KEPT


def reserved(key, model, kind="calls"):
    """Calls (kind "calls") or tokens (kind "tokens") of this key and model's day kept for customer orders right now."""
    r = PER_ORDER.get(f"{key}|{model}") or PER_ORDER.get(key) or (0, 0)
    return KEPT * 2 * r[0 if kind == "calls" else 1]


def allowed(cap, world, key=None, model=None, kind="calls"):
    """The part of a daily cap this world may use: never the customer orders' reserve, then its own share of the rest."""
    if cap >= 10**9:
        return cap
    cap = max(0, cap - reserved(key, model, kind))
    if world is None:
        return cap
    return int(cap * (PRIORITY_SHARE if world in PRIORITY else TEAM_SHARE if world in MARKETING else OTHER_SHARE))


POOL_DAY = {"CLOUDFLARE_API_TOKEN": 28}   # the whole account's answers a day (see TEAM_CAP), for every user


def team_full(key, model, model_calls, provider_calls, world):
    if provider_calls >= POOL_DAY.get(key, 10**9) - reserved(key, model):
        return True   # everyone stops short of the customer orders' part of a shared pool
    if world in PRIORITY or world is None:
        return False
    return provider_calls >= TEAM_CAP.get(key, 10**9) or model_calls >= TEAM_CAP_MODEL.get(model, 10**9)


def gone_today(code, body):
    """True when this answer means "not again today", so no wait and no retry."""
    return code in (402, 404) or (code == 429 and bool(DAILY_RX.search(body or "")))


def err_text(err):
    """The body of an HTTP error, or "". It can be read once only, so it is kept on the error."""
    if not hasattr(err, "kl_text"):
        try:
            err.kl_text = (err.read() or b"").decode("utf-8", "replace")
        except Exception:
            err.kl_text = ""
    return err.kl_text


def skip_name(key, model, err):
    """What to leave alone for the rest of this run. 24 Dec 2026: one busy free model ("rate-limited upstream") made us skip all
    of OpenRouter for the run, while its other free models still answered."""
    return f"{key}|{model}" if "upstream" in err_text(err) else key


def refused(usage, key, model, err, why=""):
    """Count one refused or failed call by its code (31 Dec 2026: the usage files counted calls but not why they failed, so
    a model that answered 503 all day looked like one that answered). Kept as usage["refused"]["KEY|model|code"].
    Returns the log line."""
    code = getattr(err, "code", None) or ("timeout" if isinstance(err, TimeoutError) else type(err).__name__)
    k = f"{key}|{model}|{code}"
    usage.setdefault("refused", {})[k] = usage.setdefault("refused", {}).get(k, 0) + 1
    return f"  model {model} failed: {type(err).__name__} {str(err)[:80]} {why}"
