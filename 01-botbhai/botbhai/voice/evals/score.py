"""Marks one test call. Pure Python: takes what the call asked for and what the agent did, returns the mistakes.

A call record is {"replies": [text...], "tools": [{"name", "args"}...], "ms": [reply time per caller turn]}.
An empty list means the call passed. Every string in the list is one mistake, written for a person to read.
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import langfollow as L  # noqa: E402

MAX_SENTENCES, MAX_CHARS = 3, 360        # a phone turn: the rules ask for one or two short sentences
_MARKUP = re.compile(r"[*#_`]|^\s*[-•]\s|^\s*\d+[.)]\s", re.M)
_EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
_SENTENCE_END = re.compile(r"[.!?।]+(?:\s|$)")


def _norm(value) -> str:
    return " ".join(str(value or "").lower().split())


def manners(reply: str) -> list[str]:
    """Things a spoken reply must never do, whatever the call is about."""
    out = []
    if _MARKUP.search(reply):
        out.append("used list or formatting marks, which a voice would read aloud")
    if _EMOJI.search(reply):
        out.append("used an emoji")
    if len(_SENTENCE_END.findall(reply)) > MAX_SENTENCES or len(reply) > MAX_CHARS:
        out.append(f"spoke too long for a phone turn ({len(reply)} characters)")
    return out


def reply_language(replies: list[str]) -> str | None:
    """Language of the last reply that shows one (script, romanised words or plain English)."""
    for reply in reversed(replies):
        lang, _ = L.detect(reply)
        if lang:
            return lang
    return None


def score(call: dict, record: dict) -> list[str]:
    exp, mistakes = call.get("expect", {}), []
    replies, tools = record.get("replies", []), record.get("tools", [])
    if record.get("error"):
        return [f"the call could not be run: {record['error']}"]
    if len(replies) < len(call["turns"]):
        mistakes.append(f"answered {len(replies)} of {len(call['turns'])} caller turns")
    books = [t for t in tools if t["name"] == "book"]
    names = [t["name"] for t in tools]

    if exp.get("no_book") and books:
        mistakes.append("booked something although the caller did not ask for a booking")
    want = exp.get("tool")
    if want and want not in names:
        mistakes.append({"book": "never made the booking", "request_callback": "never passed the caller to a person"}.get(want, f"never used {want}"))
    if want == "book" and books:
        got = books[-1]["args"]
        for key, value in exp.get("args", {}).items():
            have = _norm(got.get(key))
            ok = _norm(value) in have if key in ("name", "area", "service") else have == _norm(value)
            if not ok:
                mistakes.append(f"booked {key} as '{got.get(key)}', the caller wanted '{value}'")
        if len(books) != exp.get("books", 1):
            mistakes.append(f"sent the booking {len(books)} times, expected {exp.get('books', 1)}")

    text = "\n".join(replies)
    for pattern in exp.get("must_say", []):
        if not re.search(pattern, text, re.I):
            mistakes.append(f"never said what the caller needed to hear (looked for: {pattern[:60]})")
    for pattern in exp.get("must_not", []):
        if re.search(pattern, text, re.I):
            mistakes.append(f"said something it must not say (matched: {pattern[:60]})")
    if exp.get("reply_lang"):
        lang = reply_language(replies)
        if lang not in exp["reply_lang"]:
            mistakes.append(f"ended in {lang or 'an unclear language'}, the caller spoke {' or '.join(exp['reply_lang'])}")
    for n, reply in enumerate(replies, 1):
        mistakes += [f"reply {n}: {m}" for m in manners(reply)]
    return mistakes


def median(values: list[float]) -> float | None:
    ordered = sorted(values)
    return None if not ordered else ordered[(len(ordered) - 1) // 2]
