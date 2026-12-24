#!/usr/bin/env python3
"""The morning report: what got FINISHED overnight without anyone (24 Dec 2026, Akhil: "no task was completed while your
tokens were out"). A green run is not a finished task, so this counts only work that landed: changes the free builder merged,
drafts that passed their checks. When nothing landed, the first line says so, with the reason. Facts only, from git, the queue
files and GitHub's run list; no model writes it, so it can't invent progress. Private Telegram chat only.

Run: python3 00-hq/tools/night_report.py [--dry-run]   (night-report.yml, 08:15 IST, started by the Oracle timer)"""
import datetime as dt, glob, json, os, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "00-hq", "tools"))
from daily_brief import IST, private_chat  # noqa: E402

REPO = os.environ.get("GITHUB_REPOSITORY", "Akhilkanigicharla/kalpa-labs")
WORLDS = {"b1": "BotBhai", "b2": "Photo Studio and apps", "b3": "exam kits", "b4": "Tab Lifeboat", "b5": "Telugu Deals", "b6": "Ledger Peaks",
          "b7": "trading", "b8": "micro-apps", "hq": "HQ", "hq-site": "website", "kits-shop": "kit shop", "kits-tracker": "study tracker"}


def window(now):
    """9 PM IST yesterday (when the evening brief ends) until now."""
    n = now.astimezone(IST)
    return (n - dt.timedelta(days=1)).replace(hour=21, minute=0, second=0, microsecond=0), n


def when(s):
    """A queue time ("2026-12-24 05:10 IST" or an ISO UTC time) -> aware datetime, or None."""
    try:
        if str(s).endswith("IST"):
            return dt.datetime.strptime(s, "%Y-%m-%d %H:%M IST").replace(tzinfo=IST)
        return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def builder(items, start, end):
    def inside(s):
        t = when(s)
        return bool(t) and start <= t <= end
    merged = [i for i in items if i["status"] == "merged" and inside(i.get("merged_at"))]
    tried = [i for i in items if i["status"] in ("ready", "failed", "rejected") and i.get("last_try") and inside(i["last_try"])]
    waiting = sorted((i for i in items if i["status"] == "ready"), key=lambda i: i.get("priority", "P2"))
    return merged, tried, waiting


def plain_reason(why):
    low = (why or "").lower()
    for key, text in (("no free machine", "GitHub had no free machine to check it in time, so it goes again"), ("tests failed", "its tests did not pass"), ("no model answered", "every free model was used up or busy"),
                      ("no free reviewer", "no free model was left to review it"), ("review", "the second model refused it"),
                      ("checks failure", "the Kalpa quality checks failed"), ("out of scope", "it touched something only you decide"),
                      ("rules failure", "it broke a safety rule")):
        if key in low:
            return text
    return "the model's answer could not be used"


def drafts(before, after):
    """Task queues at 9 PM vs now -> (passed the checks, thrown out)."""
    ok = bad = 0
    for i, t in after.items():
        if t["status"] != before.get(i, {}).get("status"):
            ok += t["status"] in ("review", "done")
            bad += t["status"] == "rejected"
    return ok, bad


def queues(ref=None, root=ROOT):
    out = {}
    for f in sorted(glob.glob(os.path.join(root, "00-hq/tasks/*.json"))):
        rel = os.path.relpath(f, root)
        try:
            text = open(f, encoding="utf-8").read() if ref is None else subprocess.run(
                ["git", "show", f"{ref}:{rel}"], cwd=root, capture_output=True, text=True, check=True).stdout
            out.update({t["id"]: t for t in json.loads(text)})
        except (subprocess.CalledProcessError, ValueError):
            continue
    return out


def failed_jobs(runs):
    """Jobs on main whose newest run in the window is red (a red run that was fixed by a later one is not listed)."""
    newest = {}
    for r in sorted(runs, key=lambda r: r["created_at"]):
        if r.get("head_branch") == "main" and r.get("conclusion") in ("success", "failure", "timed_out"):
            newest[r["name"]] = r["conclusion"]
    return sorted(n for n, c in newest.items() if c != "success")


def name(i):
    return f"{i['title'].rstrip('.')} ({WORLDS.get(i.get('product'), i.get('product') or 'Kalpa')})"


def report(merged, tried, waiting, ok, bad, red, end):
    lines = [f"🌅 {len(merged)} task{'s' if len(merged) != 1 else ''} finished overnight, without you or Claude" if merged
             else "🌅 No build task was finished overnight"]
    lines += [f"✅ {name(i)}" for i in merged[:8]]
    if tried:
        lines += ["", "Tried, not finished:"] + [f"• {name(i)}: {plain_reason(i.get('why_status'))}" for i in tried[:5]]
    elif not merged:
        lines += ["", "The builder had nothing it could finish." if waiting else "The builder's work list was empty."]
    lines += ["", f"Team drafts: {ok} passed the checks, {bad} thrown out."]
    if red:
        lines += ["Jobs still failing: " + ", ".join(red[:6])]
    if waiting:
        lines += ["", "Next: " + "; ".join(name(i) for i in waiting[:3])]
    lines += ["", f"Merged means tested and saved in the code. Going live still follows your live rules. ({end:%d %b, %I:%M %p} IST)"]
    return "\n".join(lines)


def get_runs(start, token):
    url = f"https://api.github.com/repos/{REPO}/actions/runs?per_page=100&created=%3E{start.astimezone(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}"
    out = []
    for page in (1, 2, 3):
        req = urllib.request.Request(f"{url}&page={page}", headers={"Authorization": f"Bearer {token}", "User-Agent": "kalpa-night-report"})
        with urllib.request.urlopen(req, timeout=30) as r:
            got = json.load(r)["workflow_runs"]
        out += got
        if len(got) < 100:
            break
    return out


def main(argv):
    start, end = window(dt.datetime.now(dt.timezone.utc))
    with open(os.path.join(ROOT, "00-hq/autoship/queue.json"), encoding="utf-8") as f:
        merged, tried, waiting = builder(json.load(f)["items"], start, end)
    ref = subprocess.run(["git", "log", "-1", f"--until={start.isoformat()}", "--format=%H"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    ok, bad = drafts(queues(ref), queues()) if ref else (0, 0)
    tok = os.environ.get("GITHUB_TOKEN", "")
    text = report(merged, tried, waiting, ok, bad, failed_jobs(get_runs(start, tok)) if tok else [], end)
    chat, bot = os.environ.get("CEO_CHAT_ID", ""), os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if "--dry-run" in argv or not bot or not private_chat(chat):
        print(text)
        return 0
    req = urllib.request.Request(f"https://api.telegram.org/bot{bot}/sendMessage", data=json.dumps({"chat_id": chat, "text": text[:3900]}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=30).read()
    except OSError as e:  # never print the address: it holds the bot key
        print(f"telegram failed: {type(e).__name__}")
        return 1
    print("sent")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
