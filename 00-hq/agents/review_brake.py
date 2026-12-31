"""Review-queue brake (31 Dec 2026). Measured that day: the 12 queues held 1,276 jobs and 383 of them were drafts in
status `review` (passed the automatic checker, waiting unread for a reviewer), 282 in marketing.json alone, while the
team drafted 8 to 25 more a day. A draft nobody reads costs tokens for nothing.

So: when a world's queue has more than KL_REVIEW_BRAKE drafts waiting (default 10; 0 = off), the runner starts no NEW
job for that world in this run. P0 jobs still run, and so does a job that is already mid-way (a retry of a draft the
checker sent back, or a draft held for a judge). Pure functions: no network, no file writes, the queue is never changed."""
import os

DEFAULT = 10


def limit(env=None):
    """How many unread drafts a world may have before fresh jobs wait. 0 = brake off. A bad value means the default."""
    raw = str((os.environ if env is None else env).get("KL_REVIEW_BRAKE", "")).strip()
    return int(raw) if raw.isdigit() else DEFAULT  # isdigit: "", "-1", "ten", "1.5" all fall back to the default


def waiting(queue):
    return sum(1 for t in queue if t.get("status") == "review")


def fresh(task):
    """A `todo` job nobody has started: the only kind the brake holds."""
    return (task.get("status") == "todo" and task.get("priority") != "P0"
            and not task.get("tries") and not task.get("vigil_notes") and not task.get("held_draft"))


def held(queue, env=None):
    """The jobs that wait this run ([] when the brake is off or the unread pile is within the limit)."""
    n = limit(env)
    return [t for t in queue if fresh(t)] if n and waiting(queue) > n else []


def runnable(queue, env=None):
    """The queue the runner may pick from this run: everything except the held jobs (same task objects, same order)."""
    stop = {id(t) for t in held(queue, env)}
    return [t for t in queue if id(t) not in stop]


def hold_line(queue, world, env=None):
    """One plain line saying why new jobs wait, or None when nothing is held."""
    n = len(held(queue, env))
    if not n:
        return None
    return (f"{world}: review brake on: {waiting(queue)} drafts wait for a reviewer (limit {limit(env)}), "
            f"so {n} new job(s) wait this run; P0 and retries still run (KL_REVIEW_BRAKE=0 switches this off)")
