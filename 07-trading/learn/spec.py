"""A630: the fixed template an idea must fit before the gold learning loop tests it (25 Dec 2026).

An idea is data, never code: one trigger, up to 3 filters, a stop, a lock and an own exit, each number taken from a short
fixed list. Whatever a paper, a web page or a free model writes, only a rule that passes clean() is ever tested, so nothing
that was read can run. Akhil's rule is part of the template: every lock moves the stop to entry plus costs at +0.5R, the
stop never moves back, and a losing trade ends only at its stop."""
from __future__ import annotations

import copy
import hashlib
import json
import random

TFS = ["M15", "M30", "H1", "H4", "D1"]
SIDES = ["both", "buy", "sell"]
MODE = ["follow", "fade"]
HTF = ["H1", "H4", "D1"]
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]
TRIGGERS = {
    "breakout": {"n": [10, 20, 30, 40, 55, 80, 100, 150, 200]},
    "ma_cross": {"fast": [5, 8, 10, 13, 20, 30, 50], "slow": [20, 30, 50, 80, 100, 150, 200]},
    "rsi": {"n": [2, 3, 4, 7, 10, 14, 21], "level": [5, 10, 15, 20, 25, 30, 35, 40]},
    "band": {"n": [10, 20, 30, 50], "k": [1.0, 1.5, 2.0, 2.5, 3.0], "mode": MODE},
    "prior_level": {"period": ["day", "week"], "mode": MODE},
    "session_break": {"start": list(range(24)), "length": [1, 2, 3, 4, 6, 8], "window": [2, 4, 6, 8, 12], "mode": MODE},
    "streak": {"n": [2, 3, 4, 5, 6], "mode": MODE},
    "big_bar": {"k": [1.0, 1.5, 2.0, 2.5, 3.0], "mode": MODE},
    "inside_break": {},
    "momentum": {"n": [5, 10, 20, 40, 60, 120, 250]},
    "clock": {"hour": list(range(24))},
}
FILTERS = {
    "trend": {"tf": HTF, "n": [20, 50, 100, 200]},
    "against_trend": {"tf": HTF, "n": [20, 50, 100, 200]},
    "momentum": {"tf": HTF, "n": [5, 10, 20, 60, 120, 250]},
    "adx": {"tf": HTF, "side": ["above", "below"], "level": [15, 20, 25, 30]},
    "vol_rank": {"side": ["above", "below"], "level": [0.2, 0.3, 0.5, 0.7, 0.8]},
    "hours": {"start": list(range(24)), "length": [2, 3, 4, 6, 8, 10, 12]},
    "weekday": {"skip": DAYS},
    "rsi_side": {"n": [7, 14, 21], "level": [50, 55, 60, 65]},
    "candle": {},
}
STOPS = [0.75, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0]             # times ATR(14) of the rule's own timeframe
LOCKS = ["A", "C", "D"]                                  # sim.EXITS: all three start with entry + costs at +0.5R
EXITS = {"time": {"bars": [3, 6, 12, 24, 48, 96]}, "channel": {"n": [5, 10, 20]}, "none": {}}
MAX_FILTERS = 3


def _snap(v, allowed):
    """Nearest allowed number, or the exact allowed word; None when it cannot be read."""
    if isinstance(allowed[0], str):
        return next((a for a in allowed if str(v).strip().lower()[:len(a)] == a.lower()), None)
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    if x != x or abs(x) > 1e6:
        return None
    return min(allowed, key=lambda a: abs(a - x))


def _part(raw, menu):
    if not isinstance(raw, dict) or raw.get("type") not in menu:
        return None
    out = {"type": raw["type"]}
    for k, allowed in menu[raw["type"]].items():
        v = _snap(raw.get(k), allowed)
        if v is None:
            return None
        out[k] = v
    return out


