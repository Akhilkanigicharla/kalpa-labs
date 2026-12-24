#!/usr/bin/env python3
"""One tiny call to named brain models, to prove a key works (24 Dec 2026: Z.ai key added; Cloudflare token switched).
Prints name, HTTP status, the model id the host says it ran, and tokens. Never prints a key or the request.

  python3 00-hq/brain/probe_models.py glm-zai glm-cf
"""
import json, os, sys, urllib.error, urllib.request

CFG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")))["llm"]["models"]


def probe(name, env=os.environ, post=None):
    m = CFG[name]
    key = env.get(m["key"], "")
    if not key:
        return f"{name}: no {m['key']} set, skipped"
    url = m["url"].replace("{CLOUDFLARE_ACCOUNT_ID}", env.get("CLOUDFLARE_ACCOUNT_ID", ""))
    body = json.dumps({"model": m["model"], "max_tokens": 20, "temperature": 0,
                       "messages": [{"role": "user", "content": "Reply with the single word OK."}], **m.get("extra", {})}).encode()
    req = urllib.request.Request(url, data=body, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                                          "User-Agent": "kalpa-brain-probe"})
    try:
        with (post or urllib.request.urlopen)(req, timeout=60) as r:
            d = json.load(r)
            u = d.get("usage") or {}
            text = ((d.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
            return (f"{name}: HTTP {r.status}, ran {d.get('model', '?')} (asked {m['model']}), "
                    f"tokens {u.get('prompt_tokens', '?')}+{u.get('completion_tokens', '?')}, reply {text.strip()[:20]!r}")
    except urllib.error.HTTPError as e:
        return f"{name}: HTTP {e.code} {(e.read() or b'')[:160].decode('utf-8', 'replace')!r}"
    except Exception as e:  # never print the key: only the error type and its first words
        return f"{name}: {type(e).__name__} {str(e)[:80]}"


if __name__ == "__main__":
    for n in sys.argv[1:]:
        print(probe(n))
