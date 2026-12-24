"""The brain's service loop (systemd runs `brain.py serve`).

24 Dec 2026, Akhil: the brain is "getting very slow response". Before, one loop did everything in turn: the minute jobs
(heal, watch, plan, report, Notion), then four Telegram reads 15 s apart, so a question waited up to 15 s, and behind a
plan or a knowledge refresh for minutes. Now the main thread reads Telegram every 3 s and answers at once, and the
minute jobs run on their own thread. State saves are locked (brain.State.save)."""
import threading
import time
from datetime import timedelta

from util import iso, now_utc, parse_ts, redact


def _backoff(errors):
    return min(600, 15 * 2 ** min(errors, 5))


def jobs(b, stop, every=60):
    errors = 0
    while not stop.is_set():
        try:
            b.tick()
            errors = 0
        except Exception as e:  # keep running; systemd restarts the process if it dies
            errors += 1
            b.st.log("error", what="jobs", why=f"{type(e).__name__} {redact(str(e))[:160]}")
        stop.wait(_backoff(errors) if errors else every)


def serve(b, read_every=3, stop=None, rounds=None):
    """rounds: only for tests (stop after that many reads)."""
    started = parse_ts(b.st.d["last"].get("started"))
    if not started or now_utc() - started > timedelta(hours=6):  # no hello spam if systemd restarts it
        b.say("🧠 Kalpa brain is running in this bot. Type a question, or /help.")
    b.st.d["last"]["started"] = iso(now_utc())
    b.st.save()
    stop = stop or threading.Event()
    worker = threading.Thread(target=jobs, args=(b, stop), name="brain-jobs", daemon=True)
    worker.start()
    errors, n = 0, 0
    while not stop.is_set() and (rounds is None or n < rounds):
        n += 1
        try:
            if b.tgc:  # the serverless front hands over what Akhil sent once a minute
                b.sync()
                stop.wait(60)
            elif b.bot:
                b.poll()
                stop.wait(read_every)
            else:
                stop.wait(60)
            errors = 0
        except Exception as e:
            errors += 1
            b.st.log("error", what="chat loop", why=f"{type(e).__name__} {redact(str(e))[:160]}")
            stop.wait(_backoff(errors))
    stop.set()
    return worker
