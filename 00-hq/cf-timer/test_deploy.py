#!/usr/bin/env python3
"""Offline tests for deploy.py (fake API). Run: python3 00-hq/cf-timer/test_deploy.py"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deploy as D

n = 0
def check(c, name):
    global n
    assert c, name
    n += 1

cfg = D.config()
check(cfg["name"] == "kalpa-cf-timer" and cfg["main"] == "worker.js", "name and main from wrangler.toml")
check("lib.js" in cfg["modules"] and "worker.js" in cfg["modules"] and "test.mjs" not in cfg["modules"], "uploads lib.js + worker.js only")
check("*/5 * * * *" in cfg["crons"] and "20,50 * * * *" in cfg["crons"], "crons from wrangler.toml")
body, ctype = D.multipart(cfg)
check(ctype.startswith("multipart/form-data; boundary=") and b'"main_module": "worker.js"' in body and b'name="lib.js"' in body, "multipart body")

calls = []
def fake(ok=True, fail_at=None):
    def f(method, path, token, body=None, ctype="application/json"):
        calls.append((method, path))
        good = ok and not (fail_at and path.endswith(fail_at))
        return (200 if good else 403), {"success": good, "errors": [] if good else [{"code": 10000, "message": "Authentication error"}]}
    return f

env = {"CLOUDFLARE_API_TOKEN": "t", "CLOUDFLARE_ACCOUNT_ID": "a", "CF_GH_TOKEN": "g"}
check(D.main([], env, fake()) == 0, "full deploy ok")
check([c[1].rsplit("/", 1)[-1] for c in calls] == ["kalpa-cf-timer", "schedules", "secrets"], "upload, crons, secret in order")
check(all(c[0] == "PUT" and c[1].startswith("/accounts/a/workers/scripts/kalpa-cf-timer") for c in calls), "all PUT on the account's script")
calls.clear()
check(D.main([], {"CLOUDFLARE_API_TOKEN": "t", "CLOUDFLARE_ACCOUNT_ID": "a"}, fake()) == 0 and len(calls) == 2, "no CF_GH_TOKEN: no secret call")
calls.clear()
check(D.main([], env, fake(fail_at="kalpa-cf-timer")) == 1 and len(calls) == 1, "upload refused: stop")
check(D.main([], {}, fake()) == 1, "missing secrets: exit 1")
check(D.main(["--dry-run"], {}, fake()) == 0, "dry run needs no secrets")
print(f"PASS cf-timer deploy: {n} checks")
