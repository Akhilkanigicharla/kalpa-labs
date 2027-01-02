"""A643: the EMA channel and the big-day count from the reels of 31 Dec 2026 evening. Rules and marks first: research/reels-evening-2026-12-31.md.
Usage: python3 research/reels_evening.py M1_VOL.parquet. Research only: no server, no orders. Simulated, not investment advice."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE / "validation")]
import fb_run as B  # noqa: E402
import fb_runners as X  # noqa: E402
import one_formula as O  # noqa: E402
from learn.luckbar import luck_bar  # noqa: E402

say = O.say


def channel(b):
    m = b.B["15min"].copy(); em = lambda s, n, a=None: s.ewm(span=n, adjust=False, min_periods=n).mean() if a is None else s.ewm(alpha=a, adjust=False, min_periods=n).mean()  # noqa: E731
    pc = m.close.shift(); m["up"], m["dn"] = em(m.high, 20), em(m.low, 20); m["atr"] = em(pd.concat([m.high - m.low, (m.high - pc).abs(), (m.low - pc).abs()], axis=1).max(axis=1), 14, 1 / 14); return m


def breakout(b):
    m = channel(b); hi, lo = m.close > m.up, m.close < m.dn; u, d = (hi & ~hi.shift(fill_value=False)).values, (lo & ~lo.shift(fill_value=False)).values; ok = m.dn.notna().values; i = np.flatnonzero((u | d) & ok); s = np.where(u[i], 1, -1); a = np.minimum(b.at0(m.end.values[i]), b.last); ent = b.o[a] + np.where(s > 0, O.Q.SPREAD, 0)
    sl, sh = m.low.rolling(10).min().values[i], m.high.rolling(10).max().values[i]; return b.frame(a, s, np.where(s > 0, ent - sl, sh - ent), np.full(len(i), -1), 2.0)


def pullback(b):
    """The line and the trend of the last closed M15 bar; the first minute that touches the line, in at the next minute's open."""
    m = channel(b); hi, lo = (m.close > m.up).values, (m.close < m.dn).values; ev = np.where(hi, 1, np.where(lo, -1, 0)); st = pd.Series(ev).replace(0, np.nan).ffill().fillna(0).values.astype(int); end = b.at0(m.end.values); k = np.searchsorted(end, np.arange(len(b.o)), "right") - 1; ok = k >= 20; kk = np.maximum(k, 0)
    T_, up, dn, at = st[kk] * ok, m.up.values[kk], m.dn.values[kk], m.atr.values[kk]; hit = ((T_ > 0) & (b.l <= dn)) | ((T_ < 0) & (b.h >= up)); arm = np.cumsum(ev != 0)[kk]                # a new close outside the channel arms the next touch
    i = np.flatnonzero(hit); i = i[~pd.Series(arm[i]).duplicated().values]; s = T_[i]; a = np.minimum(i + 1, b.last); ent = b.o[a] + np.where(s > 0, O.Q.SPREAD, 0); dist = np.where(s > 0, ent - (dn[i] - at[i]), up[i] + at[i] - ent); return b.frame(a, s, dist, np.full(len(i), -1), 2.0)


def main(price):
    b = O.Book(B.prices(price)); lt = luck_bar(219, 7)["best_t_by_luck"]
    for nm, f in (("breakout", breakout(b)), ("pullback", pullback(b))):
        for ex, v, g in (("goal 2R", O.PLAIN, 2.0), ("his steps", O.STEPS, np.inf)):
            q = b.play(f.assign(goal=g), v).assign(name="EMA channel"); q["name"] = "EMA channel"; acc = O.money(q, np.full(len(q), 2.0)); r = {}
            for y0, y1 in ((2010, 2017), O.CHECK, O.LAST): z = X.report(*acc, y0, y1); r[f"{y0}-{y1}"] = {c: z.get(c) for c in O.KEEP} | {"r": O.row(q, y0, y1)}
            c, d = r["2010-2017"], r["2018-2024"]; good = c["trades"] >= 100 and c["profit"] > 0 and (c["good_years"] or 0) >= 5; ok = good and d["profit"] > 0 and (d["pf"] or 0) >= 1.1 and d["good_years"] >= 5 and d["worst_drop"] < 1500 and d["t"] >= lt; say(f"E1 {nm} | {ex} | {'PASSED' if ok else 'failed' if good else 'failed in the choosing years'}", r)
    d = b.B["1D"]; rg = d.high - d.low; big = rg >= 1.5 * rg.rolling(20).mean().shift(); after = big.shift(fill_value=False); known = rg.rolling(20).mean().shift().notna()
    for y0, y1 in ((2010, 2017), O.CHECK, O.LAST): k = known & (d.index.year >= y0) & (d.index.year <= y1); say(f"E2 count {y0}-{y1}", dict(days=int(k.sum()), big=int(big[k].sum()), big_after_big=round(float(big[k & after].mean()), 3), big_after_normal=round(float(big[k & ~after].mean()), 3), up_after_big_up=round(float((d.close > d.open)[k & after & (d.close > d.open).shift(fill_value=False)].mean()), 3)))
    t, _ = O.sleeves(b, O.PLAIN); w = O.weights(t, O.sizes(t, "same")); f = after.astype(float).reindex(pd.DatetimeIndex(t.t_in).normalize()).fillna(0).values
    for nm, z in (("normal size", w), ("half after a big day", w * (1 - .5 * f))):
        for y0, y1 in (O.CHOOSE, O.CHECK): v = X.report(*O.money(t, z), y0, y1); say(f"E2 six parts, {nm} | {y0}-{y1}", {c: v.get(c) for c in O.KEEP} | {"profit_per_drop": O.ratio(v)})


if __name__ == "__main__":
    main(sys.argv[1])
