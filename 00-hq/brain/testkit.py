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



def green_pr(n, head, merged=None):
    """GitHub answers for one of our own, all-green, open pull request n into main at commit head (merge_card.py)."""
    pull = {"number": n, "title": "A change", "body": "After: it works.", "state": "open", "draft": False, "mergeable": True,
            "mergeable_state": "clean", "user": {"login": "Akhilkanigicharla"},
            "head": {"sha": head, "repo": {"full_name": "Akhilkanigicharla/kalpa-labs"}},
            "base": {"ref": "main", "repo": {"full_name": "Akhilkanigicharla/kalpa-labs"}}}
    runs = [{"name": c, "status": "completed", "conclusion": "success"} for c in ("gate", "hygiene", "engineering")]
    files = [{"filename": "README.md", "status": "modified", "sha": "f1", "additions": 1, "deletions": 0, "patch": "+a line"}]
    return [("GET", rf"/pulls/{n}/files", (200, files)), ("GET", rf"/pulls/{n}$", (200, pull)),
            ("GET", r"/check-runs", (200, {"check_runs": runs})), ("PUT", rf"/pulls/{n}/merge$", (200, merged or {"merged": True}))]


def card(b, aid, head, n=7):
    """A test card made with ask_approval: the change is on the read-and-ready list and the card keeps its stamp."""
    import json, merge_card
    with open(os.path.join(b.st.dir, "ready.json"), "w", encoding="utf-8") as fh:
        json.dump({str(n): {"sha": head, "words": "It works, in plain words.", "by": "claude", "at": "2026-12-25T07:00:00Z"}}, fh)
    b.st.d["approvals"][aid]["card"] = {"title": "A change", "words": "It works, in plain words.", "base": "main",
                                        "files": ["README.md:f1"], "sha": head}
    assert merge_card  # the stamp's shape is merge_card.stamp's
