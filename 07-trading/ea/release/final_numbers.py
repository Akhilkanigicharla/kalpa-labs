"""A431: the one set of numbers for the final bot. Every figure in the release README and in the E8 preset headers comes
from here: the v1.0 trades replayed minute by minute (research/exits.py, no new rule), the final simulator (E8 daily profit
cap removal, funded stage with payouts, the EA's 2% open-risk cap, a 0.01 lot cannot be halved).
Usage (from 07-trading): python3 ea/release/final_numbers.py /tmp/gold_m1_stitched_srv.parquet /tmp/mq/5m"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
VERSION = "1.0.1"
OUT = ROOT / "reports" / f"release-v{VERSION}-numbers.json"
TRADES = ROOT / "research" / "validation" / f"release-v{VERSION}-trades.csv"
HISTORY = [  # (where, figure shown, why it differs from the final number)
    ("A419/A420 (5 Dec)", "+13.2R a year", "trade list as first simulated; years counted 2009-2026 including the part year 2009"),
    ("A422 (6 Dec)", "$1,696 mean paid on $100K", "no open-risk cap in the simulator; trade list as first simulated"),
    ("A426, A429 (6 Dec)", "$1,433 mean paid on $100K", "starts only from 2012 (the ML needed two years of trades to learn from)"),
    ("A430 (6 Dec)", "$1,661 mean paid on $100K", "same engine as the final numbers; this file is that run, saved once"),
]


def challenge(t: pd.DataFrame, risk: float) -> dict:
    import brain_v3 as V
    import e8_account as E
    import e8_funded as F
    ar = F.arrays(t); one = t.sort_values("t_in").usd_001_one.values; st = [int(x.timestamp()) for x in E.starts(pd.DatetimeIndex(t.t_in), V.FIRST, V.LAST)]
    c = pd.DataFrame([F.simulate(*ar[:4], s0, E.SIZE, risk, ar[4], False, 0.04, V.NO_LIMIT, 60, True, False, 2.0, one) for s0 in st])
    d = c[c.outcome == "pass"].days
    return dict(starts=len(st), passed=int((c.outcome == "pass").sum()), failed=int((c.outcome == "fail").sum()), idle=int((c.outcome == "idle").sum()), median_days=float(d.median()))


def main(m1: str, m5: str) -> int:
    import exits as X
    import forecast_brain as FB
    import live_gates as L
    t = pd.read_csv(X.ALL, parse_dates=["t_in", "t_out"]); t = t[t.strategy.isin(X.SESSION)].sort_values("t_in").reset_index(drop=True)
    b = X.rewalk(L.load(m1), t, None, FB.load5(m5)); b.assign(r=b.r.round(4)).to_csv(TRADES, index=False)
    s = X.summary(b)
    res = dict(version=VERSION, trades_file=TRADES.name, backtest={k: v for k, v in s.items() if not k.startswith("f")}, funded_100k_050=s["f100k_050"], funded_10k_030=s["f10k_030"],
               challenge_10k_030=challenge(b, 0.30), challenge_10k_050=challenge(b, 0.50), first_trade=str(b.t_in.min()), last_trade=str(b.t_in.max()),
               history=[dict(where=a, shown=f, why=w) for a, f, w in HISTORY])
    OUT.write_text(json.dumps(res, indent=1, default=float)); print(json.dumps({k: res[k] for k in ("backtest", "challenge_10k_030", "challenge_10k_050")}, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
