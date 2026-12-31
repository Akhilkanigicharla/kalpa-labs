#!/usr/bin/env python3
"""Time each free model on one real question with the brain's real context (24 Dec 2026, Akhil: "getting very slow
response"). Prints per model: HTTP status, seconds, finish reason, tokens in/out, reasoning tokens, answer length and
whether it was still thinking. Never prints the question's context, the answer text or a key.

  sudo ... python3 time_models.py "Which pull requests were merged today?" [model ids]   (on the server, brain env loaded)
"""
import json, sys, time

import brain as B


def main(argv):
    q, ids = argv[0], argv[1:]
    b = B.build(["ask", "--dry-run"])
    system, user, _ = b.context(q)
    print(f"context: {len(system) + len(user)} characters")
    for mid in ids or b.cfg["llm"]["routes"]["ask"]:
        m = dict(b.models.models[mid])
        key = b.models.env.get(m["key"], "")
        if not key or m.get("local"):
            print(f"{mid}: skipped (no key or local)")
            continue
        url = m["url"].replace("{CLOUDFLARE_ACCOUNT_ID}", b.models.env.get("CLOUDFLARE_ACCOUNT_ID", ""))
        pay = {"model": m["model"], "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
               "temperature": 0.2, "max_tokens": 900, **m.get("extra", {})}
        if "generativelanguage" in url and m["model"].startswith("gemini"):
            pay["reasoning_effort"] = "low"
        s = time.time()
        st, body = b.models.call("POST", url, {"Authorization": f"Bearer {key}"}, body=pay, timeout=90, tries=1)
        secs = round(time.time() - s, 1)
        if st != 200 or not isinstance(body, dict):
            print(f"{mid}: HTTP {st} in {secs} s {json.dumps(body)[:120] if isinstance(body, dict) else ''}")
            continue
        ch = (body.get("choices") or [{}])[0]
        msg, u = ch.get("message") or {}, body.get("usage") or {}
        text = msg.get("content") or ""
        why = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
        print(f"{mid}: HTTP 200 in {secs} s, finish {ch.get('finish_reason')}, tokens {u.get('prompt_tokens')}+"
              f"{u.get('completion_tokens')} (reasoning {why}), answer {len(text)} chars, "
              f"think-tag {'<think>' in text}, reasoning field {len(msg.get('reasoning') or msg.get('reasoning_content') or '')} chars")


if __name__ == "__main__":
    main(sys.argv[1:])
