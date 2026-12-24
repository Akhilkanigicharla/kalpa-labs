"""A564: order-flow proxies, fair value gaps and EMA 9 at each trade's entry, from CLOSED bars only (tests/test_of_features.py).

The free gold history (OANDA 1-minute, 2009-2026) has prices only: no tick volume, bid/ask sizes or order book, so true
order flow (footprint, cumulative delta) cannot be rebuilt for 2017-2026. These are price-based proxies of it:
  of_delta60   sum of (close - open) of the last 60 one-minute bars before entry, in M15 ATRs, signed for the trade
  of_up60      share of rising one-minute bars in the last 60, signed (0.5 = balanced)
  of_twap      entry minus today's time-weighted average price (session TWAP, the volume-free VWAP), in M15 ATRs, signed
  of_poc       entry minus yesterday's point of control (price with the most minutes, $0.50 bins), in M15 ATRs, signed
  fvg_block    1 when an unfilled H1 fair value gap AGAINST the trade lies within 1 H1 ATR ahead of the entry, else 0
  fvg_with     1 when price sits inside an unfilled H1 fair value gap WITH the trade (made in the last 24 H1 bars), else 0
  ema9_side    +1 when the last closed H1 bar is on the trade's side of EMA 9, -1 if not
  ema9_slope   +1 when EMA 9 on H1 rises in the trade's direction over 3 bars, -1 if not
Research only, not investment advice."""
from __future__ import annotations

import numpy as np
import pandas as pd

OF = ["of_delta60", "of_up60", "of_twap", "of_poc", "fvg_block", "fvg_with", "ema9_side", "ema9_slope"]


def bars(m: pd.DataFrame, rule: str) -> pd.DataFrame:
    """OHLC bars indexed by CLOSE time."""
    b = m.resample(rule, label="left", closed="left").agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                                                           close=("close", "last")).dropna()
    b.index = b.index + pd.Timedelta(rule)
    return b


def atr(b: pd.DataFrame, n: int = 14) -> np.ndarray:
    pc = b.close.shift()
    return pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1).rolling(n).mean().values


def last_closed(b: pd.DataFrame, ti: pd.DatetimeIndex) -> np.ndarray:
    return np.searchsorted(b.index.values, ti.values, "right") - 1


def h1_gaps(b1: pd.DataFrame):
    """Fair value gaps on H1: bullish when low[j] > high[j-2] (gap = high[j-2]..low[j]); bearish when high[j] < low[j-2].
    For each gap the bar index where it was first filled (price traded back through its far edge), len(b1) if never."""
    h, lo = b1.high.values, b1.low.values; n = len(b1); out = []
    for j in range(2, n):
        if lo[j] > h[j - 2]:
            out.append((j, 1, h[j - 2], lo[j]))
        elif h[j] < lo[j - 2]:
            out.append((j, -1, h[j], lo[j - 2]))
    g = pd.DataFrame(out, columns=["j", "dir", "bot", "top"])
    fill = np.full(len(g), n)
    for k, (j, d, bot, top) in enumerate(zip(g.j, g.dir, g.bot, g.top)):
        rest = lo[j + 1:] if d > 0 else h[j + 1:]
        hit = np.flatnonzero(rest <= bot) if d > 0 else np.flatnonzero(rest >= top)
        if len(hit):
            fill[k] = j + 1 + hit[0]
    g["fill"] = fill
    return g


def of_features(m: pd.DataFrame, t: pd.DataFrame) -> pd.DataFrame:
    t = t.copy(); ti = pd.DatetimeIndex(t.t_in); s = np.where(t.side.values.astype(float) > 0, 1.0, -1.0)
    e = t.entry.values.astype(float); n = len(t)
    b15 = bars(m, "15min"); a15 = atr(b15); k15 = last_closed(b15, ti)
    a = np.where(k15 >= 0, a15[np.maximum(k15, 0)], np.nan); a = np.where(a > 0, a, np.nan)
    jm = np.searchsorted(m.index.values, ti.values, "left")                            # minutes strictly before entry
    mv = (m.close - m.open).values; cs = np.r_[0.0, np.cumsum(mv)]; up = np.r_[0, np.cumsum(mv > 0)]
    lo60 = np.maximum(jm - 60, 0)
    t["of_delta60"] = s * (cs[jm] - cs[lo60]) / a
    t["of_up60"] = np.where(s > 0, (up[jm] - up[lo60]) / np.maximum(jm - lo60, 1), 1 - (up[jm] - up[lo60]) / np.maximum(jm - lo60, 1))
    day = m.index.normalize(); cc = m.close.groupby(day).cumsum().values; cn = m.close.groupby(day).cumcount().values + 1
    jj = np.maximum(jm - 1, 0); same = (jm > 0) & (day.values[jj] == ti.normalize().values)
    twap = np.where(same, cc[jj] / cn[jj], np.nan)
    t["of_twap"] = s * (e - twap) / a
    poc = (m.close / 0.5).round().mul(0.5).groupby(day).agg(lambda x: x.value_counts().idxmax())
    poc.index = poc.index + pd.Timedelta("1D")                                           # yesterday's POC, known from today 00:00
    pv = poc.reindex(ti.normalize()).values
    t["of_poc"] = s * (e - pv) / a
    b1 = bars(m, "1h"); a1 = atr(b1); k1 = last_closed(b1, ti); g = h1_gaps(b1)
    ema = b1.close.ewm(span=9, adjust=False).mean().values; c1 = b1.close.values
    blk = np.zeros(n); wth = np.zeros(n); es = np.zeros(n); sl = np.zeros(n)
    gj, gd, gb, gt, gf = g.j.values, g.dir.values, g.bot.values, g.top.values, g.fill.values
    for i in range(n):
        k = k1[i]
        if k < 30 or not a1[k] == a1[k]:
            continue
        live = (gj <= k) & (gf > k)                                                      # made and not yet filled by bar k
        recent = live & (gj > k - 24)
        if s[i] > 0:
            blk[i] = float(np.any(live & (gd < 0) & (gb > e[i]) & (gb - e[i] <= a1[k])))
            wth[i] = float(np.any(recent & (gd > 0) & (e[i] >= gb - 0.1 * a1[k]) & (e[i] <= gt + 0.1 * a1[k])))
        else:
            blk[i] = float(np.any(live & (gd > 0) & (gt < e[i]) & (e[i] - gt <= a1[k])))
            wth[i] = float(np.any(recent & (gd < 0) & (e[i] >= gb - 0.1 * a1[k]) & (e[i] <= gt + 0.1 * a1[k])))
        es[i] = 1.0 if s[i] * (c1[k] - ema[k]) > 0 else -1.0
        sl[i] = 1.0 if s[i] * (ema[k] - ema[k - 3]) > 0 else -1.0
    t["fvg_block"], t["fvg_with"], t["ema9_side"], t["ema9_slope"] = blk, wth, es, sl
    return t
