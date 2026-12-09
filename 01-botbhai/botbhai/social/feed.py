"""A136: the Social Team asks the salon owner through the owner app's activity feed, and posts only after the owner taps OK.

    KL_ACTIVITY_URL=https://<site>/.netlify/functions/activity KL_AGENT_KEY=<kla_ key, a secret> \
      python -m social.team --out out/social --feed            # each ready draft becomes an "OK?" card in the owner app
      python -m social.team --out out/social --feed --publish  # pull the owner's taps, post only OK'd + due items, report back

The feed is the only gate in --feed mode: a draft the owner has not OK'd in the app stays held, whatever the manifest says.
The agent key comes from the environment (GitHub/Netlify secret Akhil sets); it is never printed or written to a file.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import urllib.error
import urllib.request

REF_OK = re.compile(r"^[A-Za-z0-9_.:-]{1,80}$")
KEY_OK = re.compile(r"^kla_[0-9a-f]{40}$")


class FeedError(RuntimeError):
    pass


def http_transport(url: str, key: str, body: dict) -> tuple[int, dict]:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": "Agent " + key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:  # noqa: S310 (https URL checked in Feed.__init__)
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, {}


class Feed:
    def __init__(self, url: str | None = None, key: str | None = None, transport=None):
        self.url = url or os.environ.get("KL_ACTIVITY_URL", "")
        self.key = key or os.environ.get("KL_AGENT_KEY", "")
        if not self.url.startswith("https://") and transport is None:
            raise FeedError("KL_ACTIVITY_URL must be the https address of the activity function")
        if not KEY_OK.match(self.key):
            raise FeedError("KL_AGENT_KEY missing or not an agent key (kla_…)")
        self.t = transport or http_transport

    def _call(self, body: dict) -> dict:
        status, data = self.t(self.url, self.key, body)
        if status == 409:
            return {"conflict": True}
        if status != 200:
            raise FeedError(f"activity feed said {status} to {body.get('action')}")
        return data


def ref_of(manifest: dict, item: dict) -> str:
    ref = f"social:{manifest.get('start', '')}:{item['id']}"
    if not REF_OK.match(ref):
        raise FeedError(f"bad ref {ref!r}")
    return ref


def ready(item: dict) -> bool:
    return not item.get("needs") and (not item.get("check") or item["check"].get("ok", False))


KIND = {"post": "Instagram post", "reel": "Reel", "story": "Story", "carousel": "Carousel"}


def title_of(item: dict) -> str:
    """Owner words, not ISO: "Reel · Sat 20 Dec, 11:00 AM"."""
    kind = KIND.get(item.get("kind", ""), "Post")
    try:
        d = dt.date.fromisoformat(item["date"])
        h, mn = (int(x) for x in item["time"].split(":"))
        return f"{kind} · {d:%a} {d.day} {d:%b}, {h % 12 or 12}:{mn:02d} {'AM' if h < 12 else 'PM'}"
    except (KeyError, ValueError, AttributeError):
        return kind


def shown(item: dict) -> tuple[str, str]:
    """Exactly what the owner sees on the card."""
    return title_of(item)[:140], (item.get("caption") or "")[:900]


def fingerprint(item: dict) -> str:
    return hashlib.sha256("\n".join(shown(item)).encode()).hexdigest()


def ask(feed: Feed, manifest: dict) -> int:
    """One "OK?" card per ready draft (same draft again = same card). Returns how many cards were sent."""
    n = 0
    for it in manifest["items"]:
        if not ready(it) or it.get("status") in ("skipped", "posted") or it.get("media_id"):
            continue
        title, body = shown(it)
        r = feed._call({"action": "ask", "ref": ref_of(manifest, it), "title": title, "body": body})
        if not r.get("again"):
            it["asked"] = fingerprint(it)  # an OK only covers this exact text; a later edit needs a new card
        it["status"] = "held"  # in feed mode only the owner's tap can approve
        n += 1
    return n


def sync(feed: Feed, manifest: dict) -> dict:
    """Set every item's status from the owner's taps: OK → approved, No → skipped, no tap yet → held."""
    items = manifest["items"]
    refs = {ref_of(manifest, it): it for it in items}
    got: dict = {}
    keys = list(refs)
    for i in range(0, len(keys), 100):
        got.update(feed._call({"action": "status", "refs": keys[i:i + 100]}).get("statuses", {}))
    for ref, it in refs.items():
        s = got.get(ref)
        if it.get("media_id"):
            continue  # already posted earlier
        if s in ("approved", "posted") and ready(it) and it.get("asked") == fingerprint(it):
            it["status"] = "approved"
        elif s == "rejected":
            it["status"] = "skipped"
        elif it.get("status") != "needs_change":
            it["status"] = "held"
    return got


def done(feed: Feed, manifest: dict, item: dict, ok: bool, result: str = "") -> bool:
    r = feed._call({"action": "done", "ref": ref_of(manifest, item), "ok": ok, "result": result[:300]})
    return not r.get("conflict")
