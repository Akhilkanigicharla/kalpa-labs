#!/usr/bin/env python3
"""Offline tests for kalpa_timer.py. Run: python3 00-hq/n8n-oracle/test_kalpa_timer.py"""
import json, os, sys
from datetime import datetime, timezone
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kalpa_timer as K

n = 0
def check(c, name):
    global n
    assert c, name
    n += 1

U = lambda h, m, s=0: datetime(2026, 12, 11, h, m, s, tzinfo=timezone.utc)
D = lambda t: [j for j in K.due(t) if not j.startswith("map-story-orders")]  # the 15-minute orders job, checked on its own below
check(K.in_n8n_window(U(0, 0)) and K.in_n8n_window(U(18, 55)), "05:30 and 00:25 IST ping")
check(not K.in_n8n_window(U(19, 0)) and not K.in_n8n_window(U(23, 55)), "night: let n8n sleep")
check(D(U(7, 20)) == ["agents.yml"], ":20 agents")
check(D(U(18, 50)) == ["agents.yml", "heartbeat.yml"], ":50 of an even hour adds heartbeat")
check(D(U(19, 50)) == ["agents.yml"], "odd hour: no heartbeat")
check(D(U(15, 30)) == ["daily-brief.yml", "promo-autopilot.yml?action=cycle"], "21:00 IST daily brief (and a marketing cycle)")
check(D(U(15, 35)) == [], "nothing at :35")
check(D(U(3, 5)) == ["worlds-health.yml", "gold-forecast-feed.yml"], "worlds health hourly (03:05 = 08:35 IST note), gold forecast hourly")
_g = lambda day, h: "gold-forecast-feed.yml" in K.due(datetime(2026, 12, day, h, 5, tzinfo=timezone.utc))
check(all(_g(d, h) for d in (14, 15, 16, 17) for h in range(24)) and _g(18, 21) and not _g(18, 22) and not _g(19, 12) and not _g(20, 21) and _g(20, 22),
      "gold forecast every hour the gold market is open: Sunday 22:05 to Friday 21:05 UTC")
check(D(U(3, 10)) == ["live-rooms.yml"] and D(U(4, 10)) == [] and D(U(19, 10)) == [], "live rooms odd hours 03-17")
check("gold-demo-daily.yml" in D(U(16, 30)), "gold demo check 22:00 IST on a weekday")
check(sum(len(K.due(U(h, m))) for h in range(24) for m in range(0, 60, 5)) == 48 + 12 + 1 + 24 + 8 + 1 + 1 + 11 + 8 + 5 + 1 + 2 + 33 + 96 + 48 + 4 + 6 + 22, "331 starts on an odd weekday (daily CEO job, 10 builds, morning report, job alerts, 5 deals slots, 35 marketing runs, 96 Map Story order runs, 48 money scout runs, 4 research desk, 6 Notion syncs, and 22 gold forecasts included)")
check(all("map-story-orders.yml?self_test=false" in K.due(U(h, m)) for h in range(24) for m in (5, 20, 35, 50))
      and not any(j.startswith("map-story") for j in K.due(U(3, 10)) + K.due(U(3, 0))), "Map Story orders every 15 minutes, real orders")
check("promo-autopilot.yml?action=plan" in D(U(0, 30)) and "promo-autopilot.yml?action=plan" in D(U(12, 30))
      and "promo-autopilot.yml?action=cycle" in D(U(1, 0)) and "promo-autopilot.yml?action=cycle" in D(U(17, 30))
      and not any(j.startswith("promo-autopilot") for j in D(U(18, 0)) + D(U(0, 0)) + D(U(1, 15))), "marketing: plan 06:00/18:00 IST, cycle every 30 min 06:30-23:30 IST")
_sent = []
K.run(U(1, 30), {}, "t", call=lambda m, u, h=None, b=None: _sent.append((u, b)) or 204)
check(any(u.endswith("/promo-autopilot.yml/dispatches") and b == b'{"ref": "main", "inputs": {"action": "cycle"}}' for u, b in _sent), "the cycle start carries its action input")
_sent2 = []
K.run(U(1, 45), {}, "t", call=lambda m, u, h=None, b=None: _sent2.append((u, b)) or 204)
check(any(u.endswith("/job-alerts.yml/dispatches") and b == b'{"ref": "main"}' for u, b in _sent2), "other workflows start with no inputs")
check(D(datetime(2026, 12, 18, 6, 35, tzinfo=timezone.utc)) == ["facts-audit.yml"] and D(U(6, 35)) == [], "free audit on even days 12:05 IST")
check(D(U(3, 40)) == ["ceo-autopilot.yml"] and "ceo-autopilot.yml" not in D(U(3, 45)), "daily CEO money job at 09:10 IST")
check(D(U(4, 25)) == ["autoship.yml"] and all("autoship.yml" in D(U(h, m)) for h, m in K.BUILD_TICKS) and D(U(2, 45)) == ["night-report.yml", "money-scout.yml"] and D(U(14, 55)) == ["autoship-deploy.yml"],
      "free builder ten times a day, morning report 08:15 IST, deploy check 20:25 IST")
