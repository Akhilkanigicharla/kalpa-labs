#!/usr/bin/env python3
"""Every world's health on Telegram, with no Claude session involved (18 Dec 2026).

Akhil, 18 Dec 2026: "Every world needs to run on workflows ... not on Claude token; if my token burnt out still my
worlds need to function." This runs on GitHub Actions (worlds-health.yml), started on time by the Oracle timer.

Checks come from 00-hq/status/health-checks.json, one block per world:
  url       the page answers 200 (and holds `want`, if given)
  workflow  the workflow had a green run on main within max_hours (GitHub cron runs late, so limits are generous)
  timer     the Oracle timer started `file` (event workflow_dispatch) within max_hours
  provider  a free model provider still accepts our key (lists models / reads key info: no tokens spent)
  extra     a result handed in by the workflow (WORLDS_EXTRA, JSON), e.g. the gold bot over read-only SSH
  output    the job really produced something: the newest `field` time in the `list` of a repo JSON `file` is within
            max_hours (23 Dec 2026: the deals poster ran green for 5 days while posting nothing; a green run is not output)
A world is DOWN if a `down` check fails, WARN if a `warn` check fails, else OK; `info` checks never alert.
A check with "active_ist": "HH:MM-HH:MM" only counts inside that IST window (no night alarms for daytime jobs).

Free backups (18 Dec 2026, Akhil: "Yes build it I will pause those", i.e. pause the 4 Claude scheduled tasks): a check
with "backup": {"workflow": ..., "replaces": ..., "cooldown_hours": n} that fails in 2 runs in a row makes this run
start that workflow itself with GitHub's own token (workflow_dispatch), at most once per cooldown, and say so on
Telegram. The Oracle timer is the first clock; GitHub is the backup, so no job needs a Claude session. The morning note
has its own backup: an hourly check after 09:30 IST sends it if nothing did yet that day.

Modes:
  --mode check  (hourly) Telegram only when a world changes state, and again every 12 h while it stays bad
  --mode daily  (08:30 IST) the full all-worlds note, sent once per IST day (a late GitHub cron and the Oracle timer may both
                start it; the second one stays quiet)
  --mode auto   daily between 08:30 and 08:59 IST, else check (what the Oracle timer starts)
State (last status per world) lives in --state FILE (kept between runs by the Actions cache).
Sends to Akhil's PRIVATE chat only (CEO_CHAT_ID); without TELEGRAM_BOT_TOKEN, or with --dry-run, it prints.
--simulate-fail WORLD:LABEL (repeatable) fakes that check failing, to test a backup end to end (pull request runs).
Exit code 0 always for check/daily (alerts are the signal); 2 for bad usage. Standard library only; never prints keys.
"""
import json, os, sys, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CONFIG = os.path.join(ROOT, "00-hq", "status", "health-checks.json")
REPEAT_HOURS = 12
ICON = {"ok": "✅", "warn": "⚠️", "down": "❌"}
RANK = {"ok": 0, "warn": 1, "down": 2}


