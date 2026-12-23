#!/usr/bin/env python3
"""Shared fakes for the company brain tests: no network, fake GitHub / Telegram / model answers."""
import os, re, sys, tempfile
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brain as B  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WF = os.path.join(ROOT, ".github", "workflows")
OWNER = "1905524851"


def ago(**kw):
    return B.iso(B.now_utc() - timedelta(**kw))


class Fake:
    """Records every HTTP call; answers from a table of (method, url regex) -> (status, body)."""
    def __init__(self, table=None):
        self.table, self.calls = list(table or []), []

    def __call__(self, method, url, headers=None, body=None, timeout=30, tries=3, raw=False):
        self.calls.append((method, url, body))
        for m, rx, ans in self.table:
            if m == method and re.search(rx, url):
                return ans(body) if callable(ans) else ans
        return 404, {"error": "not faked"}


def make(table=None, env=None, tg=None, dry=False, models_call=None):
    cfg = B.load_config()
    cfg["owner_id"] = OWNER
    st = B.State(tempfile.mkdtemp())
    gh_call = Fake(table)
    pol = B.Policy(cfg, st, dry=dry)
    gh = B.GitHub(cfg, "t", pol, call=gh_call)
    env = {"TELEGRAM_BOT_TOKEN": "x", "CEO_CHAT_ID": OWNER, **(env or {})}
    models = B.Models(cfg, env, st, call=models_call or Fake())
    tg = tg or Fake([("POST", r"/sendMessage$", (200, {"ok": True, "result": {"message_id": 1}})),
                     ("POST", r"/(answerCallbackQuery|editMessageText)$", (200, {"ok": True, "result": True}))])
    return B.Brain(cfg, env, st, gh, models, tg_call=tg), gh_call, tg


def run(rid, wf, conclusion="failure", status="completed", attempt=1, created=None, updated=None):
    return {"id": rid, "path": f".github/workflows/{wf}", "conclusion": conclusion, "status": status, "run_attempt": attempt,
            "created_at": created or ago(minutes=30), "updated_at": updated or ago(minutes=20)}


R = re.escape("Akhilkanigicharla/kalpa-labs")
