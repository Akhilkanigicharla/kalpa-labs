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


def live_day(rows, now=None):
    """The same shape from the shared count in the brain-watch Worker (ai_count.py): every caller but the brain itself
    (the brain counts its own calls), and a model a provider closed for the day stays closed until that time."""
    now = now or now_utc()
    out = {"calls": {}, "tokens": {}, "neurons": 0.0, "or_calls": 0, "closed": {}}
    for r in rows or []:
        k = f"{r['key']}|{r['model']}"
        if r.get("closed_until") and r["closed_until"] > now.timestamp():
            until = datetime.fromtimestamp(r["closed_until"], timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            out["closed"][k] = max(until, out["closed"].get(k, ""))
        if r.get("who") == "brain":
            continue
        n, tin, tout = int(r.get("calls") or 0), int(r.get("tok_in") or 0), int(r.get("tok_out") or 0)
        out["calls"][k] = out["calls"].get(k, 0) + n
        t = out["tokens"].setdefault(k, [0, 0])
        t[0], t[1] = t[0] + tin, t[1] + tout
        if r["key"] == CF:
            out["neurons"] += neurons(r["model"], tin / max(1, n), tout / max(1, n)) * n if (tin or tout) else CF_GUESS * n
        if r["key"] == OR:
            out["or_calls"] += n
    return out


def larger(a, b):
    """The larger count of each kind: the teams' files and the shared count overlap, so they are never added."""
    out = {"calls": dict(a["calls"]), "tokens": {k: list(v) for k, v in a["tokens"].items()}, "neurons": max(a["neurons"], b["neurons"]),
           "or_calls": max(a["or_calls"], b["or_calls"]), "closed": dict(a["closed"])}
    for k, n in b["calls"].items():
        out["calls"][k] = max(n, out["calls"].get(k, 0))
    for k, t in b["tokens"].items():
        mine = out["tokens"].setdefault(k, [0, 0])
        mine[0], mine[1] = max(mine[0], t[0]), max(mine[1], t[1])
    for k, until in b["closed"].items():
        out["closed"][k] = max(until, out["closed"].get(k, ""))
    return out


class Shared:
    """The teams' side of the count, read from GitHub at most every 10 minutes (only files whose sha changed are
    fetched again). A failed read keeps the last good count; with none yet the brain goes by its own count alone."""

    def __init__(self, env, call=http, clock=now_utc):
        self.env, self.call, self.clock = env, call, clock
        self.files, self.shas, self.read_at, self.day = {}, {}, None, team_day({})

    def refresh(self, force=False):
        now = self.clock()
        if not force and self.read_at and now - self.read_at < EVERY:
            return self.day
        self.read_at = now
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
        live = ai_count.today(self.env, now=now) if self.env.get("BEAT_KEY") else None
        if live is not None:
            self.day = larger(self.day, live_day(live, now))
        return self.day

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
            return mine + day["calls"].get(f"{key}|{name}", 0) < GROQ_DAY[0] * share and used_tok < GROQ_DAY[1] * share
        if prov == CF:
            return own.get("cf_neurons", 0) + day["neurons"] < CF_DAY * share
        if prov == OR:
            return own.get("or_calls", 0) + day["or_calls"] < OR_DAY * share
        if m.get("real_cap"):
            return mine + day["calls"].get(f"{key}|{name}", 0) < m["real_cap"] * share
        return True

