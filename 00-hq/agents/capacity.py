#!/usr/bin/env python3
"""What our free models can really do right now: one tiny call to every model the agents use, with the provider's own numbers
(25 Dec 2026). Prints a table; never prints a key, an account id or a request. Used by model-capacity.yml, by hand or when these
files change. Costs one request per model.

  python3 00-hq/agents/capacity.py [--json out.json]
"""
import json, os, sys, time, urllib.error, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quota_clock, quota_share, runner  # noqa: E401,E402

HEADERS = ("x-ratelimit-limit-requests", "x-ratelimit-remaining-requests", "x-ratelimit-reset-requests", "x-ratelimit-limit-tokens",
           "x-ratelimit-remaining-tokens", "x-ratelimit-reset-tokens", "retry-after")
ASK = [{"role": "user", "content": "Reply with the single word OK."}]


def models():
    """Every (key, url, model) in the routes and among the judges, once each, the local fallback left out."""
    seen = {}
    for entry in [e for r in runner.ROUTES.values() for e in r] + list(runner.JUDGES):
        if entry[0] != "KL_LOCAL_URL":
            seen.setdefault((entry[0], entry[2]), tuple(entry[:3]))
    return sorted(seen.values())


def probe(entry, env, opener=urllib.request.urlopen):
    key, url, model = entry
    row = {"provider": key.split("_")[0].lower(), "model": model}
    if not env.get(key):
        return {**row, "status": "no key"}
    url = url.replace("{CLOUDFLARE_ACCOUNT_ID}", env.get("CLOUDFLARE_ACCOUNT_ID", ""))
    req = urllib.request.Request(url, data=json.dumps({"model": model, "messages": ASK, "max_tokens": 200, "temperature": 0}).encode(),
                                 headers={"Authorization": f"Bearer {env[key]}", "Content-Type": "application/json", "User-Agent": "kalpa-capacity"})
    t = time.time()
    try:
        with opener(req, timeout=60) as r:
            json.load(r)
            row.update(status=r.status, limits={h: r.headers.get(h) for h in HEADERS if r.headers.get(h)})
    except urllib.error.HTTPError as e:
        row.update(status=e.code, limits={h: e.headers.get(h) for h in HEADERS if e.headers and e.headers.get(h)}, why=quota_clock.why(quota_share.err_text(e)))
    except Exception as e:  # a slow or closed host is an answer too
        row.update(status=type(e).__name__, why=quota_clock.why(str(e)))
    return {**row, "seconds": round(time.time() - t, 1)}


def openrouter_day(env, opener=urllib.request.urlopen):
    """OpenRouter's own count of today's free calls (GET /api/v1/key); no key or label is kept."""
    if not env.get(runner.OR):
        return {}
    req = urllib.request.Request("https://openrouter.ai/api/v1/key", headers={"Authorization": f"Bearer {env[runner.OR]}"})
    try:
        with opener(req, timeout=30) as r:
            d = json.load(r).get("data") or {}
        return {k: v for k, v in d.items() if k in ("is_free_tier", "free_model_daily_requests", "rate_limit", "usage_daily")}
    except Exception as e:
        return {"error": type(e).__name__}


def table(rows):
    out = ["| Provider | Model | Answer | Seconds | Its own numbers or reason |", "|---|---|---|---|---|"]
    for r in rows:
        note = r.get("why") or ", ".join(f"{k.replace('x-ratelimit-', '')} {v}" for k, v in (r.get("limits") or {}).items())
        out.append(f"| {r['provider']} | {r['model']} | {r['status']} | {r.get('seconds', '')} | {note.replace('|', '/')} |")
    return "\n".join(out)


def main(argv):
    rows = []
    for e in models():
        rows.append(probe(e, os.environ))
        time.sleep(2)
    ok = sum(r["status"] == 200 for r in rows)
    text = f"{ok} of {len(rows)} free models answered at {quota_clock.stamp(quota_clock.utcnow())}\n\n{table(rows)}\n\nOpenRouter today: {json.dumps(openrouter_day(os.environ))}"
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(text + "\n")
    if "--json" in argv:
        with open(argv[argv.index("--json") + 1], "w", encoding="utf-8") as f:
            json.dump(rows, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
