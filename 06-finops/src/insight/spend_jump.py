"""Explain a jump in AI spend for one day versus recent history.

explain(rows, day) compares the total of `day` with the average total of the
up to 7 earlier days that have data, and names the model+team pair that drove
the change. Rows with a negative, missing or non-number usd (bool included)
are ignored and counted in 'skipped'.
"""
from __future__ import annotations

import re
from datetime import datetime

_DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _is_number(value):
    """Real number: int or float, but never a bool."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _parse_day(day):
    """Return the day string if it is a real YYYY-MM-DD date, else None."""
    if not isinstance(day, str) or not _DAY_RE.match(day):
        return None
    try:
        datetime.strptime(day, "%Y-%m-%d")
    except ValueError:
        return None
    return day


def explain(rows, day):
    day = _parse_day(day)
    if day is None:
        raise ValueError(f"day must be a real YYYY-MM-DD date, got {day!r}")

    skipped = 0
    daily = {}        # day string -> total usd of valid rows
    pair_daily = {}   # (model, team) -> {day string -> usd}
    for row in rows:
        usd = row.get("usd") if isinstance(row, dict) else None
        if not _is_number(usd) or usd < 0:
            skipped += 1
            continue
        rday = row.get("day")
        if not isinstance(rday, str):
            continue
        daily[rday] = daily.get(rday, 0) + usd
        key = (row.get("model"), row.get("team"))
        pair_daily.setdefault(key, {})
        pair_daily[key][rday] = pair_daily[key].get(rday, 0) + usd

    total = daily.get(day, 0)

    # Up to 7 earlier days that have data, most recent first.
    earlier = sorted(d for d in daily if isinstance(d, str) and d < day)[-7:]
    usual = sum(daily[d] for d in earlier) / len(earlier) if earlier else 0

    change_pct = round((total - usual) / usual * 100) if usual else None

    # Driver: pair with the biggest rise over its own earlier-day average.
    driver = None
    if earlier:
        best_key = None
        best_rise = None
        for key, pdays in pair_daily.items():
            day_total = pdays.get(day, 0)
            avg = sum(pdays.get(d, 0) for d in earlier) / len(earlier)
            rise = day_total - avg
            if best_rise is None or rise > best_rise:
                best_key, best_rise = key, rise
        if best_key is not None:
            driver = {"model": best_key[0], "team": best_key[1],
                      "extra": best_rise}

    if not earlier:
        sentence = f"Not enough history yet to say if {day} is unusual."
    elif change_pct is None:
        sentence = f"{day} cost {total:.2f}, about the usual {usual:.2f}."
    elif abs(change_pct) <= 10:
        sentence = f"{day} cost {total:.2f}, about the usual {usual:.2f}."
    elif change_pct > 0:
        sentence = (f"{day} cost {total:.2f}, {change_pct}% above the usual "
                    f"{usual:.2f}. Most of the rise is {driver['model']} in "
                    f"{driver['team']} ({driver['extra']:+.2f}).")
    else:
        sentence = (f"{day} cost {total:.2f}, {abs(change_pct)}% below the "
                    f"usual {usual:.2f}. Most of the drop is {driver['model']} "
                    f"in {driver['team']} ({driver['extra']:+.2f}).")

    return {"total": total, "usual": usual, "change_pct": change_pct,
            "driver": driver, "sentence": sentence, "skipped": skipped}
