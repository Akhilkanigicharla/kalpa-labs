#!/usr/bin/env python3
"""Tests for worlds_health.py (no network). Run: python3 00-hq/tools/test_worlds_health.py"""
import json, os, sys, tempfile
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import worlds_health as wh
import output_check as oc_mod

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
bot = {**run("success", 0.3, "workflow_dispatch"), "triggering_actor": {"login": "github-actions[bot]"}}
check("last start 5 h ago" == wh.check_timer({"max_hours": 2}, [bot, run("success", 5, "workflow_dispatch")], NOW),
      "GitHub's own backup start does not count as the Oracle timer")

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

# active window (IST): a daytime job does not fail at night
cw = {"active_ist": "09:30-23:30"}
check(not wh.in_window(cw, NOW) and wh.in_window(cw, NOW + timedelta(hours=1, minutes=5)) and wh.in_window({}, NOW), "IST window")
nightcfg = {"worlds": [{"id": "agents", "name": "Agent team", "checks": [dict(cw, type="workflow", label="rooms", file="x.yml", max_hours=3)]}]}
check(wh.run_checks(nightcfg, NOW, {}, {}, lambda f: [], get)[0]["status"] == "ok", "outside the window the check is skipped")
check(wh.run_checks(nightcfg, NOW + timedelta(hours=2), {}, {}, lambda f: [], get)[0]["status"] == "warn", "inside it counts")

# second Oracle server lines
ok_lines = "timer_result=success\ntimer_exit=9700\ncoder_result=success\ncoder_exit=1000\ncoder_timer=enabled\nn8n=healthy\nnow=10000\n"
o = wh.oracle_from_ssh(ok_lines)
check(all(v["ok"] for v in o.values()), f"oracle all fine {o}")
o = wh.oracle_from_ssh(ok_lines.replace("coder_exit=1000", "coder_exit=0").replace("n8n=healthy", "n8n=unhealthy").replace("timer_exit=9700", "timer_exit=5000"))
check("never finished" in o["coder"]["detail"] and not o["n8n_oracle"]["ok"] and "last ran" in o["timer_svc"]["detail"], f"oracle failures {o}")
check("failed" in wh.oracle_from_ssh(ok_lines.replace("coder_result=success", "coder_result=exit-code"))["coder"]["detail"] or
      "exit-code" in wh.oracle_from_ssh(ok_lines.replace("coder_result=success", "coder_result=exit-code"))["coder"]["detail"], "coder exit code")
check("disabled" in wh.oracle_from_ssh(ok_lines.replace("coder_timer=enabled", "coder_timer=disabled"))["coder"]["detail"], "coder timer off")
check(wh.oracle_from_ssh("")["coder"]["detail"] == "second Oracle server not reachable over SSH", "oracle no SSH")

# free backups: twice in a row, then cooldown
bk = {"type": "extra", "label": "night-shift coder", "key": "coder", "level": "warn",
      "backup": {"workflow": "coder-backup.yml", "replaces": "Build sprint", "cooldown_hours": 12}}
fail_res = [{"id": "build", "failed": [("build:night-shift coder", bk)]}]
due1, f1 = wh.plan_backups({}, fail_res, NOW)
check(due1 == [] and f1["build:night-shift coder"]["n"] == 1, "one failure: no backup yet")
due2, f2 = wh.plan_backups(f1, fail_res, NOW + timedelta(hours=1))
check([k for k, _ in due2] == ["build:night-shift coder"], "second failure in a row: backup starts")
due3, f3 = wh.plan_backups(f2, fail_res, NOW + timedelta(hours=2))
check(due3 == [] and f3["build:night-shift coder"]["n"] == 3, "cooldown: no second start an hour later")
due4, _ = wh.plan_backups(f3, fail_res, NOW + timedelta(hours=13, minutes=1))
check(len(due4) == 1, "after the cooldown it starts again")
due5, f5 = wh.plan_backups(f2, [{"id": "build", "failed": []}], NOW + timedelta(hours=2))
check(due5 == [] and f5 == {}, "a pass resets the count")
nob = dict(bk); nob.pop("backup")
check(wh.plan_backups({"build:night-shift coder": {"n": 5}}, [{"id": "build", "failed": [("build:night-shift coder", nob)]}], NOW)[0] == [], "no backup configured: nothing starts")
txt = wh.format_backups([("build:night-shift coder", bk, 204), ("x", dict(bk, label="rooms"), 403)], NOW)
check("GitHub started coder-backup.yml itself" in txt and "Build sprint" in txt and "could not start" in txt and "HTTP 403" in txt, "backup message")

