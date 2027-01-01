"""A652: the reel of 1 January 2027 (ATrain, "IV walls"): a wall that should hold the price 90% of the time, turn back at it, stop just past it.
Written before any result. The reel hides its formula ("historical volatility plus contract pricing"); ours is gold's implied volatility index (GVZ) for one day around the day's opening price.
The tested wall was 1 daily deviation wide. Here it is 1.645 deviations, where plain statistics put 90% of closes, and the widths that really held 90% of days in 2009-2012, before the test starts.
Counted: days on which the close, and the whole day, stayed inside. Traded: in at the wall against the move, stop 0.2 deviation past it, (a) out at the day's opening price as drawn, (b) no target, Akhil's stop steps alone.
Pass marks as every other part: more profit per dollar of the worst drop beside the four-part formula than the formula alone, in 2013-2017 and in 2018-2024.
Usage: iv_walls.py M1_VOL.parquet OUTSIDE.csv MACRO.csv GVZ.csv. Simulated. Research only: no server, no orders."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE / "validation")]
import all_asks as A  # noqa: E402
import fb_run as B  # noqa: E402
import reels_dec31 as Z  # noqa: E402


def days_table(m, vol):
    d = m.resample("1D").agg(dict(open="first", high="max", low="min", close="last")).dropna(); d = d[d.index.weekday < 5]; d["em"] = d.open * Z.gvz(vol, d.index).values.astype(float) / 100 * np.sqrt(1 / 252); d["first"] = np.searchsorted(m.index.values, d.index.values); d["end"] = np.r_[d["first"].values[1:], len(m)]; return d[np.isfinite(d.em) & (d.em > 0)]


def inside(d, k): return [round(float((np.abs(d.close - d.open) <= k * d.em).mean()), 3), round(float(((d.high - d.open <= k * d.em) & (d.open - d.low <= k * d.em)).mean()), 3)]


def signals(m, d, k, last):
    """First minute of the day that reaches a wall: in at the next minute's open. One trade a side a day."""
    h, l, rows = m.high.values, m.low.values, []
    for o, em, a, b in zip(d.open.values, d.em.values, d["first"].values, d.end.values):
        for s in (1, -1):
            w = o - s * k * em; q = np.flatnonzero(l[a:b] <= w) if s > 0 else np.flatnonzero(h[a:b] >= w)
            if len(q) and a + q[0] + 2 < b: rows.append((a + q[0] + 1, s, w - s * .2 * em, o, b - 15))
    f = pd.DataFrame(rows, columns=["a", "s", "stop", "mid", "x"]); e = m.open.values[f.a.values]; f["dist"] = f.s * (e - f.stop); f["goal"] = f.s * (f.mid - e) / f.dist; f["x"] = np.minimum(np.maximum(f.x, f.a + 1), last); return f[(f.dist >= 1.5) & (f.goal > 0)].reset_index(drop=True)


def main(price, ext, macro, vol):
    rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index()  # noqa: E731
    m = B.prices(price); tp = A.Test(m, rd(ext), rd(macro).ry); A.DAYS = tp.g.days; d = days_table(m, vol); y = d.index.year; old = d[y < 2013]; say = A.say
    ks = {"1 deviation (tested before)": 1.0, "1.645 deviations (90% in plain statistics)": 1.645} | {f"the width that held 90% of {n} in 2009-2012": next((x for x in np.arange(.5, 6, .05) if inside(old, x)[i] >= .9), 6.0) for i, n in enumerate(("closes", "whole days"))}
    for n, k in ks.items(): say(f"INSIDE {n} = {k:.2f} | share of closes, share of whole days", {f"{a}-{b}": inside(d[(y >= a) & (y <= b)], k) for a, b in ((2009, 2012), *A.PERIODS)})
    base = tp.book([tp.play(tp.F[n], name=n) for n in A.CORE]); say("FORMULA", A.judge(base, tp.size(base, A.CORE)[0]))
    for n, k in ks.items():
        f = signals(m, d, k, tp.g.last)
        for ex, g in (("out at the day's opening price, as drawn", f.assign(stop=np.nan)), ("his steps alone", f.assign(goal=np.inf, stop=np.nan))):
            t = tp.play(g, name="Wall"); own = {}; yr = pd.DatetimeIndex(t.end).year
            for a, b in A.PERIODS: z = t.net[(yr >= a) & (yr <= b)]; own[f"{a}-{b}"] = [len(z), int((z >= .25).sum()), int(((z > 0) & (z < .25)).sum()), int((z <= 0).sum()), round(float(z.sum()), 1)]
            q = tp.book([base, t]); say(f"WALL {n} | {ex}", dict(own_trades_wins_tiny_losers_risks=own, beside_the_formula=A.judge(q, tp.size(q, [*A.CORE, "Wall"])[0])))


if __name__ == "__main__":
    main(*sys.argv[1:])
