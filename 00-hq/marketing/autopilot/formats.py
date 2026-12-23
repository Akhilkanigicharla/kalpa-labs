#!/usr/bin/env python3
"""Per-platform formatting for the one-tap poster (A529, 22 Dec 2026).

One approved post goes to several brand channels. Each channel has its own limits (checked 22 Dec 2026 on the platforms'
own docs; sources in research/one-click-poster-2026-12-22.md):
- Telegram 4,096 (we keep 4,000), Facebook / Instagram caption 2,200 with at most 30 hashtags (we keep 2,000),
- Threads 500 characters and at most 5 links, Mastodon 500 (mastodon.social default), Discord 2,000,
- Bluesky 300 graphemes and 3,000 bytes.

fit() never writes new words. It only drops whole lines (or whole sentences of the last line) from the end, keeps the
first line (the hook) and keeps the post's link, so Akhil's approval of the full post still covers the short version.
The short versions are shown on his approval card too. When a post can't be cut cleanly, fit() returns None and that
channel is left out of the post instead of sending a broken one. Standard library only.
"""
from __future__ import annotations

import re
import unicodedata

# Extra rules beyond channels.json "max" (characters). Anything not listed has no extra rule.
RULES = {
    "bluesky": {"graphemes": 300, "bytes": 3000},
    "threads": {"links": 5},
    "instagram": {"hashtags": 30},
    "facebook": {},
    "telegram": {},
    "mastodon": {},
    "discord": {},
}
URL = re.compile(r"https?://[^\s<>\"]+")
HASHTAG = re.compile(r"(?<![\w&])#\w+")
SENTENCE = re.compile(r"(?<=[.!?।])\s+")


def graphemes(text: str) -> int:
    """Upper bound of user-visible characters: every code point except combining marks (Telugu/Hindi vowel signs,
    accents) and joiners. Real grapheme clusters are never more than this, so a post under it is under Bluesky's limit."""
    return sum(1 for ch in text if not unicodedata.category(ch).startswith("M") and ch not in "\u200c\u200d\ufe0f")


def size_ok(channel: str, text: str, limit: int) -> bool:
    r = RULES.get(channel, {})
    if len(text) > limit:
        return False
    if "graphemes" in r and graphemes(text) > r["graphemes"]:
        return False
    if "bytes" in r and len(text.encode("utf-8")) > r["bytes"]:
        return False
    return True


def problems(channel: str, text: str, limit: int) -> list[str]:
    """Why this text can't go to this channel as it is. Empty list = it fits."""
    out = []
    if not size_ok(channel, text, limit):
        out.append(f"too long for {channel}")
    r = RULES.get(channel, {})
    if "links" in r and len(URL.findall(text)) > r["links"]:
        out.append(f"{channel} takes at most {r['links']} links")
    if "hashtags" in r and len(HASHTAG.findall(text)) > r["hashtags"]:
        out.append(f"{channel} takes at most {r['hashtags']} hashtags")
    return out


def _with_link(body: str, link: str | None) -> str:
    return f"{body}\n{link}" if link else body


def fit(channel: str, text: str, limit: int, link: str | None = None) -> str | None:
    """The text this channel gets: unchanged when it fits, else a cut ending on whole lines/sentences with the link kept.
    None when even the hook plus the link don't fit, or when a rule can't be met by cutting (Threads' link cap)."""
    text = (text or "").strip()
    if not text:
        return None
    if not problems(channel, text, limit):
        return text
    r = RULES.get(channel, {})
    if "links" in r and len(URL.findall(text)) > r["links"]:
        return None  # dropping links would change what the post points to; leave this channel out
    body = text
    if link and link in body:
        body = "\n".join(ln for ln in body.replace(link, "").splitlines()).strip()
        body = re.sub(r"[ \t]+\n", "\n", body)
        body = re.sub(r"\n{3,}", "\n\n", body).strip()
    lines = [ln.rstrip() for ln in body.splitlines()]
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        return None
    kept: list[str] = []
    for ln in lines:
        trial = "\n".join(kept + [ln]).strip()
        if size_ok(channel, _with_link(trial, link), limit):
            kept.append(ln)
            continue
        # the line doesn't fit whole: keep as many of its whole sentences as fit, then stop
        part = ""
        for s in SENTENCE.split(ln.strip()):
            t = (part + " " + s).strip()
            if size_ok(channel, _with_link("\n".join(kept + [t]).strip(), link), limit):
                part = t
            else:
                break
        if part and part != ln.strip():
            kept.append(part)
        break
    if not kept:
        return None  # not even the hook fits
    out = _with_link("\n".join(kept).strip(), link)
    if "hashtags" in r:
        tags = HASHTAG.findall(out)
        for tag in tags[r["hashtags"]:]:
            out = out[::-1].replace(tag[::-1], "", 1)[::-1].rstrip()
    return out if not problems(channel, out, limit) else None