# dispatch call shape (no network)
reqs = []
def fake_post(req):
    reqs.append(req); return 204
check(wh.github_dispatch("o/r", "tok", "live-rooms.yml", {"mode": "x"}, post=fake_post) == 204, "dispatch status")
rq = reqs[0]
check(rq.full_url.endswith("/repos/o/r/actions/workflows/live-rooms.yml/dispatches") and rq.get_method() == "POST"
      and json.loads(rq.data) == {"ref": "main", "inputs": {"mode": "x"}} and rq.get_header("Authorization") == "Bearer tok", "dispatch request")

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
# morning note backup: an hourly check after 09:30 IST sends it when nothing did yet today
sf2 = os.path.join(d, "state2.json")
json.dump({"_daily": "2026-12-17"}, open(sf2, "w"))
check(wh.main(["--mode", "check", "--state", sf2, "--dry-run", "--now", iso(NOW + timedelta(hours=1, minutes=5))]) == 0, "late check runs")
check(json.load(open(sf2))["_daily"] == "2026-12-18", "late check sent the missing morning note")
json.dump({"_daily": "2026-12-17"}, open(sf2, "w"))
wh.main(["--mode", "check", "--state", sf2, "--dry-run", "--now", iso(NOW - timedelta(hours=1))])
check(json.load(open(sf2))["_daily"] == "2026-12-17", "before 09:30 IST the check does not send it")
# backups end to end: same failure twice -> second run starts the backup (dry run)
json.dump({"worlds": [{"id": "build", "name": "Build team", "checks": [bk]}]}, open(cfgf, "w"))
os.environ["WORLDS_EXTRA"] = json.dumps({"coder": {"ok": False, "detail": "night-shift coder last ran 20 h ago"}})
sf3 = os.path.join(d, "state3.json")
wh.main(["--mode", "check", "--state", sf3, "--dry-run", "--now", iso(NOW - timedelta(hours=2))])
check(json.load(open(sf3))["_fails"]["build:night-shift coder"]["n"] == 1, "first failure counted")
wh.main(["--mode", "check", "--state", sf3, "--dry-run", "--now", iso(NOW - timedelta(hours=1))])
check("last_backup" in json.load(open(sf3))["_fails"]["build:night-shift coder"], "second failure started the backup")
# --simulate-fail: a healthy check faked as failing twice starts only its own backup
os.environ["WORLDS_EXTRA"] = json.dumps({"coder": {"ok": True}})
sf4 = os.path.join(d, "state4.json")
for h in (2, 1):
    wh.main(["--mode", "check", "--state", sf4, "--dry-run", "--now", iso(NOW - timedelta(hours=h)), "--simulate-fail", "build:night-shift coder"])
check("last_backup" in json.load(open(sf4))["_fails"]["build:night-shift coder"], "simulated failure twice starts the backup")
wh.main(["--mode", "check", "--state", sf4, "--dry-run", "--now", iso(NOW)])
check(json.load(open(sf4))["_fails"] == {}, "without the fake the check passes and the count resets")

# output: a job that runs green but produces nothing (23 Dec 2026 deals stall: last post 18 Dec, every run green)
od = tempfile.mkdtemp()
os.makedirs(os.path.join(od, "x"))
oc = {"file": "x/state.json", "list": "posted", "field": "at", "max_hours": 30}
def write_state(rows):
    json.dump({"posted": rows}, open(os.path.join(od, "x", "state.json"), "w"))
