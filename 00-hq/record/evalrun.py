#!/usr/bin/env python3
"""Runs the record's question set on free models (record-eval.yml): one model picks, a model of another family checks.
Prints every answer, then: right, wrong (answered but not with the expected thing: a wrong answer or cause), missed
(said 'Not in the record' though the record holds it). Usage: evalrun.py tune|unseen|all"""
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
    ("meta", "GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions", "meta-llama/llama-4-scout-17b-16e-instruct"),
]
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
    sets = ["tune", "unseen"] if which == "all" else [which]
    for s in sets:
        right = wrong = missed = 0
        for item in qs[s]:
            ans, how = pick.reply(item["q"], idx, ask, check)
            none = ans.startswith("Not in the record")
            if item["expect"] == "none":
                ok = none
                wrong += not none
            else:
                ok = item["expect"].lower() in ans.lower()
                missed += none
                wrong += (not ok and not none)
            right += ok
            print(f"[{'RIGHT' if ok else 'MISSED' if none else 'WRONG'}] {item['q']}\n  -> {ans[:400]}\n  ({how}; picker said: {LAST.get('pick')})", flush=True)
            time.sleep(6)  # stay under the free per-minute limits
        print(f"SUMMARY {s}: right {right} of {len(qs[s])}, wrong {wrong}, missed {missed}; model calls {CALLS}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "tune")