def http(url, headers=None, timeout=25, limit=200000):
    """(status, body). status 0 = could not connect. Never raises, never echoes headers (they may hold keys)."""
    req = urllib.request.Request(url, headers={"User-Agent": "kalpa-worlds-health", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(limit).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:  # DNS, timeout, TLS
        return 0, type(e).__name__


def parse_ts(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def ago(hours):
    return f"{hours:.0f} h ago" if hours >= 1.5 else f"{hours * 60:.0f} min ago"


# ---------- single checks: each returns None (healthy) or a short plain-English problem ----------

def check_url(c, get=http):
    status, body = get(c["url"], timeout=c.get("timeout", 25))
    if status == 0:
        return f"not reachable ({body})"
    if status != 200:
        return f"HTTP {status}"
    if c.get("want") and c["want"] not in body:
        return f"answered but the page looks wrong (no “{c['want']}”)"
    return None


def check_workflow(c, runs, now):
    """runs: newest first, dicts with conclusion, status, created_at, event (GitHub's list for that workflow on main)."""
    green = [r for r in runs if r.get("conclusion") == "success"]
    if not green:
        return "no green run found" if runs else "has not run yet"
    h = (now - parse_ts(green[0]["created_at"])).total_seconds() / 3600
    if h > c["max_hours"]:
        last_bad = runs[0].get("conclusion") == "failure"
        return f"last green run {ago(h)}" + (" and the newest run failed" if last_bad else "")
    return None


def check_timer(c, runs, now):
    # GitHub's own backups (oracle-backup.yml, the free backups below) start runs as github-actions[bot]: not the timer
    started = [r for r in runs if r.get("event") == "workflow_dispatch"
               and not ((r.get("triggering_actor") or {}).get("login") or "").endswith("[bot]")]
    if not started:
        return "has not started any run (GitHub cron is the only clock now)"
    h = (now - parse_ts(started[0]["created_at"])).total_seconds() / 3600
    return f"last start {ago(h)}" if h > c["max_hours"] else None


def check_output(c, now, root=ROOT):
    """The newest c["field"] timestamp in the list c["list"] of the JSON file c["file"] (repo path) is within max_hours."""
    path = os.path.normpath(os.path.join(root, c["file"]))
    if not path.startswith(os.path.normpath(root) + os.sep):
        return "file is outside the repo"
    try:
        rows = json.load(open(path, encoding="utf-8")).get(c["list"]) or []
    except (OSError, ValueError):
        return "could not read its record"
    times = [t for t in (parse_ts(str(r.get(c["field"], ""))) for r in rows if isinstance(r, dict)) if t]
    if not times:
        return "nothing recorded yet"
    newest = max(t if t.tzinfo else t.replace(tzinfo=IST) for t in times)
    h = (now - newest).total_seconds() / 3600
    return f"last one {ago(h)} (job runs green but produced nothing)" if h > c["max_hours"] else None


PROVIDERS = {  # url, env key, header builder. Listing models or reading key info costs no tokens.
    "openrouter": ("https://openrouter.ai/api/v1/key", "OPENROUTER_API_KEY", lambda k: {"Authorization": f"Bearer {k}"}),
    "groq": ("https://api.groq.com/openai/v1/models", "GROQ_API_KEY", lambda k: {"Authorization": f"Bearer {k}"}),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/models?pageSize=1", "GEMINI_API_KEY", lambda k: {"x-goog-api-key": k}),
    # Account-owned tokens verify under the account, user tokens under /user; either answering 200 = the token is valid.
    "cloudflare": (["https://api.cloudflare.com/client/v4/accounts/{acct}/tokens/verify",
                    "https://api.cloudflare.com/client/v4/user/tokens/verify"], "CLOUDFLARE_API_TOKEN",
                   lambda k: {"Authorization": f"Bearer {k}"}),
}


def check_provider(c, env, get=http):
    url, key_name, hdr = PROVIDERS[c["provider"]]
    key = env.get(key_name, "")
    if not key:
        return "key not set for this check"
    status = 0
    for u in ([url] if isinstance(url, str) else url):
        if "{acct}" in u:
            if not env.get("CLOUDFLARE_ACCOUNT_ID"):
                continue
            u = u.format(acct=env["CLOUDFLARE_ACCOUNT_ID"])
        status, _ = get(u, headers=hdr(key))
        if status == 200:
            break
    if status == 200:
        return None
    if status in (401, 403):
        return f"key refused (HTTP {status}): it may be expired or revoked"
    if status == 429:
        return "free quota or rate limit hit right now"
    return f"not answering (HTTP {status})" if status else "not reachable"


def check_extra(c, extra):
    v = extra.get(c["key"])
    if v is None:
        return "no result handed in"
    return None if v.get("ok") else v.get("detail", "not OK")


def gold_from_ssh(text):
    """The workflow's read-only SSH prints 3 lines: kalpa-mt5 service state, EA log mtime (epoch, 0 = missing), server
    now (epoch). The EA logs a heartbeat every 10 minutes, weekends too, so 3 h of silence = not running (b7 rule)."""
    lines = [x.strip() for x in (text or "").splitlines()]
    if len(lines) < 3 or not lines[2].isdigit():
        return {"ok": False, "detail": "server not reachable over SSH"}
    svc, mtime, now = lines[0], int(lines[1]) if lines[1].isdigit() else 0, int(lines[2])
    age = (now - mtime) / 3600 if mtime else 999
    if svc != "active":
        return {"ok": False, "detail": f"MT5 service is {svc or 'unknown'} (bot not running)"}
    if age > 3:
        return {"ok": False, "detail": f"MT5 runs but the EA log is {age:.0f} h old (EA not running)"}
    return {"ok": True, "detail": f"running, last log {age * 60:.0f} min ago"}


def oracle_from_ssh(text):
    """The workflow's read-only SSH to the second Oracle server prints key=value lines:
    timer_result, timer_exit (epoch of the last kalpa-timer run end), coder_result, coder_exit, coder_timer
    (is-enabled), n8n (docker health), now (epoch). Returns WORLDS_EXTRA entries "timer_svc", "coder", "n8n_oracle"."""
    kv = dict(l.split("=", 1) for l in (text or "").splitlines() if "=" in l)
    if not kv.get("now", "").isdigit():
        down = {"ok": False, "detail": "second Oracle server not reachable over SSH"}
        return {"timer_svc": down, "coder": down, "n8n_oracle": down}
    now = int(kv["now"])
    age = lambda k: (now - int(kv[k])) / 3600 if kv.get(k, "").isdigit() and int(kv[k]) > 0 else None

    def svc(name, res, ex, max_h):
        a = age(ex)
        if a is None:
            return {"ok": False, "detail": f"{name} has never finished a run"}
        if kv.get(res) not in ("success", ""):
            return {"ok": False, "detail": f"{name} last run ended with '{kv.get(res)}' {ago(a)}"}
        if a > max_h:
            return {"ok": False, "detail": f"{name} last ran {ago(a)}"}
        return {"ok": True, "detail": f"{name} ran {ago(a)}"}

    coder = svc("night-shift coder", "coder_result", "coder_exit", 14)  # runs 08:00 and 20:00 IST
    if kv.get("coder_timer") not in ("enabled", None):
        coder = {"ok": False, "detail": f"night-shift coder timer is {kv.get('coder_timer') or 'missing'}"}
    n8n = kv.get("n8n", "")
    return {"timer_svc": svc("on-time timer", "timer_result", "timer_exit", 0.5),
            "coder": coder,
            "n8n_oracle": {"ok": n8n == "healthy", "detail": "n8n healthy" if n8n == "healthy" else f"n8n container is {n8n or 'missing'}"}}


def in_window(c, now):
    """True when the check counts now: no "active_ist", or IST time inside "HH:MM-HH:MM"."""
    w = c.get("active_ist")
    if not w:
        return True
    a, b = w.split("-")
    t = now.astimezone(IST).strftime("%H:%M")
    return a <= t < b


# ---------- worlds ----------

def run_checks(cfg, now, env, extra, runs_for, get=http):
    """runs_for(file) -> runs newest first. Returns [{id, name, status, problems: [(level, text)], failed: [(key, check)]}]."""
    out = []
    for w in cfg["worlds"]:
        problems, failed = [], []
        for c in w["checks"]:
            t = c["type"]
            if not in_window(c, now):
                continue
            try:
                if t == "url":
                    p = check_url(c, get)
                elif t == "workflow":
                    p = check_workflow(c, runs_for(c["file"]), now)
                elif t == "timer":
                    p = check_timer(c, runs_for(c["file"]), now)
                elif t == "provider":
                    p = check_provider(c, env, get)
                elif t == "extra":
                    p = check_extra(c, extra)
                elif t == "output":
                    p = check_output(c, now)
                else:
                    p = f"unknown check type {t}"
            except Exception as e:  # one broken check never hides the others
                p = f"check crashed ({type(e).__name__})"
            if p:
                problems.append((c.get("level", "warn"), f"{c['label']}: {p}"))
                failed.append((f"{w['id']}:{c['label']}", c))
        bad = [lv for lv, _ in problems if lv in ("down", "warn")]
        status = max(bad, key=RANK.get) if bad else "ok"
        out.append({"id": w["id"], "name": w["name"], "status": status, "problems": problems, "failed": failed})
    return out


def plan_backups(fails, results, now):
    """fails: {check key: {"n": runs failed in a row, "last_backup": iso}}. A check that failed this run and the one
    before (n >= 2) and has a backup whose cooldown has passed is due. Returns (due [(key, check)], new fails)."""
    new, due = {}, []
    for r in results:
        for key, c in r.get("failed", []):
            rec = dict(fails.get(key, {}), n=fails.get(key, {}).get("n", 0) + 1)
            b = c.get("backup")
            last = parse_ts(rec["last_backup"]) if rec.get("last_backup") else None
            if b and rec["n"] >= 2 and (last is None or now - last >= timedelta(hours=b.get("cooldown_hours", 6))):
                due.append((key, c))
                rec["last_backup"] = now.isoformat()
            new[key] = rec
    return due, new  # a check that passed drops out, so its count starts again from 0


def format_backups(done, now):
    out = [f"Kalpa free backup · {now.astimezone(IST):%a %d %b, %I:%M %p} IST", ""]
    for key, c, st in done:
        b = c["backup"]
        ok = st in (200, 204)
        out.append(f"{'🔁' if ok else '❌'} {c['label']} failed twice in a row, so GitHub "
                   + (f"started {b['workflow']} itself" if ok else f"could not start {b['workflow']} (HTTP {st})")
                   + f" (does the job of: {b['replaces']}).")
    out += ["", "Free GitHub runner, free models, no Claude usage."]
    return "\n".join(out)[:3900]


def alerts(prev, results, now, repeat_hours=REPEAT_HOURS):
    """Which worlds to tell Akhil about now, and the new state. prev: {id: {status, since, alerted}}."""
    state, tell = {}, []
    for r in results:
        p = prev.get(r["id"], {"status": "ok", "since": None, "alerted": None})
        changed = r["status"] != p["status"]
        since = now.isoformat() if changed or not p.get("since") else p["since"]
        alerted = p.get("alerted")
        last = parse_ts(alerted) if alerted else None
        due = r["status"] != "ok" and (changed or last is None or now - last >= timedelta(hours=repeat_hours))
        if changed and r["status"] == "ok" and r["id"] in prev:
            tell.append(("back", r))
            alerted = None
        elif due:
            tell.append(("bad", r))
            alerted = now.isoformat()
        state[r["id"]] = {"status": r["status"], "since": since, "alerted": alerted}
    return tell, state


def lines_for(r):
    real = [t for lv, t in r["problems"] if lv != "info"]
    return real or [t for _, t in r["problems"]]


def format_alert(tell, now):
    out = [f"Kalpa worlds alert · {now.astimezone(IST):%a %d %b, %I:%M %p} IST", ""]
    for kind, r in tell:
        if kind == "back":
            out.append(f"✅ {r['name']} is working again.")
        else:
            out.append(f"{ICON[r['status']]} {r['name']}: " + "; ".join(lines_for(r)))
    out += ["", "Checked by GitHub Actions, no Claude needed. Full note every morning at 8:30."]
    return "\n".join(out)[:3900]


def format_daily(results, now):
    n = {s: sum(1 for r in results if r["status"] == s) for s in ICON}
    head = f"🌍 Kalpa worlds · {now.astimezone(IST):%a %d %b, %I:%M %p} IST"
    count = f"✅ {n['ok']} OK · ⚠️ {n['warn']} warning · ❌ {n['down']} down"
    out = [head, count, ""]
    for s in ("down", "warn"):
        for r in results:
            if r["status"] == s:
                out.append(f"{ICON[s]} {r['name']}: " + "; ".join(lines_for(r)))
    ok = [r["name"] for r in results if r["status"] == "ok"]
    if ok:
        out.append("✅ " + " · ".join(ok))
    notes = [t for r in results if r["status"] == "ok" for lv, t in r["problems"] if lv == "info"]
    if notes:
        out += ["", "Notes: " + "; ".join(notes)]
    out += ["", "Runs on GitHub Actions + the Oracle timer + free models. Works even when Claude usage is used up."]
    return "\n".join(out)[:3900]


# ---------- outside world ----------

def github_runs(repo, token, file):
    url = f"https://api.github.com/repos/{repo}/actions/workflows/{file}/runs?branch=main&per_page=30"
    hdr = {"Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {token}"} if token else {})}
    status, body = http(url, hdr, limit=20_000_000)  # each run is ~8 KB of JSON: a 200 KB cut broke the parse (18 Dec PR run)
    if status != 200:
        raise RuntimeError(f"GitHub API HTTP {status}")
    return json.loads(body).get("workflow_runs", [])


def github_dispatch(repo, token, workflow, inputs=None, post=None):
    """Start a workflow on main with GitHub's own token (workflow_dispatch is allowed from GITHUB_TOKEN). Returns HTTP status."""
    body = json.dumps({"ref": "main", **({"inputs": inputs} if inputs else {})}).encode()
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}/actions/workflows/{workflow}/dispatches", data=body,
                                 method="POST", headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                                                         "Content-Type": "application/json", "User-Agent": "kalpa-worlds-health"})
    if post:
        return post(req)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return 0