write_state([{"at": "2026-12-14T10:42:00+05:30"}, {"at": (NOW - timedelta(hours=5)).isoformat()}])
check(oc_mod.check_output(oc, NOW, od) is None, "a post 5 h ago is healthy (newest wins, not the last row)")
write_state([{"at": "2026-12-18T22:39:00+05:30"}])
p = oc_mod.check_output(oc, datetime(2026, 12, 23, 12, 0, tzinfo=timezone.utc), od)
check(p and "h ago" in p and "produced nothing" in p, f"5 quiet days are caught: {p}")
write_state([])
check(oc_mod.check_output(oc, NOW, od) == "nothing recorded yet", "empty record is named")
check(oc_mod.check_output({**oc, "file": "../etc/passwd"}, NOW, od) == "file is outside the repo", "no reading outside the repo")
check(oc_mod.check_output({**oc, "file": "x/missing.json"}, NOW, od) == "could not read its record", "missing file is named")
write_state([{"at": "2026-12-23T10:00:00"}])  # no zone: read as IST, like the poster writes
check(oc_mod.check_output(oc, datetime(2026, 12, 23, 5, 0, tzinfo=timezone.utc), od) is None, "naive time read as IST")

# saved copies: the nightly database backup ran green from 9 to 24 Dec 2026 while its secrets were missing and it saved nothing
bk = {"type": "output", "label": "database backup", "artifacts": ["db-botbhai", "db-jobcard"], "max_hours": 30}
fresh = {"created_at": "2026-12-17T20:41:00Z", "expired": False}
NB = datetime(2026, 12, 18, 6, 0, tzinfo=timezone.utc)
check(oc_mod.check_output(bk, NB, artifacts=lambda n: [fresh]) is None, "a copy saved last night for each database is healthy")
p = oc_mod.check_output(bk, NB, artifacts=lambda n: [fresh] if n == "db-jobcard" else [])
check(p == "no copy saved for db-botbhai", f"a green run that saved nothing is named: {p}")
p = oc_mod.check_output(bk, NB, artifacts=lambda n: [{**fresh, "created_at": "2026-12-14T20:41:00Z"}])
check(p and "db-botbhai" in p and "81 h ago" in p, f"an old copy is flagged: {p}")
check("db-botbhai" in (oc_mod.check_output(bk, NB, artifacts=lambda n: [{**fresh, "expired": True}]) or ""), "an expired copy does not count")
check(oc_mod.check_output(bk, NB, artifacts=lambda n: None) == "could not read the list of saved copies", "an unreadable list is never called healthy")

# the real config is valid: every check has a known type, a label and a level
real = json.load(open(os.path.join(wh.ROOT, "00-hq", "status", "health-checks.json"), encoding="utf-8"))
ids = [w["id"] for w in real["worlds"]]
check(len(ids) == len(set(ids)), "world ids unique")
for w in real["worlds"]:
    for c in w["checks"]:
        check(c["type"] in ("url", "workflow", "timer", "provider", "extra", "output") and c.get("label") and c.get("level") in ("down", "warn", "info"), f"check ok {w['id']} {c.get('label')}")
        if c["type"] in ("workflow", "timer"):
            check(os.path.exists(os.path.join(wh.ROOT, ".github", "workflows", c["file"])), f"workflow exists {c['file']}")
        if c["type"] == "output" and c.get("artifacts"):
            wf = open(os.path.join(wh.ROOT, ".github", "workflows", "db-backup.yml"), encoding="utf-8").read()
            check("name: db-${{ matrix.world }}" in wf and all(n[3:] in wf for n in c["artifacts"]), "backup check names match what db-backup.yml saves")
        elif c["type"] == "output":
            check(os.path.exists(os.path.join(wh.ROOT, c["file"])) and c.get("list") and c.get("field") and c.get("max_hours"),
                  f"output record exists {c['file']}")
        if c["type"] == "provider":
            check(c["provider"] in wh.PROVIDERS, f"provider known {c['provider']}")
        if c.get("backup"):
            check(os.path.exists(os.path.join(wh.ROOT, ".github", "workflows", c["backup"]["workflow"])) and c["backup"].get("replaces"),
                  f"backup workflow exists {c['backup']['workflow']}")
        if c.get("active_ist"):
            a, b = c["active_ist"].split("-")
            check(len(a) == len(b) == 5 and a < b, f"window format {c['label']}")
backups = {c["backup"]["replaces"] for w in real["worlds"] for c in w["checks"] if c.get("backup")}
check({"Live robot rooms refresh", "Build sprint", "Fact-check & audit"} <= backups, f"each paused Claude task has a free backup {backups}")

print(f"worlds_health: {passed} checks passed")
