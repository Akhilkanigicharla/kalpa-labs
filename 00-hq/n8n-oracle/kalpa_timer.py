#!/usr/bin/env python3
"""Kalpa on-time timer (Oracle box, 11 Dec 2026). Replaces the Cloudflare plan (00-hq/cf-timer) with a systemd timer
that runs this every 5 minutes, on the minute (GitHub's own cron dropped most slots: 14 of ~190 agent slots, 7-10 Dec).

Each run, by UTC time:
  * pings n8n /healthz from 05:30 to 00:29 IST so the free Render n8n is awake for its 07:30 and 21:00 jobs;
  * starts GitHub workflows with workflow_dispatch: agents.yml at :20 and :50, heartbeat.yml at :50 of even hours,
    daily-brief.yml at 15:30 (21:00 IST); since 18 Dec 2026 ("worlds must run without Claude") also worlds-health.yml at
    :05 every hour (its 03:05 run = the 08:35 IST all-worlds note), live-rooms.yml at :11 of odd hours 03-17 (08:41-22:41
    IST, the job a Claude routine used to do) and gold-demo-daily.yml at 16:30 Monday-Friday (22:00 IST); and facts-audit.yml
    at 06:35 on even days of the month (12:05 IST, the free version of the paused Claude fact-check task); since 19 Dec 2026
    autoship.yml (24 Dec 2026: the free builder, ten times a day, BUILD_TICKS below, so building goes on without anyone) and autoship-deploy.yml at 14:55 (20:25 IST), 00-hq/autoship; since 22 Dec 2026
    job-alerts.yml at :45 of odd hours 01-15 (07:15-21:15 IST, 03-kits/job-alerts); since 23 Dec 2026 deals-poster.yml 5 minutes
    after each deals slot (09:05, 12:35, 17:35, 20:05, 21:35 IST, plus the Sunday 10:35 IST money tip): GitHub's own cron
    started it 1.5 to 5 hours late and the poster only posts within 2 hours of a slot, so the channel went quiet; since 24 Dec 2026
    night-report.yml at 02:45 (08:15 IST, what got finished overnight) and money-scout.yml at :15 and :45 (00-hq/money-scout);
    since 25 Dec 2026 map-story-orders.yml every 15 minutes (paid video orders). Needs a fine-grained GitHub token (Actions: write, kalpa-labs only) in
    /etc/kalpa/gh_token; without it only the ping runs.
Settings: /etc/kalpa/timer.env (N8N_PING_URL=...). Standard library only; prints status codes, never the token.
Run: python3 kalpa_timer.py [--now 2026-12-11T01:50:00Z] [--dry-run]
"""
import json, os, sys, urllib.request, urllib.error
from datetime import datetime, timezone

REPO = "Akhilkanigicharla/kalpa-labs"
PING_URL = "https://kalpa-n8n.onrender.com/healthz"
TOKEN_FILE = "/etc/kalpa/gh_token"
ENV_FILE = "/etc/kalpa/timer.env"


# 09:05, 12:35, 17:35, 20:05, 21:35 IST in UTC: channel.py SLOTS 09:00/12:30/17:30/20:00/21:30 plus 5 minutes
DEALS_TICKS = {(3, 35), (7, 5), (12, 5), (14, 35), (16, 5)}
# The free builder takes one task per start (autoship.yml), day and night. The 04:25 start (09:55 IST) also does the research.
# First start 00:10 UTC, right after the free models' daily quota resets.
BUILD_TICKS = {(0, 10), (2, 10), (4, 25), (6, 25), (8, 25), (10, 25), (12, 25), (18, 25), (20, 25), (22, 25)}


def in_n8n_window(t):
    """05:30-00:29 IST = 00:00-18:59 UTC."""
    return t.hour <= 18


