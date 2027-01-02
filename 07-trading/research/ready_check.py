"""A647: is the gold formula ready for real money? Small accounts at the 2% limit, what one month can look like, and how many trades a proof needs. Reads the trade list of fourteen.py.
Usage: ready_check.py formula-trades.csv. Simulated, research only: no server, no orders, not investment advice."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE / "validation")]
import all_asks as A  # noqa: E402
import gold3s as G  # noqa: E402
import gq_sim as Q  # noqa: E402

say = A.say; KEEP = ("trades", "real_wins", "tiny_wins", "losers", "profit", "worst_drop", "skipped")


def main(path):
    q = pd.read_csv(path, parse_dates=["t_in", "end", "day", "safe"]); A.DAYS = pd.bdate_range("2013-01-01", "2026-12-11"); ti = pd.DatetimeIndex(q.t_in); w = {"formula": q.w.values, "formula with the final brain": q.w.values * q.brain.values}
    k = (ti >= "2025-01-01") & (q.w > 0); d = q.risk_px[k]; say("STOP distance of the formula since January 2025, dollars an ounce = dollars at risk with 0.01 lot", dict(signals=int(k.sum()), smallest=round(float(d.min()), 1), quarter=round(float(d.quantile(.25)), 1), middle=round(float(d.median()), 1), three_quarters=round(float(d.quantile(.75)), 1), biggest=round(float(d.max()), 1)))
    say("SHARE of these signals that 0.01 lot can take inside 2% of the account", {f"${a:,}": round(float((d <= .02 * a).mean()), 3) for a in (120, 300, 500, 1000, 2000, 3000, 5000, 10000)})
    for nm, x in w.items():
        for eq in (120.0, 500.0, 1000.0, 2000.0, 3000.0, 5000.0, 10000.0): r = A.judge(q.drop(columns=["w", "brain"]), x, eq); say(f"ACCOUNT ${eq:,.0f} | {nm}", {p: {c: r[p][c] for c in KEEP} for p in ("2018-2024", "2025-2026")})
        t, *_ = G.money(q.drop(columns=["w", "brain"]), x, 10000.0); t = t[t.why == ""]; u = t.groupby(pd.DatetimeIndex(t.t_out).normalize()).usd.sum().reindex(pd.bdate_range("2018-01-01", "2026-12-11")).fillna(0.0); m = u.rolling(21).sum().dropna(); y = u.rolling(63).sum().dropna()
        say(f"ANY MONTH and any 3 months since 2018 on $10,000 | {nm}", {n: dict(losing=round(float((z < 0).mean()), 2), bad_1_in_20=round(float(z.quantile(.05))), middle=round(float(z.median())), good_1_in_20=round(float(z.quantile(.95))), worst=round(float(z.min()))) for n, z in (("21 trading days", m), ("63 trading days", y))})
        v = (q.net * x)[(x > 0) & (ti >= "2018-01-01")]; say(f"TRADES NEEDED before the real record can tell this edge from zero (95%, one side, half the time) | {nm}", dict(average=round(float(v.mean()), 4), swing=round(float(v.std()), 3), trades=int((1.645 * v.std() / v.mean()) ** 2), a_week=round(float(len(v) / ((ti.max() - pd.Timestamp("2018-01-01")).days / 7)), 1)))


if __name__ == "__main__":
    main(*sys.argv[1:])
