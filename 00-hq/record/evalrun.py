#!/usr/bin/env python3
"""Runs the record's question set on free models (record-eval.yml): one model picks, a model of another family checks.
Prints every answer, then: right, wrong (answered but not with the expected thing: a wrong answer or cause), missed
(said 'Not in the record' though the record holds it) and no result (no model answered: an outage is never counted as
right). Fails (exit 1) below PASS right of a set or with any wrong answer. Usage: evalrun.py tune|unseen|all"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

import pick

HERE = os.path.dirname(os.path.abspath(__file__))
GM = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
MODELS = [  # (family, key, url, model): the picker is the first that answers; the checker the first of another family
    ("google", "GEMINI_API_KEY", GM, "gemini-3.8-flash"),
    ("google", "GEMINI_API_KEY", GM, "gemini-3.6-flash"),
    ("openai-oss", "GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-120b"),
    ("zhipu", "ZAI_API_KEY", "https://api.z.ai/api/paas/v4/chat/completions", "glm-4.7-flash"),
]  # llama-4-scout left out: Groq answered 404 for it on every call (run 52954390296)
PASS = 18
CALLS = {"ok": 0, "failed": 0}


def post(key, url, model, messages):
    body = {"model": model, "messages": messages, "temperature": 0, "max_tokens": 800}
    if "z.ai" in url:
        body["thinking"] = {"type": "disabled"}  # with thinking on it spends the answer on it
    if "generativelanguage" in url:
        body["reasoning_effort"] = "low"  # Gemini thinks inside max_tokens; a 300 limit left the pick empty
    hdr = {"Authorization": f"Bearer {os.environ[key]}", "Content-Type": "application/json", "User-Agent": "kalpa-record-eval"}  # Groq refuses urllib's own name (403)
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), hdr), timeout=60) as r:
                return json.load(r)["choices"][0]["message"]["content"] or ""
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 2:
                raise
            time.sleep(20)  # a free per-minute limit: wait once


def call(messages, not_family=None):
    for fam, key, url, model in MODELS:
        if fam == not_family or not os.environ.get(key):
            continue
        try:
            text = post(key, url, model, messages)
            CALLS["ok"] += 1
            return text, f"{fam}:{model}"
        except Exception as e:  # noqa: BLE001  the next family
            CALLS["failed"] += 1
            print(f"  {model}: {type(e).__name__} {getattr(e, 'code', '')}", file=sys.stderr)
    return None, None


LAST = {}


def ask(messages):
    text, fam = call(messages)
    LAST["pick"] = (text or "")[:160].replace("\n", " ")
    return text, fam


def check(messages, picker):
    return call(messages, not_family=(picker or ":").split(":")[0])


def main(which):
    qs = json.load(open(os.path.join(HERE, "questions.json"), encoding="utf-8"))
    idx = json.load(open(os.path.join(HERE, "index.json"), encoding="utf-8"))
    sets, failed = (["tune", "unseen"] if which == "all" else [which]), False
    for s in sets:
        n = score(qs[s], idx)
        print(f"SUMMARY {s}: right {n['right']} of {len(qs[s])}, wrong {n['wrong']}, missed {n['missed']}, "
              f"no result {n['no result']}; model calls {CALLS}; pass needs {PASS} right and none wrong")
        failed |= n["right"] < PASS or n["wrong"] > 0
    return 1 if failed else 0


def score(questions, idx, ask_=None, check_=None, pause=6):
    n = {"right": 0, "wrong": 0, "missed": 0, "no result": 0}
    for item in questions:
        ans, how, state = pick.reply(item["q"], idx, ask_ or ask, check_ or check)
        none = ans.startswith("Not in the record")
        if state in ("no_model", "unconfirmed"):
            tag = "NO RESULT"  # an outage of the picker or of every second-family checker: neither right nor wrong
        elif item["expect"] == "none":
            tag = "RIGHT" if none else "WRONG"
        else:
            tag = "RIGHT" if item["expect"].lower() in ans.lower() else "MISSED" if none else "WRONG"
        n[{"NO RESULT": "no result"}.get(tag, tag.lower())] += 1
        print(f"[{tag}] {item['q']}\n  -> {ans[:400]}\n  ({how}; picker said: {LAST.get('pick')})", flush=True)
        time.sleep(pause)  # stay under the free per-minute limits
    return n


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "tune"))