def private_chat(chat_id):
    return bool(chat_id) and not chat_id.startswith("-")  # "-..." = group or channel (the public deals channel)


def send(text, env, dry):
    tok, chat = env.get("TELEGRAM_BOT_TOKEN", ""), env.get("CEO_CHAT_ID", "1905524851")
    if dry or not tok:
        print(text + ("\n(dry run)" if dry else "\n(not sent: TELEGRAM_BOT_TOKEN not set)"))
        return True
    if not private_chat(chat):
        print("refusing to send: CEO_CHAT_ID is not a private chat", file=sys.stderr)
        return False
    data = json.dumps({"chat_id": chat, "text": text, "disable_web_page_preview": True}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data=data,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status == 200
    except Exception as e:
        print(f"telegram send failed: {type(e).__name__}", file=sys.stderr)  # never print the token
        return False


def main(argv):
    if "--gold-parse" in argv:  # stdin: the SSH lines; stdout: WORLDS_EXTRA JSON
        print(json.dumps({"gold": gold_from_ssh(sys.stdin.read())}))
        return 0
    if "--oracle-parse" in argv:  # stdin: key=value lines from the second Oracle server
        print(json.dumps(oracle_from_ssh(sys.stdin.read())))
        return 0
    mode = argv[argv.index("--mode") + 1] if "--mode" in argv else "check"
    state_file = argv[argv.index("--state") + 1] if "--state" in argv else os.path.join(ROOT, ".worlds-health-state.json")
    if mode not in ("check", "daily", "auto"):
        print("usage: worlds_health.py [--mode check|daily|auto] [--state FILE] [--dry-run]", file=sys.stderr)
        return 2
    dry, env, now = "--dry-run" in argv, dict(os.environ), datetime.now(timezone.utc)
    if "--now" in argv:  # tests
        now = parse_ts(argv[argv.index("--now") + 1])
    if mode == "auto":
        t = now.astimezone(IST)
        mode = "daily" if (t.hour, t.minute) >= (8, 30) and t.hour < 9 else "check"
    cfg = json.load(open(CONFIG, encoding="utf-8"))
    try:
        extra = json.loads(env.get("WORLDS_EXTRA") or "{}")
    except ValueError:
        extra = {}
    cache = {}

    def runs_for(f):
        if f not in cache:
            cache[f] = github_runs(env.get("GITHUB_REPOSITORY", "Akhilkanigicharla/kalpa-labs"), env.get("GITHUB_TOKEN", ""), f)
        return cache[f]

    results = run_checks(cfg, now, env, extra, runs_for)
    simulate = [argv[i + 1] for i, a in enumerate(argv) if a == "--simulate-fail"]  # test the backups: "world:label"
    for key in simulate:
        wid, label = key.split(":", 1)
        for w, r in zip(cfg["worlds"], results):
            for c in w["checks"]:
                if w["id"] == wid and c["label"] == label and (key, c) not in r["failed"]:
                    r["failed"].append((key, c)); r["problems"].append((c.get("level", "warn"), f"{label}: simulated failure"))
    for r in results:  # the run log shows every world, even when nothing is sent
        print(f"{r['status'].upper():5} {r['id']:7} " + ("; ".join(t for _, t in r["problems"]) or "all checks passed"))
    try:
        prev = json.load(open(state_file, encoding="utf-8"))
    except (OSError, ValueError):
        prev = {}
    tell, state = alerts({k: v for k, v in prev.items() if not k.startswith("_")}, results, now)
    today = now.astimezone(IST).strftime("%Y-%m-%d")
    state["_daily"] = prev.get("_daily", "")
    late = now.astimezone(IST).strftime("%H:%M") >= "09:30"
    if mode == "check" and late and prev.get("_daily") != today:  # backup for the morning note (the Claude CEO brief's job)
        print("morning note not sent yet today: sending it now (backup)")
        mode = "daily"
    due, state["_fails"] = plan_backups(prev.get("_fails", {}), results, now)
    if simulate:  # a test run only starts the backups it was asked to fake
        due = [(k, c) for k, c in due if k in simulate]
    done = []
    for key, c in due:
        b = c["backup"]
        st = 0 if dry else github_dispatch(env.get("GITHUB_REPOSITORY", "Akhilkanigicharla/kalpa-labs"), env.get("GITHUB_TOKEN", ""),
                                           b["workflow"], b.get("inputs"))
        print(f"backup {key}: start {b['workflow']} -> {'dry run' if dry else st}")
        done.append((key, c, 204 if dry else st))
    if done:
        send(format_backups(done, now), env, dry)
    if mode == "daily" and prev.get("_daily") == today:
        print(f"daily note already sent for {today}: nothing sent")
    elif mode == "daily":
        if send(format_daily(results, now), env, dry):
            state["_daily"] = today
    elif tell:
        send(format_alert(tell, now), env, dry)
    else:
        print("no change: nothing sent")
    json.dump(state, open(state_file, "w", encoding="utf-8"), indent=1)
    if env.get("GITHUB_STEP_SUMMARY"):
        with open(env["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write("```\n" + format_daily(results, now) + "\n```\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
