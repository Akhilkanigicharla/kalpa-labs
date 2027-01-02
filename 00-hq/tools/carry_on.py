#!/usr/bin/env python3
"""Claude has stopped: say so, and keep the company moving (24 Dec 2026, Akhil: "I want our brain to run company when Claude is
out of token"). Runs with every heartbeat, about twice an hour. Claude's work shows up on GitHub as pushes and pull requests; on
24 Dec the longest daytime gap while it worked was 24 minutes, and the plan-limit stop was 64. After QUIET_MIN of nothing, with
Claude's jobs still open (00-hq/crew/open_work.py), the free builder is started at once instead of at its next slot, and Akhil
gets one short note on his private Telegram: what goes on, what waits. Once per stop. No model writes it.

Run: python3 00-hq/tools/carry_on.py [--dry-run]"""
import datetime as dt, json, os, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "00-hq", d) for d in ("tools", "crew", "autoship")]
import autoship as A  # noqa: E402
import agy_jobs, answers, bridge, director, handover, open_work, research_desk, review, review_asks  # noqa: E402
from daily_brief import IST, private_chat  # noqa: E402

REPO = os.environ.get("GITHUB_REPOSITORY", "Akhilkanigicharla/kalpa-labs")
QUIET_MIN, OLD_MIN = 40, 180   # after three hours it is old news: the morning report covers the night
DAY = (8, 22)                  # IST hours for a message; the builder is started at any hour


def api(path, token, body=None):
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/{path}", data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "User-Agent": "kalpa-carry-on"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or b"null")


def last_sign(events, owner):
    """When the owner's account last pushed, commented or touched a pull request; the free jobs act as github-actions[bot]."""
    times = [e["created_at"] for e in events if e["actor"]["login"] == owner and e["type"] != "WatchEvent"]
    return dt.datetime.fromisoformat(max(times).replace("Z", "+00:00")) if times else None


def decide(now, last, jobs, state):
    """-> (start the builder now?, send the note?)"""
    mine = [j for j in jobs if j["waits"] == "claude"]
    if not last or not mine or not QUIET_MIN <= (now - last).total_seconds() / 60 <= OLD_MIN:
        return False, False
    key = last.isoformat()
    return state.get("started_for") != key, state.get("told_for") != key and DAY[0] <= now.astimezone(IST).hour < DAY[1]


def note(last, jobs, queue, pol, day):
    count = {w: sum(j["waits"] == w for j in jobs) for w in open_work.WAITS}
    task = A.pick_next(queue, day, pol)
    ready = sum(i["status"] == "ready" and i.get("tries", 0) < 2 for i in queue["items"]) + count["builder"]
    lines = [f"🤖 Claude has stopped. Nothing from it since {last.astimezone(IST):%I:%M %p}.".replace("since 0", "since "), "", "Still going without it:"]
    lines += [f"• Free builder: {task['title'].rstrip('.')}" + (f", then {ready - 1} more" if ready > 1 else "")] if task else ["• Free builder: planning its next task"]
    lines += ["• Free teams: drafts and checks twice an hour" + (f", with {count['team']} of Claude's jobs" if count["team"] else "")]
    lines += ["", f"Saved for Claude: {count['claude']} job{'s' if count['claude'] != 1 else ''}, each with its next step"]
    lines += [f"• {j['title'].rstrip('.')}" for j in jobs if j["waits"] == "claude"][:4]
    if count["akhil"]:
        lines += ["", f"Waiting for you: {count['akhil']}"]
    return "\n".join(lines)


