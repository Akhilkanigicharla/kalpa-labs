#!/usr/bin/env python3
"""Tests for worlds_health.py (no network). Run: python3 00-hq/tools/test_worlds_health.py"""
import json, os, sys, tempfile
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import worlds_health as wh

NOW = datetime(2026, 12, 18, 3, 0, tzinfo=timezone.utc)
iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")
passed = 0


def check(cond, name):
    global passed
    assert cond, name
    passed += 1


def run(concl, hours, event="schedule"):
    return {"conclusion": concl, "status": "completed", "created_at": iso(NOW - timedelta(hours=hours)), "event": event}


# url
pages = {"https://a/": (200, "<h1>Kalpa Labs</h1>"), "https://b/": (502, ""), "https://c/": (0, "URLError"), "https://d/": (200, "hello")}
get = lambda url, headers=None, timeout=25: pages[url]
check(wh.check_url({"url": "https://a/", "want": "Kalpa"}, get) is None, "page with wanted text is healthy")
check(wh.check_url({"url": "https://b/"}, get) == "HTTP 502", "HTTP error is named")
check("not reachable" in wh.check_url({"url": "https://c/"}, get), "connect failure is named")
check("looks wrong" in wh.check_url({"url": "https://d/", "want": "Kalpa"}, get), "missing text is caught")

# workflow
c = {"max_hours": 6}
check(wh.check_workflow(c, [run("success", 1)], NOW) is None, "fresh green run is healthy")
check(wh.check_workflow(c, [run("failure", 1), run("success", 2)], NOW) is None, "one failure after a fresh green is fine")
out = wh.check_workflow(c, [run("failure", 1), run("success", 9)], NOW)
check("9 h ago" in out and "failed" in out, "stale green + newest failed")
check(wh.check_workflow(c, [], NOW) == "has not run yet", "never ran")
check(wh.check_workflow(c, [run("failure", 1)], NOW) == "no green run found", "only failures")
check(wh.check_workflow({"max_hours": 3}, [run("success", 0.5)], NOW) is None, "minutes are fine")

# timer = runs started by workflow_dispatch
check(wh.check_timer({"max_hours": 2}, [run("success", 0.3, "workflow_dispatch")], NOW) is None, "timer started a run recently")
check("last start 5 h ago" == wh.check_timer({"max_hours": 2}, [run("success", 0.3), run("success", 5, "workflow_dispatch")], NOW), "timer stale")
check("has not started" in wh.check_timer({"max_hours": 2}, [run("success", 0.3)], NOW), "timer never started anything")

# provider: key never printed, status mapped
seen = {}
def pget(url, headers=None, timeout=25):
    seen["url"], seen["h"] = url, headers
    return pages_p[url.split("/")[2]]
pages_p = {"openrouter.ai": (200, "{}"), "api.groq.com": (401, ""), "generativelanguage.googleapis.com": (429, ""), "api.cloudflare.com": (200, "{}")}
env = {"OPENROUTER_API_KEY": "sk-x", "GROQ_API_KEY": "g", "GEMINI_API_KEY": "k", "CLOUDFLARE_API_TOKEN": "t", "CLOUDFLARE_ACCOUNT_ID": "acc"}
check(wh.check_provider({"provider": "openrouter"}, env, pget) is None, "openrouter ok")
check("key refused" in wh.check_provider({"provider": "groq"}, env, pget), "groq 401")
check("quota" in wh.check_provider({"provider": "gemini"}, env, pget), "gemini 429")
check("k" not in seen["url"].split("?")[0][-2:] and seen["h"] == {"x-goog-api-key": "k"}, "gemini key goes in a header, not the URL")
check(wh.check_provider({"provider": "cloudflare"}, env, pget) is None and "/accounts/acc/" in seen["url"], "cloudflare uses the account id")
cf = []
def cfget(url, headers=None, timeout=25):
    cf.append(url)
    return (200, "{}") if "/user/" in url else (401, "")
check(wh.check_provider({"provider": "cloudflare"}, env, cfget) is None and len(cf) == 2, "cloudflare user token verifies under /user")
check(wh.check_provider({"provider": "cloudflare"}, {"CLOUDFLARE_API_TOKEN": "t"}, cfget) is None, "cloudflare without account id still checks /user")
check(wh.check_provider({"provider": "groq"}, {}, pget) == "key not set for this check", "missing key")

# extra
check(wh.check_extra({"key": "gold"}, {"gold": {"ok": True}}) is None, "extra ok")
check(wh.check_extra({"key": "gold"}, {"gold": {"ok": False, "detail": "MT5 stopped"}}) == "MT5 stopped", "extra detail")
check(wh.check_extra({"key": "gold"}, {}) == "no result handed in", "extra missing")

# gold bot lines from the read-only SSH
check(wh.gold_from_ssh("active\n1000\n2200\n") == {"ok": True, "detail": "running, last log 20 min ago"}, "gold running")
check("inactive" in wh.gold_from_ssh("inactive\n1000\n2000\n")["detail"], "gold service stopped")
check("5 h old" in wh.gold_from_ssh(f"active\n1000\n{1000 + 5 * 3600}\n")["detail"], "gold EA silent")
check(wh.gold_from_ssh("")["detail"] == "server not reachable over SSH", "gold no SSH")
check("unknown" in wh.gold_from_ssh("\n0\n5000\n")["detail"], "gold empty service line")

