"""A581 (24 Dec 2026): Akhil's reel "VWAP + Relative Volume (RVOL)": long when price is above VWAP and RVOL > 1.5, enter on
a pullback / retest near VWAP; short the mirror. The reel gives no stop, target or timeframe, so the "exact" row fills
them in the plainest way and every choice is printed. OANDA XAU/USD 1-minute bars, 2016-2026, true UTC.

Volume: spot gold has no exchange volume. OANDA's bars carry TICK volume (how many price changes), which is what
MetaTrader shows for gold too. So RVOL here is relative tick volume, not real traded volume.

Exact row (M5): VWAP of the typical price weighted by tick volume, reset every day at 22:00 UTC (the gold day start).
RVOL = bar tick volume / mean of the previous 20 bars. A bar that closes above VWAP with RVOL > 1.5 arms a long for the
next 12 bars; the first armed bar whose low comes within 0.2 x ATR(14) of VWAP and closes above VWAP is the retest; entry
at the next bar's open. Stop 0.5 x ATR below the lower of VWAP and the retest bar's low; target 2R; any trade still open
at 21:00 UTC is closed. Trades 07:00-20:00 UTC, one at a time. Shorts mirror. $10K fixed, 0.25% risk ($25) a trade,
$0.20 an ounce spread on every trade; "cost2" adds $0.20 more. Each row is also run with random direction (null test).
Usage (from 07-trading): python3 research/vwap_rvol.py /tmp/oanda_m1_vol.parquet. Research only. Demo only."""
from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd
from numba import njit

SPREAD, RISK_USD = 0.20, 25.0


def bars(m1: pd.DataFrame, tf: str) -> pd.DataFrame:
    b = m1.resample(tf, label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last", "vol": "sum"}).dropna()
    tp = (b.high + b.low + b.close) / 3.0; day = (b.index - pd.Timedelta(hours=22)).normalize()
    pv = (tp * b.vol).groupby(day).cumsum(); vv = b.vol.groupby(day).cumsum()
    b["vwap"] = pv / vv.replace(0, np.nan)
    b["rvol20"] = b.vol / b.vol.rolling(20).mean().shift(1)
    tod = b.index.strftime("%H:%M")
    b["rvol_tod"] = b.vol / b.vol.groupby(tod).transform(lambda s: s.rolling(20, min_periods=10).mean().shift(1))
    pc = b.close.shift(1); tr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1)
    b["atr"] = tr.rolling(14).mean()
    e = b.close.resample("1h").last().dropna().ewm(span=50, adjust=False).mean()
    b["h1_up"] = (e > e.shift(1)).reindex(b.index, method="ffill").shift(1).fillna(False).astype(float)
    return b


@njit(cache=True)
def run(o, h, l, c, vw, rv, atr, hour, trend, rmin, tol, arm, rr, use_trend, be, rnd, seed):
    np.random.seed(seed)
    n = len(o); out = np.zeros((n, 5)); k = 0; armL = -1; armS = -1; i = 30
    while i < n - 1:
        if vw[i] != vw[i] or atr[i] != atr[i] or atr[i] <= 0:
            i += 1; continue
        if c[i] > vw[i] and rv[i] > rmin:
            armL = i
        if c[i] < vw[i] and rv[i] > rmin:
            armS = i
        side = 0
        if 7 <= hour[i] < 20:
            if armL >= 0 and i - armL <= arm and l[i] <= vw[i] + tol * atr[i] and c[i] > vw[i] and (use_trend == 0 or trend[i] > 0.5):
                side = 1
            elif armS >= 0 and i - armS <= arm and h[i] >= vw[i] - tol * atr[i] and c[i] < vw[i] and (use_trend == 0 or trend[i] < 0.5):
                side = -1
        if side == 0:
            i += 1; continue
        if rnd == 1:
            side = 1 if np.random.random() < 0.5 else -1
        j = i + 1; en = o[j] + (SPREAD if side > 0 else 0.0)
        stp = (min(vw[i], l[i]) - 0.5 * atr[i]) if side > 0 else (max(vw[i], h[i]) + 0.5 * atr[i] + SPREAD)
        risk = (en - stp) * side
        if risk <= 0.5:
            i += 1; continue
        tgt = en + side * rr * risk; cur = stp; ex = np.nan; t = j
        while t < n:
            if hour[t] >= 21 or (t > j and hour[t] < hour[t - 1]):
                ex = o[t] + (SPREAD if side < 0 else 0.0); break
            lo = l[t]; hi = h[t] + SPREAD
            if side > 0:
                if lo <= cur:
                    ex = min(cur, o[t]) if t > j else cur; break
                if h[t] >= tgt:
                    ex = tgt; break
                if be > 0 and (h[t] - en) >= be * risk:
                    cur = max(cur, en + SPREAD)
            else:
                if hi >= cur:
                    ex = max(cur, o[t] + SPREAD) if t > j else cur; break
                if l[t] + SPREAD <= tgt:
                    ex = tgt; break
                if be > 0 and (en - (l[t] + SPREAD)) >= be * risk:
                    cur = min(cur, en - SPREAD)
            t += 1
        if ex != ex:
            break
        out[k, 0] = j; out[k, 1] = t; out[k, 2] = side; out[k, 3] = (ex - en) * side / risk; out[k, 4] = risk; k += 1
        armL = -1; armS = -1; i = t + 1
    return out[:k]


