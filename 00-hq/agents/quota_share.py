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
# its listed price, so about 28 answers a day (counted in neurons, see CF_DAY below). Gemini Flash and Flash-Lite: about 20 a day reported (Google publishes none).
TEAM_CAP = {}   # Cloudflare: counted in neurons since 2 Jan 2027 (TEAM_NEURONS, below)
TEAM_CAP_MODEL = {"gemini-3.5-flash-lite": 12, "gemini-3.6-flash": 12}
DAILY_RX = re.compile(r"per[- ]?day|daily", re.I)
# Customer orders first (2 Jan 2027). A paid Map Story video (08-microapps/map-story/service/worker.py: writer Groq gpt-oss-120b,
# fact check Groq qwen3.8-27b, Cloudflare as backup) waited on 1 Jan night because the agents had spent every free model's day.
# A moving part of each day is kept for it, and no agent, builder, CEO job or brain job may use it (Akhil's own questions to the
# brain always get through; 00-hq/brain/shared_quota.py keeps the same numbers):
#   * always room for SPARE orders, so a new order starts at once;
#   * while paid orders are open (the site's count, LOAD_URL), room for every open order plus SPARE;
#   * in the last RELEASE_HOURS before 00:00 UTC, when the day resets, only what open orders still need.
# PER_ORDER = the most ONE order may use over all its tries; the worker refuses a model once an order has used its part
# (08-microapps/map-story/service/usage_log.py), so what is kept is what an order can use, retries included. Sizes:
#   Groq (calls, tokens): two full videos as measured in the 2 Jan 2027 test runs (3 calls / 14K tokens on gpt-oss-120b,
#   2 / 4K on qwen3.8-27b, runs 53236129866 and 53237316811);
#   Cloudflare (calls, neurons): a whole video made on Cloudflare when Groq's day is spent, worst case 3 drafts on
#   gpt-oss-120b and 3 checks on gpt-oss-20b, about 1,800 neurons (5 answers at CF_GUESS; review of 2 Jan 2027).
# What an order has used is also written to usage/mapstory.json, so everyone's day totals include it once it is spent.
PER_ORDER = {"GROQ_API_KEY|openai/gpt-oss-120b": (6, 28_000), "GROQ_API_KEY|qwen/qwen3.8-27b": (4, 8_000), "CLOUDFLARE_API_TOKEN": (6, 1_800)}
SPARE, RELEASE_HOURS = 1, 3
LOAD_URL = "https://kalpalabs.dpdns.org/map-story/api/load"
LOAD_KEY_ENV = "MS_LOAD_KEY"   # the count is private: sent as the x-kalpa-key header (GitHub secret, Netlify setting, brain env)
KEPT = SPARE   # orders kept room for right now; refresh() sets it once per run
# Cloudflare Workers AI is counted in neurons, as Cloudflare bills it and the brain counts it: 10,000 a day for the account.
# Neurons per million tokens (in, out), Cloudflare's price list; a call with no tokens written down counts as CF_GUESS.
CF, CF_DAY, CF_GUESS = "CLOUDFLARE_API_TOKEN", 10_000, 360
NEURONS = {"@cf/openai/gpt-oss-120b": (31818, 68182), "@cf/openai/gpt-oss-20b": (18182, 27273),
           "@cf/zai-org/glm-4.7-flash": (5500, 36400), "@cf/google/gemma-4-26b-a4b-it": (9091, 27273),
           "@cf/meta/llama-3.1-8b-instruct-fp8-fast": (4119, 34868), "@cf/nvidia/nemotron-3-120b-a12b": (45455, 136364)}
TEAM_NEURONS = 5_760   # drafting teams: 16 answers at CF_GUESS, as before (TEAM_CAP); everyone else stops at CF_DAY - kept
BASE_NEURONS = 0.0     # other worlds' Cloudflare neurons today, set by refresh(folder, world)
NOTED = set()          # one log line per run for each model the reserve turned away


