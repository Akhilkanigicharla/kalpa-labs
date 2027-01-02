#!/usr/bin/env python3
"""The brain's answer from the shared work record (31 Dec 2026; fixed after Antigravity's review of PR 423).

One question gives one answer: a free model picks ids from the record (pick.py), code prints them, and a model of
another FAMILY answers yes or no. The models are asked one after another in the ask route's order, never raced, so the
same question meets the same picker. With no second family the answer says "not confirmed". The footer names the
models that really picked and checked; when the record could not be read or no model answered, the caller says so
instead of "not in the record"."""
import json
import os
import sys
import time

try:
    import pick
except ImportError:  # running from the repo: the record's code sits in 00-hq/record
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "record"))
    import pick

KEEP = 600  # seconds an index read from GitHub is reused (it changes when an entry merges)
WHY_NOT = {"unreadable": "I couldn't read the work record just now",
           "no_model": "No free model could search the work record just now",
           "none": "Not in the work record", "refused": "Not in the work record", "exact": "Not in the work record"}


def index(b, now=None):
    """The record's index.json through GitHub, kept KEEP seconds on the brain object. None when it can't be read."""
    now = now or time.time()
    got = getattr(b, "_record_index", None)
    if got and now - got[0] < KEEP:
        return got[1]
    try:
        idx = json.loads(b.gh.file("00-hq/record/index.json"))
    except Exception:  # noqa: BLE001  GitHub down, no index yet, bad JSON
        return None
    b._record_index = (now, idx)
    return idx


def model_ask(b, msgs, avoid=None):
    """(text, "family:model") from the first ready model on the ask route, in order (no race); avoid: a family."""
    order = [m["id"] for m in b.models.chain("ask")]
    text, name = b.models.ask(msgs, max_tokens=800, job="ask", quick=True, avoid=avoid, only=order)
    return (text, f"{b.models.family(name) or name}:{name}") if name else (None, None)


def answer(b, question):
    """(text with its footer, None) when the record answers; (None, the reason to show) when it doesn't."""
    idx = index(b)
    if idx is None:
        b.st.log("record", how="index not readable")
        return None, WHY_NOT["unreadable"]
    out, how, state = pick.reply(question, idx, lambda m: model_ask(b, m),
                                 lambda m, fam: model_ask(b, m, avoid=(fam or ":").split(":")[0]))
    if state == "no_model":  # every free model out: a list question or an exact match still answers, by code
        out, how2, state = pick.reply(question, idx)
        how = f"no free model answered; {how2}"
        state = "answered" if state in ("exact", "answered") else "no_model"
    b.st.log("record", how=how)
    if state in ("answered", "unconfirmed"):
        return out + f"\n(From the work record: {how}. The words are printed by code from the record.)", None
    return None, WHY_NOT.get(state, "Not in the work record")