def stats(b, res, start="2016-01-01"):
    t = pd.DataFrame(res, columns=["a", "x", "side", "r", "risk"]); t["t"] = b.index[t.a.astype(int)]
    t = t[t.t >= start]
    if not len(t):
        return dict(trades=0, usd=0, usd_cost2=0)
    usd = t.r * RISK_USD; c2 = usd - RISK_USD * SPREAD / t.risk; eq = usd.cumsum().values
    yrs = c2.groupby(t.t.dt.year).sum(); days = pd.bdate_range(start, b.index[-1]).size
    return dict(trades=len(t), per_day=round(len(t) / days, 2), win=round(float((t.r > 0).mean()), 3), avg_r=round(float(t.r.mean()), 3),
                usd=round(float(usd.sum())), usd_cost2=round(float(c2.sum())), max_dd=round(float((np.maximum.accumulate(eq) - eq).max())),
                losing_years=int((yrs < 0).sum()), worst_trade_r=round(float(t.r.min()), 2), losers=int((t.r < 0).sum()),
                by_year={int(k): round(float(v)) for k, v in yrs.items()})


def main(path):
    d = pd.read_parquet(path); d = d.set_index(pd.DatetimeIndex(d.pop("time_utc")).tz_localize(None)).sort_index()
    print("DATA", d.index.min(), d.index.max(), "volume column:", "vol" in d.columns, "share of bars with volume > 0:",
          round(float((d.vol > 0).mean()), 3), flush=True)
    rows = {"1 EXACT reel rules (M5, RVOL vs last 20 bars > 1.5, retest within 0.2 ATR, 2R, out by 21:00 UTC)": ("5min", "rvol20", 1.5, .2, 12, 2.0, 0, 0.0),
            "2 same on M15": ("15min", "rvol20", 1.5, .2, 12, 2.0, 0, 0.0),
            "3 RVOL vs same time of day (20 days)": ("5min", "rvol_tod", 1.5, .2, 12, 2.0, 0, 0.0),
            "4 no RVOL filter (does RVOL add anything?)": ("5min", "rvol20", 0.0, .2, 12, 2.0, 0, 0.0),
            "5 RVOL > 2.0": ("5min", "rvol20", 2.0, .2, 12, 2.0, 0, 0.0),
            "6 only with the H1 trend (EMA50 rising for longs)": ("5min", "rvol20", 1.5, .2, 12, 2.0, 1, 0.0),
            "7 target 1.5R": ("5min", "rvol20", 1.5, .2, 12, 1.5, 0, 0.0),
            "8 Akhil's rule: stop to entry + costs at +0.5R": ("5min", "rvol20", 1.5, .2, 12, 2.0, 0, 0.5),
            "9 M15 + H1 trend + Akhil's rule": ("15min", "rvol20", 1.5, .2, 12, 2.0, 1, 0.5)}
    cache = {}
    for name, (tf, rc, rmin, tol, arm, rr, tr, be) in rows.items():
        if tf not in cache:
            cache[tf] = bars(d, tf)
        b = cache[tf]; args = (b.open.values, b.high.values, b.low.values, b.close.values, b.vwap.values, b[rc].fillna(0).values,
                               b.atr.values, b.index.hour.values.astype(np.int64), b.h1_up.values)
        res = run(*args, rmin, tol, arm, rr, tr, be, 0, 0)
        st = stats(b, res); st18 = stats(b, res, "2018-01-01")
        nulls = [stats(b, run(*args, rmin, tol, arm, rr, tr, be, 1, s))["usd_cost2"] for s in range(20)]
        st["null_cost2_mean"] = round(float(np.mean(nulls))); st["null_beats_real"] = round(float(np.mean([n >= st["usd_cost2"] for n in nulls])), 2)
        st["from_2018_usd"], st["from_2018_cost2"] = st18.get("usd"), st18.get("usd_cost2")
        print("ROW", name, json.dumps(st), flush=True)
    print("COMPARE demo now (exit brain on the bot's setups, walk-forward 2018-2026): usd 5303, cost2 1475, max_dd 2170")
    print("VARIANTS_TRIED", len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