def neurons(model, calls, row):
    """Neurons for calls of one Cloudflare model with token row [in, out, cached]."""
    tin, tout = (list(row or []) + [0, 0, 0])[:2]
    price = NEURONS.get(model)
    if not price or not (tin or tout):
        return CF_GUESS * calls
    return (tin * price[0] + tout * price[1]) / 1_000_000


def day_neurons(usage):
    """Cloudflare neurons in one usage file's calls and tokens (only today's part, see quota_clock.current)."""
    calls, toks = usage.get("calls") or {}, usage.get("tokens") or {}
    return sum(neurons(k.split("|", 1)[1], n, toks.get(k)) for k, n in calls.items() if k.startswith(CF + "|"))


def orders_kept(open_orders, hour_utc):
    """Orders to keep room for: open orders plus SPARE, or only the open ones close to the reset."""
    return max(0, open_orders) + (0 if hour_utc >= 24 - RELEASE_HOURS else SPARE)


def refresh(fetch=None, now=None, folder=None, world=None, env=None):
    """Read how many paid orders are open and set KEPT; with folder, also add up the other worlds' Cloudflare neurons.
    If the count can't be read (the site is down or not updated, or the key is missing), no open order is assumed, so
    SPARE still keeps room for one."""
    global KEPT, BASE_NEURONS
    import datetime, json as _json, os, urllib.request
    now = now or datetime.datetime.now(datetime.timezone.utc)
    env = os.environ if env is None else env
    try:
        hdr = {"User-Agent": "kalpa-agents", "x-kalpa-key": env[LOAD_KEY_ENV]}
        req = urllib.request.Request(LOAD_URL, headers=hdr)
        body = fetch(LOAD_URL, hdr) if fetch else urllib.request.urlopen(req, timeout=5).read()
        n = int(_json.loads(body)["open"])
    except Exception:  # noqa: BLE001
        n = 0
    KEPT = orders_kept(n, now.hour)
    NOTED.clear()
    if folder:
        import quota_clock
        BASE_NEURONS = 0.0
        for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            if f.endswith(".json") and f[:-5] != world:
                try:
                    BASE_NEURONS += day_neurons(quota_clock.current(_json.load(open(os.path.join(folder, f), encoding="utf-8"))))
                except (OSError, ValueError, KeyError):
                    continue
    return KEPT


def reserved(key, model, kind="calls"):
    """Calls, tokens or neurons of this key and model's day kept for customer orders right now."""
    r = PER_ORDER.get(f"{key}|{model}") or PER_ORDER.get(key) or (0, 0)
    return KEPT * r[0 if kind == "calls" else 1]


def note(key, model, world):
    """Say in the log when the reserve, and nothing else, turned a job away (once per model and run)."""
    if (key, model) not in NOTED:
        NOTED.add((key, model))
        print(f"  reserve: {model} kept for customer orders ({KEPT} kept), not used by {world or 'everyone'}")


def share(cap, world):
    if world is None:
        return cap
    return int(cap * (PRIORITY_SHARE if world in PRIORITY else TEAM_SHARE if world in MARKETING else OTHER_SHARE))


def allowed(cap, world, key=None, model=None, kind="calls"):
    """The part of a daily cap this world may use: never the customer orders' reserve, then its own share of the rest."""
    if cap >= 10**9:
        return cap
    return share(max(0, cap - reserved(key, model, kind)), world)


def over(used_now, cap, world, key=None, model=None, kind="calls"):
    """used_now >= allowed(...), logging it when the reserve is the only reason."""
    if used_now < allowed(cap, world, key, model, kind):
        return False
    if cap < 10**9 and used_now < share(cap, world):
        note(key, model, world)
    return True


def team_full(key, model, model_calls, provider_calls, world, usage=None):
    if key == CF:   # neurons, for the whole account: everyone stops short of the customer orders' part
        spent = BASE_NEURONS + day_neurons(usage or {})
        if spent >= CF_DAY - reserved(CF, model, "neurons"):
            if spent < CF_DAY:
                note(key, model, world)
            return True
        return world not in PRIORITY and world is not None and spent >= TEAM_NEURONS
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