def due(t):
    """Workflows to start at this 5-minute tick (UTC)."""
    out = []
    if t.minute in (20, 50):
        out.append("agents.yml")
    if t.minute == 50 and t.hour % 2 == 0:
        out.append("heartbeat.yml")
    if (t.hour, t.minute) == (15, 30):
        out.append("daily-brief.yml")
    if t.minute == 5:
        out.append("worlds-health.yml")
    if t.minute == 10 and t.hour % 2 == 1 and 3 <= t.hour <= 17:  # :10 tick = the :11 slot live-rooms was planned for
        out.append("live-rooms.yml")
    if (t.hour, t.minute) == (16, 30) and t.weekday() < 5:
        out.append("gold-demo-daily.yml")
    # Gold forecast (A593, 25 Dec 2026): GitHub's own cron ran it about 4 times a day on 24 and 25 Dec, and the gold demo
    # ignores a forecast older than 150 minutes. Every hour the gold market is open: Sunday 22:05 to Friday 21:05 UTC.
    if t.minute == 5 and ((t.weekday() < 4) or (t.weekday() == 4 and t.hour <= 21) or (t.weekday() == 6 and t.hour >= 22)):
        out.append("gold-forecast-feed.yml")
    # Gold's weekend relearn (A661; 2 Jan 2027): GitHub's own cron did not start Saturday's run at all (looked at 51 minutes after
    # its time). Same two times: Saturday 07:10 and Sunday 14:40 IST, gold closed. Its GitHub cron stays as a second clock and
    # skips when a run from the last 6 hours is there.
    if (t.weekday(), t.hour, t.minute) in ((5, 1, 40), (6, 9, 10)):
        out.append("gold-weekend.yml")
    if (t.hour, t.minute) == (6, 35) and t.day % 2 == 0:
        out.append("facts-audit.yml")
    if (t.hour, t.minute) == (3, 40):  # 09:10 IST: daily CEO job (money note + tasks), after the 08:35 worlds note
        out.append("ceo-autopilot.yml")
    if (t.hour, t.minute) == (2, 45):  # 08:15 IST: morning report, what got finished overnight
        out.append("night-report.yml")
    if (t.hour, t.minute) in BUILD_TICKS:  # one build each, merged when every check passes (00-hq/autoship)
        out.append("autoship.yml")
    if (t.hour, t.minute) == (14, 55):  # 20:25 IST: autoship deploy check (batched, budget-aware, rollback on a bad smoke)
        out.append("autoship-deploy.yml")
    if t.minute == 45 and t.hour % 2 == 1 and 1 <= t.hour <= 15:  # 07:15-21:15 IST every 2 h: TG/AP job alerts (A525)
        out.append("job-alerts.yml")
    if t.minute in (15, 45):  # money scout every 30 min (A583, 24 Dec 2026)
        out.append("money-scout.yml")
    if (t.hour, t.minute) in DEALS_TICKS or ((t.hour, t.minute) == (5, 5) and t.weekday() == 6):
        out.append("deals-poster.yml")  # b5 Telugu deals: slots in 05-deals/site/src/bot/channel.py SLOTS + 5 min
    # marketing autopilot (25 Dec 2026): GitHub's own cron ran 4 of ~36 slots on 24 Dec, so cards went out late and
    # approved posts expired. plan = write drafts + send cards (06:00, 18:00 IST); cycle = read taps + post approved (every 30 min, 06:30-23:30 IST).
    if (t.hour, t.minute) in ((0, 30), (12, 30)):
        out.append("promo-autopilot.yml?action=plan")
    elif t.minute in (0, 30) and 1 <= t.hour <= 17:
        out.append("promo-autopilot.yml?action=cycle")
    # Map Story orders (25 Dec 2026): paid briefs become videos. GitHub's own cron started it 8 times on time out of 188
    # slots in 48 h (last run 01:54 UTC on 25 Dec), so a buyer could wait hours. Every 15 minutes at :05, :20, :35, :50,
    # real orders (self_test=false); its GitHub cron stays as a second clock (one run at a time, no order drawn twice).
    if t.minute % 15 == 5:
        out.append("map-story-orders.yml?self_test=false")
    # 25 Dec 2026: GitHub's own cron dropped most slots of these in the brain's job check (research desk 1 of 3 on time,
    # Notion sync late). Same times as their old crons, rounded to this 5-minute tick; this timer is now their only clock
    # (oracle-backup.yml starts a slot it missed), so they never run twice. Neither sends a message. Exam alerts and the
    # sales desk stay on GitHub's clock: a started run of either is a test or sends counts, so moving them needs their
    # own change first. Gold and trading jobs stay on GitHub until the gold threads agree.
    if t.weekday() < 5 and (t.hour, t.minute) in ((4, 45), (7, 45), (11, 15), (14, 45)):
        out.append("research-desk.yml")
    if t.hour % 4 == 0 and t.minute == 20:
        out.append("notion-sync.yml")
    # once, 26 Dec 2026 05:35 IST: the skill-distill before/after run (PR 238's branch), first minutes after the 05:30 IST
    # free-model reset, 2 tries per version and 2 skill versions (what PR 328's GitHub timer was for, without a merge)
    if (t.year, t.month, t.day, t.hour, t.minute) == (2026, 12, 26, 0, 5):
        out.append("agent-distill.yml@research/reel-skill-distill-2026-12-23?max_iter=2&trials=2")
    return out


def read_env(path=ENV_FILE):
    env = {}
    try:
        for line in open(path, encoding="utf-8"):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.strip().split("=", 1)
                env[k] = v
    except OSError:
        pass
    return env


def read_token(path=TOKEN_FILE):
    try:
        return open(path, encoding="utf-8").read().strip()
    except OSError:
        return ""


def http(method, url, headers=None, body=None):
    req = urllib.request.Request(url, data=body, method=method, headers={"User-Agent": "kalpa-timer", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:  # network down: report, never crash the timer
        return f"error {type(e).__name__}"


def run(t, env, token, call=http):
    done = []
    if in_n8n_window(t):
        done.append(f"n8n {call('GET', env.get('N8N_PING_URL', PING_URL))}")
    for job in due(t):
        if not token:
            done.append(f"skip {job} (no GitHub token)")
            continue
        wf, _, arg = job.partition("?")  # "file.yml@branch?key=value&key2=value2": branch (default main) and inputs
        wf, _, ref = wf.partition("@")
        body = {"ref": ref or "main", **({"inputs": dict(kv.split("=", 1) for kv in arg.split("&"))} if arg else {})}
        st = call("POST", f"https://api.github.com/repos/{REPO}/actions/workflows/{wf}/dispatches",
                  {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}, json.dumps(body).encode())
        done.append(f"{job} {st}")
    return done


def tick(now=None):
    """Round to the 5-minute mark the timer fired for (systemd may start a few seconds late)."""
    t = (now or datetime.now(timezone.utc)).replace(second=0, microsecond=0)
    return t.replace(minute=t.minute - t.minute % 5)


def main(argv):
    now = datetime.fromisoformat(argv[argv.index("--now") + 1].replace("Z", "+00:00")) if "--now" in argv else None
    t = tick(now)
    if "--dry-run" in argv:
        print(t.isoformat(), "ping" if in_n8n_window(t) else "no ping", due(t))
        return 0
    print(t.strftime("%H:%M UTC"), "; ".join(run(t, read_env(), read_token())) or "nothing due")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
