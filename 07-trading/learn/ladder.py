"""A630: the chooser. Moves a rule up or down by fixed limits; nobody has to be asked for the demo, nothing here can reach real money.

tested -> shadow (no orders, live prices) -> demo (0.01 lot) -> dropped. A dropped rule never comes back.
The loop writes demo-candidates.json; the gold bot task owns the EA and the demo and reads it (README.md, "Hand-over")."""
from __future__ import annotations

import numpy as np

LIMITS = {
    "shadow_up_pass": dict(trades=20, net_r=0.0),        # passed the judge: 20 live-price trades, not losing after real costs
    "shadow_up_watch": dict(trades=60, net_r=5.0, t=2.0),  # good but not proven for the number of tries: needs far more
    "shadow_drop": dict(net_r=-6.0, days=120),           # 6R lost, or no promotion after 120 days
    "demo_lot": 0.01,                                    # smallest size, whatever the test says
    "demo_max_rules": 3,                                 # learned rules on the demo at the same time
    "demo_open_risk_pct": 0.50,                          # of all learned rules together, inside the bot's 2% cap
    "demo_drop": dict(net_r=-5.0, after=20, one_trade_r=-1.5),  # 5R lost; or losing after 20 trades; or one loss over 1.5R (bad fill)
    "real_money": False,                                 # only Akhil can ask for that, and not in this file
}


def _sum(rs):
    rs = np.asarray(rs, float); n = len(rs)
    return n, float(rs.sum()) if n else 0.0, float(rs.mean() / (rs.std(ddof=1) / np.sqrt(n))) if n > 2 and rs.std(ddof=1) > 0 else 0.0


def shadow_step(verdict: str, rs: list, days: int) -> tuple:
    """-> (stage, why) for a rule in the shadow run. rs: net R of its closed shadow trades."""
    n, net, t = _sum(rs); d = LIMITS["shadow_drop"]
    if net <= d["net_r"]:
        return "dropped", f"shadow run lost {net:.1f}R over {n} trades"
    up = LIMITS["shadow_up_pass" if verdict == "pass" else "shadow_up_watch"]
    if n >= up["trades"] and net >= up["net_r"] and t >= up.get("t", -99):
        return "ready", f"shadow run {net:+.1f}R over {n} trades"
    if days > d["days"]:
        return "dropped", f"not proven after {days} days ({n} trades, {net:+.1f}R)"
    return "shadow", f"{n} trades, {net:+.1f}R so far"


def demo_step(rs: list) -> tuple:
    """-> (stage, why) for a rule trading on the demo. rs: net R of its real demo trades."""
    n, net, _ = _sum(rs); d = LIMITS["demo_drop"]
    if n and min(rs) <= d["one_trade_r"]:
        return "dropped", f"one trade lost {min(rs):.1f}R, more than its stop allows"
    if net <= d["net_r"]:
        return "dropped", f"lost {net:.1f}R over {n} demo trades"
    if n >= d["after"] and net < 0:
        return "dropped", f"still losing after {n} demo trades ({net:.1f}R)"
    return "demo", f"{n} demo trades, {net:+.1f}R"


def pick_for_demo(ladder: dict) -> list:
    """Rules to hand over now: those already on the demo stay, the best 'ready' ones fill the free places."""
    on = [k for k, v in ladder.items() if v["stage"] == "demo"]; free = LIMITS["demo_max_rules"] - len(on)
    ready = sorted((k for k, v in ladder.items() if v["stage"] == "ready"), key=lambda k: -ladder[k].get("shadow_net_r", 0.0))
    return on + ready[: max(0, free)]