def send(text):
    chat, bot = os.environ.get("CEO_CHAT_ID", ""), os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not bot or not private_chat(chat):
        print("no private chat or bot key: not sent")
        return False
    req = urllib.request.Request(f"https://api.telegram.org/bot{bot}/sendMessage", data=json.dumps({"chat_id": chat, "text": text[:3900]}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=30).read()
    except OSError as e:  # never print the address: it holds the bot key
        print(f"telegram failed: {type(e).__name__}")
        return False
    return True


def main(argv):
    token, now, dry = os.environ.get("GITHUB_TOKEN", ""), dt.datetime.now(dt.timezone.utc), "--dry-run" in argv
    last = last_sign(api("events?per_page=100", token), REPO.split("/")[0])
    jobs, state = open_work.items(ROOT), open_work.files(ROOT, open_work.fetch(ROOT)).get(open_work.STATE, {})
    start, tell = decide(now, last, jobs, state)
    text = note(last, jobs, A.load(A.QUEUE, {"items": []}), A.load(A.POLICY), f"{now.astimezone(IST):%Y-%m-%d}") if last else "no sign of Claude in GitHub's list"
    print(f"last sign of Claude: {last}; {len(jobs)} open jobs; start builder: {start}; tell Akhil: {tell}")
    if dry:
        print(text)
        return 0
    try:   # Antigravity takes a few of the builder's jobs while it has room, and gives them back when it hasn't (agy_jobs.py)
        queue = {i["id"]: i["status"] for i in A.load(A.QUEUE, {"items": []})["items"]}
        print("Antigravity: " + ("; ".join(agy_jobs.run_route(
            ROOT, open_work, now, queue, lambda n: api(f"pulls/{int(n)}", token), A.control()["paused"])) or "nothing to move"))
    except (Exception, SystemExit) as e:   # a help, never a reason to stop the rest
        print(f"Antigravity: jobs not moved: {str(e)[:120]}")
    try:   # what came back from the last asks: a receipt, a job for Claude on every fault, one more ask where nothing was run (answers.py)
        print("Answers: " + ("; ".join(answers.run(ROOT, bridge, open_work, now, A.control()["paused"])) or "nothing new"))
    except (Exception, SystemExit) as e:
        print(f"Answers: not collected: {str(e)[:120]}")
    try:   # and reads Claude's riskiest open changes: the asks go in the shared inbox (review_asks.py)
        print("Second reads: " + ("; ".join(review_asks.run(ROOT, bridge, lambda p: api(p, token), review.risk, now, A.control()["paused"])) or "nothing to ask"))
    except (Exception, SystemExit) as e:
        print(f"Second reads: not asked: {str(e)[:120]}")
    try:   # Claude out of time: Antigravity is asked to take over its work, most urgent first; back again: the ask is taken back (handover.py)
        print("Handover: " + ("; ".join(handover.run(ROOT, bridge, now, last, A.control()["paused"])) or "nothing to hand over"))
    except (Exception, SystemExit) as e:
        print(f"Handover: not run: {str(e)[:120]}")
    try:   # R&D: one product a day, and its answers become checks for our own R&D team (research_desk.py)
        print("R&D: " + ("; ".join(research_desk.run(ROOT, bridge, open_work, now, A.control()["paused"])) or "nothing new"))
    except (Exception, SystemExit) as e:
        print(f"R&D: not run: {str(e)[:120]}")
    try:   # Brain Director: money-first simultaneous Claude <-> Antigravity intake, pairing, cross-review & stall alerts (director.py)
        pulls = api("pulls?state=open&sort=updated&direction=desc&per_page=50", token)
        print("Director: " + ("; ".join(director.run(ROOT, bridge, open_work, now, pulls=pulls, paused=A.control()["paused"])) or "nothing to route"))
    except (Exception, SystemExit) as e:
        print(f"Director: not run: {str(e)[:120]}")
    key, new = last.isoformat() if last else "", {}
    if start and not A.control()["paused"]:
        busy = [r for s in ("queued", "in_progress") for r in api(f"actions/workflows/autoship.yml/runs?branch=main&status={s}", token)["workflow_runs"]]
        if not busy:
            api("actions/workflows/autoship.yml/dispatches", token, {"ref": "main", "inputs": {"mode": "build"}})
        print("the builder is already at work" if busy else "started the builder")
        new["started_for"] = key
    if tell and send(text):
        new["told_for"] = key
    if new:
        open_work.write(ROOT, open_work.STATE, lambda old: {**(old or {}), **new}, "open work: Claude stopped, the builder carries on")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
