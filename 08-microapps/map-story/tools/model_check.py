"""Before a self test: do the free models answer today? (2 Jan 2027: three test runs in a row found Groq's and then
Cloudflare's free day used up, and each spent part of the day before it failed.) One tiny request to each writing model
(max 16 tokens); prints each model's HTTP status and exits 1 when no writer answers, so no draft is started on a spent day.
Made-up text only; no brief is sent. Usage: python3 model_check.py
"""
import json
import os
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "service"))
import worker  # noqa: E402


def probe(key, url, model, env, open_url=urllib.request.urlopen):
    if not env.get(key):
        return "no key"
    if "{CLOUDFLARE_ACCOUNT_ID}" in url:
        if not env.get("CLOUDFLARE_ACCOUNT_ID"):
            return "no account id"
        url = url.replace("{CLOUDFLARE_ACCOUNT_ID}", env["CLOUDFLARE_ACCOUNT_ID"])
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": "Say ok."}], "max_tokens": 16}).encode()
    req = urllib.request.Request(url, body, {"Authorization": f"Bearer {env[key]}", "Content-Type": "application/json"})
    try:
        with open_url(req, timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return type(e).__name__


def main(env=None, open_url=urllib.request.urlopen):
    env = dict(os.environ if env is None else env)
    ok = 0
    for key, url, model in worker.WRITERS:
        st = probe(key, url, model, env, open_url)
        print(f"  free model check: {model}: {st}")
        ok += st == 200
    if not ok:
        print("No writing model answers: the free day is still used up (it resets at 00:00 UTC). No draft started.")
        return 1
    print(f"{ok} of {len(worker.WRITERS)} writing models answer.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
