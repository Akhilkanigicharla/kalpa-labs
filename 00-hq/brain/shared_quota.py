"""One count of the free daily limits that the brain shares with the GitHub agent teams (25 Dec 2026).

Why: at 10:24 IST on 25 Dec the brain's plain answer took 68 s and its council got 0 answers, because the agent teams on
GitHub had spent the same free keys first (Groq, Gemini, Cloudflare). The brain only counted its own calls, so its caps
could not keep anything back for Akhil. Now it also reads what the teams spent today (00-hq/agents/usage/<world>.json on
main, written by 00-hq/agents/runner.py) and puts both on one count:
  * Akhil's chat questions may use a provider's whole free day;
  * the brain's own background jobs stop at 85% of it, so the last 15% is his ("Reserve his share first");
  * the teams already stop at 60% and the free builder and CEO job at 85% (00-hq/agents/quota_share.py).

Free limits used (read 25 Dec 2026):
  * Groq: 100 requests and 200K tokens a day per model, for the whole organization (console.groq.com/docs/rate-limits);
  * Cloudflare Workers AI: 10,000 neurons a day for the account, reset 00:00 UTC; neurons per million tokens per model
    from developers.cloudflare.com/workers-ai/platform/pricing (the brain-watch Worker that fills the brain's "local"
    slot spends the same neurons, so that slot counts here too);
  * OpenRouter: 50 free-model requests a day under 10 dollars of credit, reset 00:00 UTC.
Gemini publishes no free numbers; a model's own "real_cap" in config.json is used where one is set.
Read-only: the brain never writes to the repo (brain.py Policy). Standard library only."""
import json
from datetime import timedelta

from util import http, now_utc, parse_ts

REPO = "Akhilkanigicharla/kalpa-labs"
LIST = f"https://api.github.com/repos/{REPO}/contents/00-hq/agents/usage?ref=main"
GROQ, CF, OR, GEMINI = "GROQ_API_KEY", "CLOUDFLARE_API_TOKEN", "OPENROUTER_API_KEY", "GEMINI_API_KEY"
GROQ_DAY = (100, 200_000)   # requests, tokens; per model
CF_DAY = 10_000             # neurons; whole account
OR_DAY = 50                 # requests; whole key
BACKGROUND = 0.85           # the brain's own jobs stop here; the rest of the day is Akhil's
EVERY = timedelta(minutes=10)
CF_GUESS = 360              # neurons for a call whose tokens nobody wrote down (a 7K-in / 2K-out gpt-oss-120b answer)
# Customer orders first (2 Jan 2027): room for paid Map Story videos that the brain's background jobs may not use; Akhil's own
# questions (quick) always get through. Copies of 00-hq/agents/quota_share.py (the brain is installed without that folder);
# test_shared_quota.py checks they match. Room for every open order plus SPARE orders, each PER_ORDER = the most one order
# may use over all its tries (the video worker refuses a model past it); in the last RELEASE_HOURS before 00:00 UTC only
# the open orders'. The open count comes from the site (LOAD_URL, private: the MS_LOAD_KEY env line is sent as x-kalpa-key),
# read with the teams' files; what orders spent is in the teams' folder too (usage/mapstory.json).
PER_ORDER = {"GROQ_API_KEY|openai/gpt-oss-120b": (6, 28_000), "GROQ_API_KEY|qwen/qwen3.8-27b": (4, 8_000), "CLOUDFLARE_API_TOKEN": (6, 1_800)}
SPARE, RELEASE_HOURS = 1, 3
LOAD_URL = "https://kalpalabs.dpdns.org/map-story/api/load"
LOAD_KEY_ENV = "MS_LOAD_KEY"


def orders_kept(open_orders, hour_utc):
    return max(0, open_orders) + (0 if hour_utc >= 24 - RELEASE_HOURS else SPARE)
NEURONS = {  # per million tokens: (in, out)
    "@cf/openai/gpt-oss-120b": (31818, 68182), "@cf/openai/gpt-oss-20b": (18182, 27273),
    "@cf/zai-org/glm-4.7-flash": (5500, 36400), "@cf/google/gemma-4-26b-a4b-it": (9091, 27273),
    "@cf/meta/llama-3.1-8b-instruct-fp8-fast": (4119, 34868), "@cf/nvidia/nemotron-3-120b-a12b": (45455, 136364),
}


def neurons(model, tin, tout):
    """Neurons one answer used, from its tokens; an unknown model or a call with no tokens counts as CF_GUESS."""
    price = NEURONS.get(model)
    if not price or not (tin or tout):
        return CF_GUESS
    return (tin * price[0] + tout * price[1]) / 1_000_000


def bills(m):
    """The provider whose free day a brain model spends: its own key, or "bills" for a slot that calls another
    provider (the local slot calls Workers AI through the brain-watch Worker)."""
    return m.get("bills") or m["key"]


