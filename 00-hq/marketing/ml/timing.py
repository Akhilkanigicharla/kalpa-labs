#!/usr/bin/env python3
"""Kaal, the timing agent: a Thompson-sampling bandit that learns the best posting time per platform (stdlib).

Arms: weekday/weekend x five 3-hour waking blocks in IST (posts go out at :45 of the middle hour, away from the fixed
08:30 / 19:30 note slots). Each arm keeps a Beta(successes, failures) belief. A success is a post that beat that platform's
own 30-day median engagement rate (results come from learner.py). Russo et al. 2018 tutorial; Chapelle & Li 2011.

Priors: Beta(2,2) everywhere, +2 successes on the slots that two or more large studies agree on (Sprout Social ~2B
engagements, Hootsuite 1M+ posts, Buffer ~10M posts; all report the account's own local time, so they are weak priors for
IST). Bluesky has one study only (+1). Telegram has none (flat).
No data, no change: until a platform has its own results, Kaal returns None and the calendar's time stays as it is, because
random times without feedback would add noise and teach nothing.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import random

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
STATE = os.path.join(ROOT, "00-hq", "knowledge", "marketing", "ml", "timing.json")
BLOCKS = {"07-10": "08:45", "10-13": "11:45", "13-16": "14:45", "16-19": "17:45", "19-22": "20:45"}
PLATFORMS = ("telegram", "instagram", "facebook", "threads", "bluesky")
BOOST = {  # (day type, block): extra prior successes
    "instagram": {("weekday", "13-16"): 2, ("weekday", "16-19"): 2},
    "facebook": {("weekday", "07-10"): 2, ("weekday", "10-13"): 2},
    "threads": {("weekday", "07-10"): 2, ("weekday", "10-13"): 2},
    "bluesky": {("weekend", "13-16"): 1, ("weekend", "16-19"): 1, ("weekday", "19-22"): 1},
    "telegram": {},
}


def daytype(day: dt.date) -> str:
    return "weekend" if day.weekday() >= 5 else "weekday"


def arm(dtype: str, block: str) -> str:
    return f"{dtype}|{block}"


def prior(platform: str) -> dict:
    return {arm(t, b): [2.0 + BOOST.get(platform, {}).get((t, b), 0), 2.0] for t in ("weekday", "weekend") for b in BLOCKS}


def load(path: str = STATE) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            st = json.load(f)
    except (OSError, ValueError):
        st = {}
    st.setdefault("arms", {})
    st.setdefault("results", {})
    for p in PLATFORMS:
        st["arms"].setdefault(p, prior(p))
        st["results"].setdefault(p, 0)
    return st


def save(st: dict, path: str = STATE) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(st, f, indent=1, sort_keys=True)
        f.write("\n")


def block_of(hour: int) -> str | None:
    for b in BLOCKS:
        lo, hi = map(int, b.split("-"))
        if lo <= hour < hi:
            return b
    return None


def update(st: dict, platform: str, posted_ist: dt.datetime, success: bool) -> bool:
    """Count one post's result; posts outside the waking blocks are ignored. Returns whether it counted."""
    b = block_of(posted_ist.hour)
    if platform not in st["arms"] or not b:
        return False
    a = st["arms"][platform][arm(daytype(posted_ist.date()), b)]
    a[0 if success else 1] += 1.0
    st["results"][platform] = st["results"].get(platform, 0) + 1
    return True


def choose(st: dict, platform: str, day: dt.date, rng: random.Random | None = None, min_results: int = 1) -> str | None:
    """HH:MM for today's post on this platform, or None while the platform has no results of its own."""
    if st["results"].get(platform, 0) < min_results:
        return None
    rng = rng or random.Random()
    dtype = daytype(day)
    draws = {b: rng.betavariate(*st["arms"][platform][arm(dtype, b)]) for b in BLOCKS}
    return BLOCKS[max(draws, key=draws.get)]


def means(st: dict, platform: str) -> dict:
    return {k: round(a / (a + b), 3) for k, (a, b) in st["arms"][platform].items()}


def plan(day: dt.date, channels: list[str], days: int = 3, path: str = STATE, out: str | None = None, rng=None) -> dict:
    """Times for the swarm's campaign slot for the next days (the first channel with its own results decides; else none,
    and the autopilot keeps the calendar time). Read by autopilot.slot_time()."""
    st = load(path)
    by_date, who = {}, {}
    for n in range(1, days + 1):
        d = day + dt.timedelta(days=n)
        pick = next(((c, t) for c in channels if (t := choose(st, c, d, rng))), None)
        if pick:
            by_date[d.isoformat()], who[d.isoformat()] = pick[1], pick[0]
    res = {"made": day.isoformat(), "by_date": by_date, "decided_by": who,
           "note": "A day missing here keeps the calendar time (no results yet for these channels)."}
    target = out or os.path.join(os.path.dirname(path), "slot_times.json")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
        f.write("\n")
    return res


def main(argv=None):
    import argparse
    import sys
    ap = argparse.ArgumentParser(description="Kaal timing bandit: plan the campaign slot times")
    ap.add_argument("--channels", default="telegram,instagram,facebook,threads,bluesky")
    ap.add_argument("--date")
    a = ap.parse_args(argv)
    day = dt.date.fromisoformat(a.date) if a.date else dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date()
    res = plan(day, [c for c in a.channels.split(",") if c in PLATFORMS])
    print("kaal:", json.dumps(res["by_date"]) if res["by_date"] else "no results yet; calendar times kept")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
