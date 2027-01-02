#!/usr/bin/env python3
"""Runs the record's question set on free models (record-eval.yml): one model picks, a model of another family checks.
Prints every answer, then: right, wrong (answered but not with the expected thing: a wrong answer or cause), missed
(said 'Not in the record' though the record holds it) and no result (no model answered: an outage is never counted as
right). Fails (exit 1) below PASS right of a set or with any wrong answer. Usage: evalrun.py tune|unseen|unseen2|unseen3|all"""
import json
import re
from datetime import datetime
import os
import sys
import time
import urllib.error
import urllib.request

import pick

HERE = os.path.dirname(os.path.abspath(__file__))
GM = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
CF = "https://api.cloudflare.com/client/v4/accounts/{CLOUDFLARE_ACCOUNT_ID}/ai/v1/chat/completions"
MODELS = [  # (family, key, url, model): the picker is the first that answers; the checker the first of another family
    ("google", "GEMINI_API_KEY", GM, "gemini-3.8-flash"),
    ("google", "GEMINI_API_KEY", GM, "gemini-3.6-flash"),
    ("openai-oss", "GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-120b"),
    ("zhipu", "ZAI_API_KEY", "https://api.z.ai/api/paas/v4/chat/completions", "glm-4.7-flash"),
    # 1 Jan 2027: more free families, so a used-up limit can't decide the result (run 53112120838: 42 of 63 calls refused)
    ("zhipu", "CLOUDFLARE_API_TOKEN", CF, "@cf/zai-org/glm-4.7-flash"),
    ("openai-oss", "CLOUDFLARE_API_TOKEN", CF, "@cf/openai/gpt-oss-120b"),
    ("google", "GEMINI_API_KEY", GM, "gemini-3.5-flash-lite"),
    ("zhipu", "OPENROUTER_API_KEY", "https://openrouter.ai/api/v1/chat/completions", "z-ai/glm-5.3:free"),
    ("nvidia", "OPENROUTER_API_KEY", "https://openrouter.ai/api/v1/chat/completions", "nvidia/nemotron-3.5-lightning:free"),
]  # llama-4-scout left out: Groq answered 404 for it on every call (run 52954390296)
PASS = 18
CALLS = {"ok": 0, "failed": 0}


def post(key, url, model, messages):
    body = {"model": model, "messages": messages, "temperature": 0, "max_tokens": 800}
    if "z.ai" in url:
        body["thinking"] = {"type": "disabled"}  # with thinking on it spends the answer on it
    if "generativelanguage" in url:
        body["reasoning_effort"] = "low"  # Gemini thinks inside max_tokens; a 300 limit left the pick empty
    url = url.replace("{CLOUDFLARE_ACCOUNT_ID}", os.environ.get("CLOUDFLARE_ACCOUNT_ID", ""))
    hdr = {"Authorization": f"Bearer {os.environ[key]}", "Content-Type": "application/json", "User-Agent": "kalpa-record-eval"}  # Groq refuses urllib's own name (403)
    for attempt in (1, 2, 3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), hdr), timeout=90) as r:
                return json.load(r)["choices"][0]["message"]["content"] or ""
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == 3 or "day" in str(e.read()[:400]).lower():
                raise  # a daily limit won't clear by waiting: the next family
            time.sleep(15 * attempt)  # a per-minute limit or a busy model: wait and try again
        except TimeoutError:
            if attempt == 3:
                raise


def call(messages, not_family=None):
    for fam, key, url, model in MODELS:
        if fam == not_family or not os.environ.get(key) or ("{CLOUDFLARE" in url and not os.environ.get("CLOUDFLARE_ACCOUNT_ID")):
            continue
        try:
            text = post(key, url, model, messages)
            if not (text or "").strip():
                raise ValueError("empty reply")  # an empty reply is no answer: ask the next family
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
    LAST["picker"] = fam
    return text, fam


def check(messages, picker):
    text, fam = call(messages, not_family=(picker or ":").split(":")[0])
    LAST.setdefault("checkers", []).append(fam)
    return text, fam


# 2 Jan 2027 (coordinator): log which model answered each time; a set where small models made half the picks or more
# doesn't count (unseen3, run 53184109391: 164 of 202 calls refused, nearly every pick from glm-4.7-flash)
SMALL = ("flash-lite", "glm-4.7-flash", "lightning")
PICKS, CHECKS = {}, {}


def counts(picks):
    small = sum(v for k, v in picks.items() if any(s in k for s in SMALL))
    total = sum(picks.values())
    return total > 0 and small * 2 < total


def money(text):
    """-$743, -743 USD and $1,200.50 / 1200.50 USD are the same value (unseen3: '-743 USD' was scored wrong against '-$743')."""
    t = re.sub(r"(\d),(?=\d{3}\b)", r"\1", str(text).lower())
    t = re.sub(r"(-?)\$\s*(\d[\d.]*)", r"\1\2 usd", t)
    return re.sub(r"\s+", " ", t.replace("us$", "$"))