# worlds roll-up
cfg = {"worlds": [
    {"id": "hq", "name": "HQ website", "checks": [{"type": "url", "label": "home", "url": "https://a/", "want": "Kalpa", "level": "down"}]},
    {"id": "b3", "name": "Exam kits", "checks": [{"type": "url", "label": "shop", "url": "https://a/", "level": "down"},
                                                 {"type": "url", "label": "pay", "url": "https://b/", "level": "warn"}]},
    {"id": "b7", "name": "Trading Lab", "checks": [{"type": "extra", "label": "gold bot", "key": "gold", "level": "down"},
                                                   {"type": "url", "label": "x", "url": "https://b/", "level": "warn"}]},
    {"id": "base", "name": "Backbone", "checks": [{"type": "url", "label": "n8n", "url": "https://c/", "level": "info"},
                                                  {"type": "workflow", "label": "backup", "file": "boom.yml", "max_hours": 30},
                                                  {"type": "nope", "label": "odd"}]},
]}
def runs_for(f):
    raise RuntimeError("GitHub API HTTP 502")
res = wh.run_checks(cfg, NOW, {}, {"gold": {"ok": False, "detail": "MT5 stopped"}}, runs_for, get)
st = {r["id"]: r["status"] for r in res}
check(st == {"hq": "ok", "b3": "warn", "b7": "down", "base": "warn"}, f"roll-up {st}")
check(any("crashed" in t for _, t in res[3]["problems"]), "a crashing check is reported, not fatal")

# alerts: first run tells every bad world, nothing for OK ones
tell, state = wh.alerts({}, res, NOW)
check({r["id"] for _, r in tell} == {"b3", "b7", "base"}, "first run tells bad worlds")
# same state an hour later: silent
tell2, state2 = wh.alerts(state, res, NOW + timedelta(hours=1))
check(tell2 == [], "no change, no message")
# 12 h later: reminder for still-bad worlds
tell3, state3 = wh.alerts(state2, res, NOW + timedelta(hours=12, minutes=5))
check({r["id"] for _, r in tell3} == {"b3", "b7", "base"}, "12 h reminder")
# b7 recovers: a "working again" line, once
fixed = [dict(r, status="ok", problems=[]) if r["id"] == "b7" else r for r in res]
tell4, state4 = wh.alerts(state3, fixed, NOW + timedelta(hours=13))
check([(k, r["id"]) for k, r in tell4] == [("back", "b7")], "recovery told once")
tell5, _ = wh.alerts(state4, fixed, NOW + timedelta(hours=14))
check(tell5 == [], "recovery not repeated")
check(state4["b7"]["since"] == (NOW + timedelta(hours=13)).isoformat(), "since moves on change")

# messages
msg = wh.format_alert(tell, NOW)
check("❌ Trading Lab: gold bot: MT5 stopped" in msg and "every morning at 8:30" in msg, "alert text")
check("n8n" not in [l for l in msg.splitlines() if "Backbone" in l][0], "info problems hidden when real ones exist")
daily = wh.format_daily(res, NOW)
check(daily.splitlines()[1] == "✅ 1 OK · ⚠️ 2 warning · ❌ 1 down", "daily count line")
check(daily.index("❌ Trading Lab") < daily.index("⚠️ Exam kits") < daily.index("✅ HQ website"), "worst first")
check("Claude usage" in daily and "08:30 AM IST" in daily, "daily footer and IST time")
check(len(wh.format_daily(res * 200, NOW)) <= 3900, "fits one Telegram message")

# private chat guard + main() dry run end to end (no network: config with an extra check only)
check(wh.private_chat("1905524851") and not wh.private_chat("-100123") and not wh.private_chat(""), "private chat only")
d = tempfile.mkdtemp()
cfgf = os.path.join(d, "c.json")
json.dump({"worlds": [{"id": "b7", "name": "Trading Lab", "checks": [{"type": "extra", "label": "gold bot", "key": "gold", "level": "down"}]}]}, open(cfgf, "w"))
wh.CONFIG = cfgf
os.environ["WORLDS_EXTRA"] = json.dumps({"gold": {"ok": False, "detail": "MT5 stopped"}})
os.environ.pop("TELEGRAM_BOT_TOKEN", None)
sf = os.path.join(d, "state.json")
check(wh.main(["--mode", "check", "--state", sf, "--dry-run"]) == 0, "main check runs")
check(json.load(open(sf))["b7"]["status"] == "down", "state saved")
check(wh.main(["--mode", "daily", "--state", sf, "--dry-run", "--now", iso(NOW)]) == 0, "main daily runs")
check(json.load(open(sf))["_daily"] == "2026-12-18", "daily note remembered for the IST day")
check(json.load(open(sf))["b7"]["status"] == "down", "state keeps worlds after daily")
check(wh.main(["--mode", "auto", "--state", sf, "--dry-run", "--now", iso(NOW + timedelta(minutes=10))]) == 0, "auto at 08:40 IST = daily, already sent")
st_auto = json.load(open(sf))
check(st_auto["_daily"] == "2026-12-18" and "_daily" not in st_auto["b7"], "auto daily keeps the guard")
check(wh.main(["--mode", "weekly"]) == 2, "bad mode refused")

# the real config is valid: every check has a known type, a label and a level
real = json.load(open(os.path.join(wh.ROOT, "00-hq", "status", "health-checks.json"), encoding="utf-8"))
ids = [w["id"] for w in real["worlds"]]
check(len(ids) == len(set(ids)), "world ids unique")
for w in real["worlds"]:
    for c in w["checks"]:
        check(c["type"] in ("url", "workflow", "timer", "provider", "extra") and c.get("label") and c.get("level") in ("down", "warn", "info"), f"check ok {w['id']} {c.get('label')}")
        if c["type"] in ("workflow", "timer"):
            check(os.path.exists(os.path.join(wh.ROOT, ".github", "workflows", c["file"])), f"workflow exists {c['file']}")
        if c["type"] == "provider":
            check(c["provider"] in wh.PROVIDERS, f"provider known {c['provider']}")

print(f"worlds_health: {passed} checks passed")
