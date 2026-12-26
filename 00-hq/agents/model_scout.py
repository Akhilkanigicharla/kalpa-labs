#!/usr/bin/env python3
"""A529 model scout (Akhil, 22 Dec 2026: "if free model hit limits try to find other ways to find models and sources and add them").

Weekly on a free GitHub runner (model-scout.yml): lists the models each free provider offers today (OpenRouter's public list,
then Groq / Gemini / SambaNova with our keys where set), finds the ones our routes don't use yet, smoke-tests up to 3 of them
with a 10-token prompt, and writes 00-hq/agents/usage/model-scout.md. A person (or a Claude review) adds a model to ROUTES only
after reading its free terms and a benchmark: the scout never edits the routes itself. Standard library only.

    python3 00-hq/agents/model_scout.py [--no-smoke]
"""
import json, os, sys, urllib.request
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner as R  # noqa: E402

OUT = os.path.join(R.ROOT, "00-hq/agents/usage/model-scout.md")
LISTS = [  # provider, list url, key env (None = public), how to read ids, chat url
    ("OpenRouter :free", "https://openrouter.ai/api/v1/models", None, lambda d: [m["id"] for m in d.get("data", []) if m["id"].endswith(":free")], R.OR_URL, R.OR),
    ("Groq", "https://api.groq.com/openai/v1/models", R.GQ, lambda d: [m["id"] for m in d.get("data", []) if m.get("active", True)], R.GQ_URL, R.GQ),
    ("Gemini API", "https://generativelanguage.googleapis.com/v1beta/openai/models", R.GM, lambda d: [m["id"].split("/")[-1] for m in d.get("data", [])], R.GM_URL, R.GM),
    ("SambaNova", "https://api.sambanova.ai/v1/models", R.SN, lambda d: [m["id"] for m in d.get("data", [])], R.SN_URL, R.SN),
    ("Z.ai", "https://api.z.ai/api/paas/v4/models", R.ZAI, lambda d: [m["id"] for m in d.get("data", [])], R.ZAI_URL, R.ZAI),
]
SKIP = ("embed", "whisper", "tts", "guard", "image", "vision-preview", "orpheus", "audio", "imagen", "veo", "aqa", "toolcall")


def known():
    ids = {m[2] for route in R.ROUTES.values() for m in route} | {j[2] for j in R.JUDGES}
    return ids | {i.split("/")[-1] for i in ids}


def get(url, key_env, env):
    hdr = {"User-Agent": "kalpa-model-scout"}
    if key_env:
        if not env.get(key_env):
            return None
        hdr["Authorization"] = f"Bearer {env[key_env]}"
    req = urllib.request.Request(url, headers=hdr)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def smoke(url, key_env, model, env, post=R.http_post):
    try:
        body = post(url, {"Authorization": f"Bearer {env[key_env]}", "Content-Type": "application/json"},
                    {"model": model, "messages": [{"role": "user", "content": "Reply with the word ok."}], "max_tokens": 10})
        return "answers" if (body.get("choices") or [{}])[0].get("message", {}).get("content") else "empty answer"
    except Exception as e:
        return f"fails ({getattr(e, 'code', type(e).__name__)})"


def scout(env, fetch=get, post=R.http_post, smoke_max=3):
    have, rows, tested = known(), [], 0
    for name, url, key_env, ids_of, chat, chat_key in LISTS:
        try:
            data = fetch(url, key_env, env)
        except Exception as e:
            rows.append((name, "-", f"list failed ({getattr(e, 'code', type(e).__name__)})")); continue
        if data is None:
            rows.append((name, "-", "no key set (skipped)")); continue
        new = sorted(i for i in ids_of(data) if i not in have and i.split("/")[-1] not in have and not any(s in i.lower() for s in SKIP))
        for m in new:
            state = "new, not tested"
            if tested < smoke_max and env.get(chat_key):
                state, tested = "new, " + smoke(chat, chat_key, m, env, post), tested + 1
            rows.append((name, m, state))
        if not new:
            rows.append((name, "-", "nothing new"))
    return rows


def main(argv):
    env = dict(os.environ)
    rows = scout(env, smoke_max=0 if "--no-smoke" in argv else 3)
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    md = [f"# Model scout, {day} (A529, weekly)", "", "New = offered free today and not in any route yet. Add one to `ROUTES` in",
          "`runner.py` only after reading its free terms (no card) and one benchmark from two sources.", "",
          "| Provider | Model | State |", "|---|---|---|"] + [f"| {p} | `{m}` | {s} |" for p, m, s in rows]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
