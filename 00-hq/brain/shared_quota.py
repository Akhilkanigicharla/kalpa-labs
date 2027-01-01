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
import json, threading, time
from concurrent.futures import ThreadPoolExecutor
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
OLD, CHAT_WAIT = timedelta(minutes=30), 2.0   # a count this old (or from another day) is worth a short wait, once per read
CF_GUESS = 360              # neurons for a call whose tokens nobody wrote down (a 7K-in / 2K-out gpt-oss-120b answer)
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
            if isinstance(n, bool) or not isinstance(n, (int, float)):
                continue              # one broken count never throws away every team's count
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
    """The teams' side of the count, read from GitHub at most every 10 minutes (changed files fetched in parallel).
    Quick chat calls use the cached count and refresh it in the background; only when that count is missing, old or
    from another day do they wait for the refresh, CHAT_WAIT seconds at most."""

    def __init__(self, env, call=http, clock=now_utc):
        self.env, self.call, self.clock = env, call, clock
        self.files, self.shas, self.read_at, self.day = {}, {}, None, team_day({})
        self._lock = threading.Lock()
        self._refreshing, self._good, self._until, self._done = False, None, 0.0, threading.Event()

    def _fetch_one(self, item):
        name, sha, url = item
        st, text = self.call("GET", url, {}, timeout=8, tries=1, raw=True)
        if st == 200:
            try:
                return name, sha, json.loads(text)
            except ValueError:
                pass
        return name, sha, None

    def _do_refresh(self, now):
        try:
            tok = self.env.get("GH_TOKEN") or self.env.get("GITHUB_TOKEN")
            hdr = {"Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {tok}"} if tok else {})}
            st, listing = self.call("GET", LIST, hdr, timeout=8, tries=1)
            if st != 200 or not isinstance(listing, list):
                return
            names, todo = set(), []
            with self._lock:
                old_shas = dict(self.shas)
            for f in listing:
                name = f.get("name", "")
                if not name.endswith(".json") or not f.get("download_url"):
                    continue
                names.add(name)
                if old_shas.get(name) != f.get("sha"):
                    todo.append((name, f.get("sha"), f["download_url"]))
            fetched = []
            if len(todo) == 1:
                fetched = [self._fetch_one(todo[0])]
            elif todo:
                with ThreadPoolExecutor(max_workers=min(6, len(todo))) as pool:
                    fetched = list(pool.map(self._fetch_one, todo))
            with self._lock:
                for name, sha, data in fetched:
                    if data is not None:
                        self.files[name], self.shas[name] = data, sha
                for gone in set(self.files) - names:
                    self.files.pop(gone, None)
                    self.shas.pop(gone, None)
                self.day, self._good = team_day(self.files, now), now
        finally:
            with self._lock:
                self._refreshing = False
                self._done.set()

    def refresh(self, force=False, block=True):
        now = self.clock()
        with self._lock:
            stale = force or not self.read_at or now - self.read_at >= EVERY
            if not stale:
                return self.day
            if self._refreshing:
                return self.day
            self._refreshing = True
            self.read_at, self._until = now, time.monotonic() + CHAT_WAIT
            self._done.clear()
            cached = self.day
        if not block:
            try:
                threading.Thread(target=self._do_refresh, args=(now,), daemon=True).start()
            except RuntimeError:      # no room for a thread: the next question tries again, counts never freeze
                with self._lock:
                    self._refreshing, self.read_at = False, None
                    self._done.set()
            return cached
        self._do_refresh(now)
        with self._lock:
            return self.day

    def room(self, m, own, quick):
        """May the brain ask model m now? own = the brain's own day: {"calls": {model: n}, "tok": {model: [in, out]},
        "cf_neurons": n, "or_calls": n} (models.Models.own). quick = Akhil is waiting in the chat."""
        day, share = self.refresh(block=not quick), (1.0 if quick else BACKGROUND)
        now, good = self.clock(), self._good
        if self._refreshing and (not good or now - good >= OLD or now.date() != good.date()):
            self._done.wait(max(0.0, self._until - time.monotonic()))
        day = self.day
        key, name, prov = m["key"], m["model"], bills(m)
        until = day["closed"].get(f"{key}|{name}")
        if until:
            return False  # a team was told "used up for today" on this model
        mine = own.get("calls", {}).get(name, 0)
        if prov == GROQ:
            t = day["tokens"].get(f"{key}|{name}", [0, 0])
            used_tok = sum(t) + sum(own.get("tok", {}).get(name, [0, 0]))
            return mine + day["calls"].get(f"{key}|{name}", 0) < GROQ_DAY[0] * share and used_tok < GROQ_DAY[1] * share
        if prov == CF:
            return own.get("cf_neurons", 0) + day["neurons"] < CF_DAY * share
        if prov == OR:
            return own.get("or_calls", 0) + day["or_calls"] < OR_DAY * share
        if m.get("real_cap"):
            return mine + day["calls"].get(f"{key}|{name}", 0) < m["real_cap"] * share
        return True

