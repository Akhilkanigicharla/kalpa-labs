"""What the video worker spends on the free models, counted twice (2 Jan 2027, review of the customer reserve, PR 477):

1. For the whole company: each call goes into a usage file like the agents' own (00-hq/agents/usage/mapstory.json, same
   format as runner.save_usage), so the agents (runner.day_totals) and the brain (brain/shared_quota.team_day) count what
   the orders spent. The workflow commits the file after each run (map-story-orders.yml); MS_USAGE_FILE names it, and
   nothing is written without it (tests, self tests).
2. For one order: its use over all its tries is kept in the order ("use": {"KEY|model" or "KEY": [calls, amount]}), and a
   model is refused once the order has used its part (PER_ORDER in 00-hq/agents/quota_share.py: Groq tokens, Cloudflare
   neurons), so no order can spend more than the room the agents and the brain keep for it. The worker then moves to the
   next model, and an order with no model left goes to a person after its tries.
Cloudflare's answer carries its own "neurons"; without it the price list is used.
"""
import importlib.util
import json
import os
import urllib.error
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
_spec = importlib.util.spec_from_file_location("kl_quota_share", os.path.join(ROOT, "00-hq", "agents", "quota_share.py"))
QS = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(QS)
PER_ORDER, CF = QS.PER_ORDER, QS.CF
HOSTS = {"api.groq.com": "GROQ_API_KEY", "api.cloudflare.com": CF}


class OverBudget(ValueError):
    """This order has used its part of this model; the worker tries the next one."""


def key_of(url):
    host = url.split("/")[2] if "://" in url else ""
    return HOSTS.get(host)


def budget_key(key, model):
    return key if key == CF else f"{key}|{model}"


def today():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


class Meter:
    """Wraps the worker's post(url, headers, payload); counts model calls and refuses a model past an order's part."""

    def __init__(self, post, path=None):
        self.post, self.path, self.use = post, path, None
        self.day = {"calls": {}, "tokens": {}, "refused": {}}

    def order(self, use):
        self.use = use   # the order's own dict: changed in place, saved with the order

    def __call__(self, url, headers, payload):
        key = key_of(url)
        if not key:
            return self.post(url, headers, payload)
        model = str(payload.get("model", ""))
        bk, k = budget_key(key, model), f"{key}|{model}"
        if self.use is not None and bk in PER_ORDER:
            calls, amount = (list(self.use.get(bk) or []) + [0, 0])[:2]
            if calls >= PER_ORDER[bk][0] or amount >= PER_ORDER[bk][1]:
                raise OverBudget(f"this order has used its part of {model}")
        try:
            body = self.post(url, headers, payload)
        except urllib.error.HTTPError as e:
            r = f"{k}|{e.code}"
            self.day["refused"][r] = self.day["refused"].get(r, 0) + 1
            raise
        u = (body or {}).get("usage") or {}
        tin, tout = int(u.get("prompt_tokens") or 0), int(u.get("completion_tokens") or 0)
        cached = int((u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0)
        self.day["calls"][k] = self.day["calls"].get(k, 0) + 1
        row = self.day["tokens"].setdefault(k, [0, 0, 0])
        row[0], row[1], row[2] = row[0] + tin, row[1] + tout, row[2] + cached
        if self.use is not None:
            amount = float(u["neurons"]) if key == CF and u.get("neurons") else (
                QS.neurons(model, 1, [tin, tout]) if key == CF else max(0, tin - cached) + tout)
            calls, had = (list(self.use.get(bk) or []) + [0, 0])[:2]
            self.use[bk] = [calls + 1, round(had + amount, 1)]
        return body

    def save(self):
        """Add this run's calls to today's usage file (a new UTC day starts a new count)."""
        if not self.path or not self.day["calls"] and not self.day["refused"]:
            return False
        try:
            with open(self.path, encoding="utf-8") as fh:
                old = json.load(fh)
        except (OSError, ValueError):
            old = {}
        if old.get("date") != today():
            old = {}
        out = {"date": today(), "google_date": today(), "calls": dict(old.get("calls") or {}), "tokens": dict(old.get("tokens") or {}),
               "refused": dict(old.get("refused") or {}), "spent": [], "spent_models": {}}
        for k, n in self.day["calls"].items():
            out["calls"][k] = out["calls"].get(k, 0) + n
        for k, r in self.day["tokens"].items():
            out["tokens"][k] = [a + b for a, b in zip((list(out["tokens"].get(k) or []) + [0, 0, 0])[:3], r)]
        for k, n in self.day["refused"].items():
            out["refused"][k] = out["refused"].get(k, 0) + n
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, sort_keys=True)
            fh.write("\n")
        self.day = {"calls": {}, "tokens": {}, "refused": {}}
        return True