def clean(raw) -> dict | None:
    """A rule in the template, every number snapped onto its list, or None. Unknown keys are dropped."""
    if not isinstance(raw, dict):
        return None
    trig = _part(raw.get("trigger"), TRIGGERS); own = _part(raw.get("exit") or {"type": "none"}, EXITS)
    tf, side = raw.get("tf"), raw.get("side", "both"); stop = _snap(raw.get("stop_atr"), STOPS); fl = raw.get("filters") or []
    if trig is None or own is None or tf not in TFS or side not in SIDES or stop is None or not isinstance(fl, list) or len(fl) > MAX_FILTERS:
        return None
    fl = [_part(f, FILTERS) for f in fl]
    if any(f is None for f in fl) or len({f["type"] for f in fl}) != len(fl):
        return None
    if trig["type"] == "ma_cross" and trig["fast"] >= trig["slow"]:
        return None
    if trig["type"] == "clock" and side == "both":       # a clock has no direction of its own
        return None
    if tf in ("H4", "D1") and trig["type"] in ("clock", "session_break"):
        return None
    if tf == "D1" and any(f["type"] == "hours" for f in fl):
        return None
    lock = raw.get("lock", "A")
    return {"tf": tf, "side": side, "trigger": trig, "filters": sorted(fl, key=lambda f: f["type"]), "stop_atr": stop,
            "lock": lock if lock in LOCKS else "A", "exit": own}


def key(s: dict) -> str:
    return hashlib.sha256(json.dumps(s, sort_keys=True).encode()).hexdigest()[:12]


def neighbours(s: dict) -> list:
    """Every rule one step away in one number (words stay as they are): a real effect does not vanish one step away."""
    out = []

    def steps(get, put, allowed):
        if isinstance(allowed[0], str):
            return
        i = allowed.index(get(s))
        for j in (i - 1, i + 1):
            if 0 <= j < len(allowed):
                t = copy.deepcopy(s); put(t, allowed[j]); t = clean(t)
                if t and key(t) != key(s):
                    out.append(t)
    for part, menu in (("trigger", TRIGGERS), ("exit", EXITS)):
        for k, allowed in menu[s[part]["type"]].items():
            steps(lambda q, p=part, k=k: q[p][k], lambda q, v, p=part, k=k: q[p].__setitem__(k, v), allowed)
    for n, f in enumerate(s["filters"]):
        for k, allowed in FILTERS[f["type"]].items():
            steps(lambda q, n=n, k=k: q["filters"][n][k], lambda q, v, n=n, k=k: q["filters"][n].__setitem__(k, v), allowed)
    steps(lambda q: q["stop_atr"], lambda q, v: q.__setitem__("stop_atr", v), STOPS)
    return out


def mixed(rng: random.Random) -> dict:
    """One rule put together at random from the template (no reading behind it): the machine's own search."""
    while True:
        t = rng.choice(list(TRIGGERS)); fs = rng.sample(list(FILTERS), rng.choice([0, 1, 1, 2, 2, 3])); e = rng.choice(list(EXITS))
        s = clean({"tf": rng.choice(TFS), "side": rng.choice(["both", "both", "buy", "sell"]), "stop_atr": rng.choice(STOPS), "lock": rng.choice(LOCKS),
                   "trigger": {"type": t, **{k: rng.choice(v) for k, v in TRIGGERS[t].items()}},
                   "filters": [{"type": f, **{k: rng.choice(v) for k, v in FILTERS[f].items()}} for f in fs],
                   "exit": {"type": e, **{k: rng.choice(v) for k, v in EXITS[e].items()}}})
        if s:
            return s


def words(s: dict) -> str:
    """The rule in one plain line for the daily page."""
    def one(p):
        return p["type"].replace("_", " ") + "".join(f" {k} {v}" for k, v in p.items() if k != "type")
    f = "; only if " + ", ".join(one(x) for x in s["filters"]) if s["filters"] else ""
    return f"{s['tf']} {s['side']}: {one(s['trigger'])}{f}; stop {s['stop_atr']}x ATR; lock {s['lock']}; exit {one(s['exit'])}"


def menu_text() -> str:
    """The template as the free model sees it."""
    return json.dumps({"tf": TFS, "side": SIDES, "trigger (pick one type)": TRIGGERS, f"filters (0 to {MAX_FILTERS})": FILTERS,
                       "stop_atr": STOPS, "lock": LOCKS, "exit (pick one type)": EXITS})