def has(expect, ans):
    e = money(expect)  # a figure must not match inside a longer or negative one ($743 is not -743 USD or 1743 USD)
    return re.search((r"(?<![-\d.])" if e[:1].isdigit() else "") + re.escape(e), money(ans)) is not None


def probe(post_=None):
    """One tiny call to each model before a set (2 Jan 2027, Antigravity: some free services refill only at 00:00 UTC). The set
    runs only when at least two families answer and one of them is not a small model; else it is not run, so missing answers
    are never counted as the record's own mistakes. Returns (ok, answered)."""
    answered = []
    for fam, key, url, model in MODELS:
        if not os.environ.get(key) or ("{CLOUDFLARE" in url and not os.environ.get("CLOUDFLARE_ACCOUNT_ID")):
            continue
        try:
            if ((post_ or post)(key, url, model, [{"role": "user", "content": "Reply with the word ok."}]) or "").strip():
                answered.append(f"{fam}:{model}")
        except Exception as e:  # noqa: BLE001
            print(f"  probe {model}: {type(e).__name__} {getattr(e, 'code', '')}", file=sys.stderr)
    fams = {a.split(":")[0] for a in answered}
    big = [a for a in answered if not any(x in a for x in SMALL)]
    print(f"PROBE: {len(answered)} models answered ({', '.join(answered) or 'none'})", flush=True)
    return len(fams) >= 2 and bool(big), answered


def main(which):
    ok, _ = probe()
    if not ok:
        print("NOT RUN: fewer than two model families answer, or only small models; run again after the free limits refill")
        return 2
    qs = json.load(open(os.path.join(HERE, "questions.json"), encoding="utf-8"))
    idx = json.load(open(os.path.join(HERE, "index.json"), encoding="utf-8"))
    sets, failed = (["tune", "unseen"] if which == "all" else [which]), False
    for s in sets:
        PICKS.clear(), CHECKS.clear()
        n = score(qs[s], idx, now=asked_on(qs))
        ok = counts(PICKS)
        print(f"SUMMARY {s}: right {n['right']} of {len(qs[s])}, wrong {n['wrong']}, missed {n['missed']}, "
              f"no result {n['no result']}; model calls {CALLS}; pass needs {PASS} right and none wrong")
        print(f"MODELS {s}: picks {json.dumps(PICKS, sort_keys=True)}; checks {json.dumps(CHECKS, sort_keys=True)}")
        if not ok:
            print(f"DOES NOT COUNT {s}: small models made half the picks or more; run it again when the free limits reset")
        failed |= n["right"] < PASS or n["wrong"] > 0 or not ok
    return 1 if failed else 0


def asked_on(qs):
    """The day the questions were written, 6 PM India time: "today" means that day, so a set stays right on later days."""
    d = qs.get("asked_on")
    return datetime.fromisoformat(d + "T12:30:00+00:00") if d else None


def score(questions, idx, ask_=None, check_=None, pause=6, rounds=3, now=None):
    """Each question once; a question with no result (every model out) is asked again after a pause, up to rounds."""
    n, todo = {"right": 0, "wrong": 0, "missed": 0, "no result": 0}, list(questions)
    for r in range(rounds):
        todo = _round(todo, idx, ask_, check_, pause, n, last=r == rounds - 1, now=now)
        if not todo:
            break
        print(f"  {len(todo)} questions had no result; asking them again after a pause", flush=True)
        time.sleep(pause * 10)
    return n


def _round(questions, idx, ask_, check_, pause, n, last, now=None):
    again = []
    for item in questions:
        LAST.clear()
        ans, how, state = pick.reply(item["q"], idx, ask_ or ask, check_ or check, now=now)
        if state in ("no_model", "unconfirmed") and not last:
            again.append(item)
            continue
        none = ans.startswith("Not in the record")
        if state in ("no_model", "unconfirmed"):
            tag = "NO RESULT"  # an outage of the picker or of every second-family checker: neither right nor wrong
        elif item["expect"] == "none":
            tag = "RIGHT" if none else "WRONG"
        else:
            tag = "RIGHT" if has(item["expect"], ans) else "MISSED" if none else "WRONG"
        n[{"NO RESULT": "no result"}.get(tag, tag.lower())] += 1
        p, c = LAST.get("picker") or "none", ",".join(x or "none" for x in LAST.get("checkers", [])) or "none"
        PICKS[p] = PICKS.get(p, 0) + 1
        for x in LAST.get("checkers", []):
            CHECKS[x or "none"] = CHECKS.get(x or "none", 0) + 1
        print(f"[{tag}] {item['q']}\n  -> {ans[:400]}\n  ({how}; picker {p}; checker {c}; picker said: {LAST.get('pick')})", flush=True)
        time.sleep(pause)  # stay under the free per-minute limits
    return again


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "tune"))