def team_day(files, now=None):
    """What the agent teams spent today, from their usage files: {"calls": {"KEY|model": n}, "tokens": {"KEY|model":
    [in, out]}, "neurons": n, "or_calls": n, "closed": {"KEY|model": "until"}}. A file counts only for its own day: UTC for
    every provider, Pacific for Gemini ("google_date")."""
    now = now or now_utc()
    utc = now.strftime("%Y-%m-%d")
    from models import PACIFIC  # same Pacific clock as the brain's own counts
    pac = now.astimezone(PACIFIC).strftime("%Y-%m-%d")
    out = {"calls": {}, "tokens": {}, "neurons": 0.0, "or_calls": 0, "closed": {}}
    for d in files.values():
        if not isinstance(d, dict):
            continue
        for k, n in (d.get("calls") or {}).items():
            key, _, model = k.partition("|")
            if (d.get("google_date") if key == GEMINI else d.get("date")) not in ((pac,) if key == GEMINI else (utc,)):
                continue
            row = (list((d.get("tokens") or {}).get(k) or []) + [0, 0, 0])[:3]
            tin, tout = max(0, row[0] - row[2]), row[1]
            out["calls"][k] = out["calls"].get(k, 0) + int(n)
            t = out["tokens"].setdefault(k, [0, 0])
            t[0], t[1] = t[0] + tin, t[1] + tout
            if key == CF:
                each = neurons(model, tin / max(1, n), tout / max(1, n)) if (tin or tout) else CF_GUESS
                out["neurons"] += each * int(n)
            if key == OR:
                out["or_calls"] += int(n)
        closed = d.get("spent_models") or {}
        if isinstance(closed, dict) and d.get("date") == utc:
            for k, until in closed.items():
                if parse_ts(until) and parse_ts(until) > now and until > out["closed"].get(k, ""):
                    out["closed"][k] = until
    return out


class Shared:
    """The teams' side of the count, read from GitHub at most every 10 minutes (only files whose sha changed are
    fetched again). A failed read keeps the last good count; with none yet the brain goes by its own count alone."""

    def __init__(self, env, call=http, clock=now_utc):
        self.env, self.call, self.clock = env, call, clock
        self.files, self.shas, self.read_at, self.day, self.kept = {}, {}, None, team_day({}), SPARE
        self.noted = set()   # models the reserve alone turned away since the last read (logged once each)

    def refresh(self, force=False):
        now = self.clock()
        if not force and self.read_at and now - self.read_at < EVERY:
            return self.day
        self.read_at = now
        try:  # open paid video orders; unreadable (no key, site down or not updated yet) counts as none, SPARE keeps one
            st, j = self.call("GET", LOAD_URL, {"x-kalpa-key": self.env[LOAD_KEY_ENV]}, timeout=5, tries=1)
            n = int(j["open"]) if st == 200 and isinstance(j, dict) else 0
        except Exception:  # noqa: BLE001
            n = 0
        self.kept, self.noted = orders_kept(n, now.hour), set()
        tok = self.env.get("GH_TOKEN") or self.env.get("GITHUB_TOKEN")
        hdr = {"Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {tok}"} if tok else {})}
        st, listing = self.call("GET", LIST, hdr, timeout=8, tries=1)
        if st != 200 or not isinstance(listing, list):
            return self.day
        names = set()
        for f in listing:
            name = f.get("name", "")
            if not name.endswith(".json") or not f.get("download_url"):
                continue
            names.add(name)
            if self.shas.get(name) == f.get("sha"):
                continue
            st, text = self.call("GET", f["download_url"], {}, timeout=8, tries=1, raw=True)
            if st == 200:
                try:
                    self.files[name], self.shas[name] = json.loads(text), f.get("sha")
                except ValueError:
                    pass
        for gone in set(self.files) - names:
            self.files.pop(gone, None)
            self.shas.pop(gone, None)
        self.day = team_day(self.files, now)
        return self.day

    def _kept(self, name, ok, ok_without_reserve):
        """ok, and one log line when the customer orders' reserve, and nothing else, turned this model away."""
        if not ok and ok_without_reserve and name not in self.noted:
            self.noted.add(name)
            import sys
            print(f"shared_quota: {name} kept for customer orders ({self.kept} kept), not used by the brain's own job", file=sys.stderr)
        return ok

    def room(self, m, own, quick):
        """May the brain ask model m now? own = the brain's own day: {"calls": {model: n}, "tok": {model: [in, out]},
        "cf_neurons": n, "or_calls": n} (models.Models.own). quick = Akhil is waiting in the chat."""
        day, share = self.refresh(), (1.0 if quick else BACKGROUND)
        key, name, prov = m["key"], m["model"], bills(m)
        until = day["closed"].get(f"{key}|{name}")
        if until:
            return False  # a team was told "used up for today" on this model
        mine = own.get("calls", {}).get(name, 0)
        if prov == GROQ:
            t = day["tokens"].get(f"{key}|{name}", [0, 0])
            used_tok = sum(t) + sum(own.get("tok", {}).get(name, [0, 0]))
            rc, rt = (0, 0) if quick else (self.kept * x for x in PER_ORDER.get(f"{key}|{name}", (0, 0)))
            calls = mine + day["calls"].get(f"{key}|{name}", 0)
            return self._kept(name, calls < (GROQ_DAY[0] - rc) * share and used_tok < (GROQ_DAY[1] - rt) * share,
                              calls < GROQ_DAY[0] * share and used_tok < GROQ_DAY[1] * share)
        if prov == CF:
            keep = 0 if quick else self.kept * PER_ORDER[CF][1]   # neurons: a whole video made on Cloudflare
            spent = own.get("cf_neurons", 0) + day["neurons"]
            return self._kept(name, spent < (CF_DAY - keep) * share, spent < CF_DAY * share)
        if prov == OR:
            return own.get("or_calls", 0) + day["or_calls"] < OR_DAY * share
        if m.get("real_cap"):
            return mine + day["calls"].get(f"{key}|{name}", 0) < m["real_cap"] * share
        return True