check(D(U(1, 45)) == ["job-alerts.yml", "money-scout.yml"] and D(U(15, 45)) == ["job-alerts.yml", "money-scout.yml"]
      and "job-alerts.yml" not in D(U(2, 45)) and D(U(17, 45)) == ["money-scout.yml"],
      "job alerts 07:15-21:15 IST every 2 h")
check(D(U(8, 15)) == ["money-scout.yml"] and D(U(8, 45)) == ["money-scout.yml"], "money scout every 30 min")
check(D(U(3, 35)) == ["deals-poster.yml"] and D(U(7, 5)) == ["worlds-health.yml", "gold-forecast-feed.yml", "deals-poster.yml"]
      and "deals-poster.yml" in D(U(16, 5)) and "deals-poster.yml" in D(U(12, 5)) and "deals-poster.yml" in D(U(14, 35)), "deals poster 5 min after each IST slot")
check("deals-poster.yml" not in D(U(5, 5)) and "deals-poster.yml" in D(datetime(2026, 12, 13, 5, 5, tzinfo=timezone.utc)),
      "Sunday money tip 10:35 IST only on Sundays")
import re
_ch = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "05-deals", "site", "src", "bot", "channel.py"), encoding="utf-8").read()
_slots = re.findall(r'"(\d\d:\d\d)"', re.search(r"^SLOTS = \[(.*?)\]", _ch, re.M).group(1))
_utc = [(int(h) * 60 + int(m) + 5 - 330) % 1440 for h, m in (x.split(":") for x in _slots)]
check(K.DEALS_TICKS == {(v // 60, v % 60) for v in _utc}, "deals ticks match channel.py SLOTS")
check(K.tick(U(7, 50, 3)) == U(7, 50) and K.tick(U(7, 52, 0)) == U(7, 50), "late start rounds down to the tick")

calls = []
def fake(method, url, headers=None, body=None):
    calls.append((method, url, (headers or {}).get("Authorization", "")))
    return 204 if "dispatches" in url else 200
check(K.run(U(18, 50), {}, "tok", fake) == ["n8n 200", "agents.yml 204", "heartbeat.yml 204", "map-story-orders.yml?self_test=false 204"], "ping + 3 starts")
check(calls[1][1].endswith("/actions/workflows/agents.yml/dispatches") and calls[1][0] == "POST" and calls[1][2] == "Bearer tok", "dispatch call")
check(K.run(U(20, 20), {}, "", fake) == ["skip agents.yml (no GitHub token)", "skip map-story-orders.yml?self_test=false (no GitHub token)", "skip notion-sync.yml (no GitHub token)"], "no token: no start, no ping at night")
check(K.run(U(10, 10), {"N8N_PING_URL": "https://x.example/healthz"}, "", fake) == ["n8n 200"] and calls[-1][1] == "https://x.example/healthz", "ping url from timer.env")
check(K.run(U(10, 10), {}, "", lambda *a, **k: "error URLError") == ["n8n error URLError"], "network error is reported, not raised")
check("research-desk.yml" in D(U(4, 45)) and "research-desk.yml" not in D(datetime(2026, 12, 12, 4, 45, tzinfo=timezone.utc))
      and "sales-desk.yml" not in D(U(4, 30)) and "exam-alerts.yml" not in D(U(1, 35)) and "notion-sync.yml" in D(U(8, 20))
      and "notion-sync.yml" not in D(U(9, 20)), "research desk on weekdays, Notion sync every 4 h; exam alerts and sales desk stay on GitHub")
_once = "agent-distill.yml@research/reel-skill-distill-2026-12-23?max_iter=2&trials=2"
_d26 = lambda h, m: datetime(2026, 12, 26, h, m, tzinfo=timezone.utc)  # noqa: E731
check(_once in K.due(_d26(0, 5)) and _once not in K.due(_d26(0, 10)) and _once not in K.due(U(0, 5)), "skill test once, 26 Dec 05:35 IST")
_b = []
K.run(_d26(0, 5), {}, "t", call=lambda m, u, h=None, b=None: _b.append((u, b)) or 204)
_x = [json.loads(b) for u, b in _b if "agent-distill.yml/dispatches" in u]
check(_x == [{"ref": "research/reel-skill-distill-2026-12-23", "inputs": {"max_iter": "2", "trials": "2"}}], "branch and two inputs")
check(K.main(["--now", "2026-12-11T15:30:00Z", "--dry-run"]) == 0, "dry run")
_w = [(d, h, m) for d in range(4, 11) for h in range(24) for m in range(0, 60, 5) if "gold-weekend.yml" in K.due(datetime(2027, 1, d, h, m, tzinfo=timezone.utc))]
check(_w == [(9, 1, 40), (10, 9, 10)], "gold's weekend relearn: Saturday 07:10 and Sunday 14:40 IST, no other time in a week")
print(f"PASS kalpa timer: {n} checks")
