#!/usr/bin/env python3
"""Agents heartbeat (A446, widened 10 Dec 2026): decides whether Akhil gets a Telegram about the free agent team.

Three alarms, plain words, one message:
  1. stale   - no green `agents` run for more than STALE_MIN minutes (always sent: the team has stopped);
  2. failed  - the `agents` run that just finished failed (sent at most once per QUIET_H hours);
  3. models  - MODEL_TASKS or more queued tasks got "no model answered" in the last FRESH_H hours, i.e. every free
               provider refused at once (sent at most once per QUIET_H hours).
A run that finishes green while the queues are empty is healthy, not an alarm.

Standard library only. Exit 0 = healthy (nothing printed), 1 = alert text printed on stdout.
Run: python3 00-hq/tools/heartbeat.py --now ISO --last-success ISO [--last-alert ISO] [--conclusion failure] [--tasks DIR]
"""
import glob, json, os, sys
from datetime import datetime, timezone

STALE_MIN = 180
QUIET_H = 6
FRESH_H = 3
MODEL_TASKS = 2
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def ts(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


def model_failures(folder, now):
    """Worlds whose tasks got no answer from any free model within FRESH_H hours."""
    hits = []
    for f in sorted(glob.glob(os.path.join(folder, "*.json"))):
        try:
            rows = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for t in rows if isinstance(rows, list) else []:
            if not isinstance(t, dict) or t.get("last_error") != "no model answered" or t.get("status") != "todo":
                continue
            u = ts(t.get("updated"))
            if u and (now - u).total_seconds() <= FRESH_H * 3600:
                hits.append(os.path.basename(f)[:-5])
    return hits


def decide(now, last_success, last_alert=None, conclusion="", tasks_dir=None):
    lines, quiet = [], last_alert is not None and (now - last_alert).total_seconds() < QUIET_H * 3600
    age = int((now - last_success).total_seconds() // 60) if last_success else None
    if age is None or age > STALE_MIN:
        lines.append("⚠️ Kalpa agents have not finished a green run for "
                     + (f"{age} min" if age is not None else "a long time")
                     + ". Check GitHub → Actions → agents.")
    if not quiet and conclusion == "failure":
        lines.append("⚠️ The last Kalpa agents run failed. Open GitHub → Actions → agents to see which world.")
    hits = model_failures(tasks_dir or os.path.join(ROOT, "00-hq/tasks"), now)
    if not quiet and len(hits) >= MODEL_TASKS:
        lines.append(f"⚠️ No free model answered {len(hits)} agent tasks in the last {FRESH_H} h "
                     f"({', '.join(sorted(set(hits)))}). Groq, OpenRouter and Gemini may all be at their daily limit or down.")
    return lines


def arg(argv, name, default=""):
    return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else default


def main(argv):
    now = ts(arg(argv, "--now")) or datetime.now(timezone.utc)
    lines = decide(now, ts(arg(argv, "--last-success")), ts(arg(argv, "--last-alert")),
                   arg(argv, "--conclusion"), arg(argv, "--tasks") or None)
    if lines:
        print("\n".join(lines))
        return 1
    print("healthy", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
