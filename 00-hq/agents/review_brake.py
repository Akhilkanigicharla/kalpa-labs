"""Repeat-draft brake (31 Dec 2026, second design). Measured that day: 383 drafts sat in status `review` (passed the
automatic checker, never read). 160 of marketing's 282 were old rounds that the swarm's rewrite had already replaced
(stage "...-old"); they are history, not work, and the brake ignores them so a rewrite round is never blocked.

It never pauses a team. With KL_REVIEW_BRAKE=1 the runner skips ONE fresh job, for this run only, when that same job
  1. already has a draft waiting unread (reason "unread"), or
  2. came back rejected the last two times it was finished (reason "failing"), or
  3. has a newest draft that is empty: under 500 characters, or it says twice that its files were not found ("empty").
Every other job of the team runs as before. P0 jobs always run, and so does a job already mid-way (a retry the checker
sent back, a draft held for a judge). Off by default: blank or 0 = off. No network, no writes, the queue is not changed.
"Same job" = the same id once a round (-r2) and a run date (-20261231) are taken off; a new week is a new job."""
import os
import re

KNOWLEDGE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "knowledge")
MISSING = re.compile(r"not found|could not find|no such file|not provided|cannot access|unable to (?:find|locate|access)", re.I)


def on(env=None):
    raw = str((os.environ if env is None else env).get("KL_REVIEW_BRAKE", "")).strip()
    return raw.isdigit() and int(raw) > 0  # "", "0", "off", "-1" are all off: the safe side is to keep drafting


def job(tid):
    """The job an id belongs to: M-b3-tracker-2026w52-reel-r3 -> M-b3-tracker-2026w52-reel; R-x-20261231 -> R-x."""
    return re.sub(r"-20\d{6}(?=$|-)", "", re.sub(r"-r\d+$", "", str(tid)))


def read_draft(task):
    try:
        with open(os.path.join(KNOWLEDGE, f"{task['id']}.md"), encoding="utf-8", errors="ignore") as fh:
            return fh.read()
    except OSError:
        return None  # no file to judge: say nothing about it


def empty(text):
    return text is not None and (len(text.strip()) < 500 or len(MISSING.findall(text)) >= 2)


def fresh(task):
    """A `todo` job nobody has started: the only kind the brake may skip."""
    return (task.get("status") == "todo" and task.get("priority") != "P0"
            and not task.get("tries") and not task.get("vigil_notes") and not task.get("held_draft"))


def replaced(task):
    """An old round the swarm's rewrite already replaced (swarm.rewrite marks the stage, a crew change marks the id)."""
    return str(task.get("stage") or "").endswith("-old") or str(task.get("id") or "").endswith("-old")


def why(task, queue, read=read_draft):
    """Why this fresh job is skipped this run: "unread", "failing", "empty", or None when it should run."""
    same = [t for t in queue if t is not task and not replaced(t) and job(t.get("id")) == job(task.get("id"))]
    if any(t.get("status") == "review" for t in same):
        return "unread"
    closed = sorted((t for t in same if t.get("status") in ("done", "rejected")), key=lambda t: t.get("updated") or "")
    if len(closed) >= 2 and all(t["status"] == "rejected" for t in closed[-2:]):
        return "failing"
    return "empty" if closed and empty(read(closed[-1])) else None


def held(queue, env=None, read=read_draft):
    """[(task, reason)] for the jobs skipped this run; [] when the brake is off."""
    if not on(env):
        return []
    return [(t, r) for t, r in ((t, why(t, queue, read)) for t in queue if fresh(t)) if r]


def runnable(queue, env=None, read=read_draft):
    """The queue the runner may pick from this run: everything except the skipped jobs (same objects, same order)."""
    stop = {id(t) for t, _ in held(queue, env, read)}
    return [t for t in queue if id(t) not in stop]


def hold_line(queue, world, env=None, read=read_draft):
    """One plain line naming the skipped jobs and why, or None when nothing is skipped."""
    out = held(queue, env, read)
    if not out:
        return None
    names = ", ".join(f"{t['id']} ({r})" for t, r in out[:5]) + (f" and {len(out) - 5} more" if len(out) > 5 else "")
    return (f"{world}: repeat-draft brake skipped {len(out)} job(s) this run: {names}. unread = the same job already "
            f"has an unread draft; failing = its last two drafts were rejected; empty = its last draft was empty. "
            f"Every other job runs (KL_REVIEW_BRAKE=0 switches this off)")
