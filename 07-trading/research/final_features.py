"""A582 (25 Dec 2026): every gold idea Akhil has sent, turned into inputs the brain can use at the moment a trade opens.
Used by research/final_brain.py. Every input looks only at bars that had CLOSED before the entry minute (no look-ahead;
checked by final_brain.py on random trades). Times are broker server time (New York + 7 h), as research/live_gates.py.

Groups (idea -> inputs; "s" = +1 for the trade's own side, -1 against it, 0 none):
  G1 "14 candlestick patterns" reel: H1 hammer/shooting star, engulfing, morning/evening star finished in the last 4 h (s).
  G2 "Orderblock strength levels" reel: entry inside a live same-side H1 zone of tier weak/normal/strong (0-3), opposite (0-3).
  G3 "Order Block Terminal" reel: an H1 close broke the highest high (lowest low) of the 7 bars before it, last 4 h (s).
  G4 multi-timeframe checklist reel: 4H direction (close vs EMA50, s), 1H liquidity room (distance to the previous
     day's high for buys / low for sells, in ATR), 15M and 5M last closed bar direction (s).
  G5 VWAP + RVOL reel: (price - day VWAP) / ATR (s), RVOL of the last closed M5 bar (tick volume, not real volume).
  G6 opening / closing candle (Akhil, 24 Dec): price vs the day's open in ATR (s), previous day's candle (s), London
     first-hour candle (s, after 08:00 UTC only).
  G7 fundamentals / news (Akhil, 10 and 23 Dec): yesterday's GDELT gold-news tone, CFTC managed-money net (last report
     known at entry, released Friday for Tuesday) as % of open interest and its 4-week change.
  G8 Turtle (Revelio reel): place in the 20-day and 55-day high-low range (s).
  G9 psychology / 20 quant mistakes (revenge, recency): losses among the bot's last 3 closed trades, the same setup's last
     closed result in R (both only from trades closed before this one opened)."""
from __future__ import annotations

import numpy as np
import pandas as pd

GROUPS = {
    "G1 candles": ["c_hammer", "c_engulf", "c_star"],
    "G2 order-block zones": ["ob_same", "ob_opp"],
    "G3 order-block break": ["ob_bos"],
    "G4 multi-timeframe": ["mtf_h4", "mtf_room", "mtf_m15", "mtf_m5"],
    "G5 VWAP + RVOL": ["vw_dist", "vw_rvol"],
    "G6 opening/closing candle": ["oc_dayopen", "oc_prevday", "oc_london"],
    "G7 fundamentals/news": ["fn_tone", "fn_cot", "fn_cot4"],
    "G8 Turtle": ["tt_20", "tt_55"],
    "G9 psychology": ["ps_loss3", "ps_setup_last"],
}


def _ago(times_bar_end: np.ndarray, t_in: np.ndarray) -> np.ndarray:
    """Index of the last bar that had closed at or before each entry (bar end <= entry), -1 if none."""
    return np.searchsorted(times_bar_end, t_in, side="right") - 1


def _bars(m: pd.DataFrame, tf: str) -> pd.DataFrame:
    return m.resample(tf).agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()


def _recent_event(ev: pd.DataFrame, t_in: np.ndarray, side: np.ndarray, hours: float) -> np.ndarray:
    out = np.zeros(len(t_in))
    if not len(ev):
        return out
    et = ev.t.values.astype("datetime64[ns]"); es = ev.s.values; w = np.timedelta64(int(hours * 60), "m")
    for j, (t, s) in enumerate(zip(t_in, side)):
        a, z = np.searchsorted(et, t - w), np.searchsorted(et, t, "right")
        if z > a:
            last = es[z - 1]; out[j] = 1.0 if last == s else -1.0
    return out


def _ob_zones(b: pd.DataFrame, alive: int = 48) -> pd.DataFrame:
    """research/reel_patterns_ob.ob_zones with two look-ahead fixes (A586, found by final_brain's check): a zone dies at
    the CLOSE of the H1 bar that closes beyond it (not at that bar's start), and a zone killed by its first live bar is
    still live until that bar closes (it was dropped, which used the close of the bar holding the entry)."""
    from ob_strength import grade
    o, h, l, c, atr = (b[x].values for x in ("open", "high", "low", "close", "atr")); idx = b.index.values; rows = []
    hour = np.timedelta64(1, "h")
    for k in range(14, len(b) - 4):
        for s in (1, -1):
            g = grade(o, h, l, c, atr, k, s)
            if g is None:
                continue
            a, z = k + 4, min(k + 4 + alive, len(b))
            dead = np.flatnonzero(c[a:z] < l[k]) if s == 1 else np.flatnonzero(c[a:z] > h[k])
            t1 = idx[a + int(dead[0])] + hour if len(dead) else idx[z - 1] + hour
            rows.append((idx[a], t1, l[k], h[k], s, g))
    return pd.DataFrame(rows, columns=["t0", "t1", "lo", "hi", "s", "tier"]).sort_values("t0").reset_index(drop=True)


def build(m: pd.DataFrame, vol: pd.Series | None, t: pd.DataFrame, side: np.ndarray, closed_at: np.ndarray, r_ref: np.ndarray,
          news: pd.DataFrame | None, cot: pd.DataFrame | None) -> pd.DataFrame:
    import reel_patterns_ob as RP
    t_in = t.t_in.values.astype("datetime64[ns]"); price = t.entry.values; f = pd.DataFrame(index=t.index)
    h1 = RP.h1_bars(m); h1_end = h1.index.values + np.timedelta64(1, "h"); k1 = _ago(h1_end, t_in); atr1 = h1.atr.values[np.maximum(k1, 0)]
    atr1 = np.where(atr1 > 0, atr1, np.nan)
    # G1
    ev = RP.candle_events(h1)
    f["c_hammer"] = _recent_event(ev["hammer / shooting star"], t_in, side, 4)
    f["c_engulf"] = _recent_event(ev["engulfing"], t_in, side, 4)
    f["c_star"] = _recent_event(ev["morning / evening star"], t_in, side, 4)
    # G2
    z = _ob_zones(h1); tier = {"weak": 1, "normal": 2, "strong": 3}
    same = np.zeros(len(t)); opp = np.zeros(len(t))
    if len(z):
        t0 = z.t0.values.astype("datetime64[ns]"); t1 = z.t1.values.astype("datetime64[ns]"); life = np.timedelta64(60, "h")
        tv = z.tier.map(tier).values
        for j in range(len(t)):
            a, b = np.searchsorted(t0, t_in[j] - life), np.searchsorted(t0, t_in[j], "right")
            live = (t1[a:b] > t_in[j]) & (z.lo.values[a:b] <= price[j]) & (price[j] <= z.hi.values[a:b])
            if live.any():
                s = z.s.values[a:b][live]; tt = tv[a:b][live]
                same[j] = tt[s == side[j]].max() if (s == side[j]).any() else 0
                opp[j] = tt[s != side[j]].max() if (s != side[j]).any() else 0
    f["ob_same"], f["ob_opp"] = same, opp
    # G3
    c = h1.close.values; hh7 = pd.Series(h1.high.values).rolling(7).max().shift(1).values; ll7 = pd.Series(h1.low.values).rolling(7).min().shift(1).values
    bos = pd.DataFrame(dict(t=np.r_[h1_end[c > hh7], h1_end[c < ll7]], s=np.r_[np.ones((c > hh7).sum()), -np.ones((c < ll7).sum())]))
    f["ob_bos"] = _recent_event(bos.sort_values("t").reset_index(drop=True), t_in, side, 4)
    # G4
    h4 = _bars(m, "4h"); e50 = h4.close.ewm(span=50, adjust=False).mean().values; k4 = _ago(h4.index.values + np.timedelta64(4, "h"), t_in)
    f["mtf_h4"] = side * np.sign(h4.close.values[np.maximum(k4, 0)] - e50[np.maximum(k4, 0)])
    d1 = _bars(m, "1D"); kd = _ago(d1.index.values + np.timedelta64(1, "D"), t_in); kd0 = np.maximum(kd, 0)
    room = np.where(side > 0, d1.high.values[kd0] - price, price - d1.low.values[kd0])
    f["mtf_room"] = room / atr1
    for tf, col, step in (("15min", "mtf_m15", 15), ("5min", "mtf_m5", 5)):
        b = _bars(m, tf); kb = np.maximum(_ago(b.index.values + np.timedelta64(step, "m"), t_in), 0)
        f[col] = side * np.sign(b.close.values[kb] - b.open.values[kb])
    # G5
    if vol is not None:
        mv = m.assign(vol=vol.reindex(m.index).fillna(0.0).values)
        b5 = mv.resample("5min").agg({"high": "max", "low": "min", "close": "last", "vol": "sum"}).dropna()
        tp = (b5.high + b5.low + b5.close) / 3; day = b5.index.normalize()                                # server midnight = gold day start
        vw = (tp * b5.vol).groupby(day).cumsum() / b5.vol.groupby(day).cumsum().replace(0, np.nan)
        rv = b5.vol / b5.vol.rolling(20).mean().shift(1); k5 = np.maximum(_ago(b5.index.values + np.timedelta64(5, "m"), t_in), 0)
        f["vw_dist"] = side * (price - vw.values[k5]) / atr1; f["vw_rvol"] = rv.values[k5]
    else:
        f["vw_dist"], f["vw_rvol"] = np.nan, np.nan
    # G6
    dopen = m.open.resample("1D").first(); di = np.searchsorted(dopen.index.values, t_in, "right") - 1
    f["oc_dayopen"] = side * (price - dopen.values[np.maximum(di, 0)]) / atr1
    f["oc_prevday"] = side * np.sign(d1.close.values[kd0] - d1.open.values[kd0])
    lon = h1[(h1.index.hour == 10)]                                         # first London hour: 08:00 London = 10:00 server
    li = np.searchsorted(lon.index.values + np.timedelta64(1, "h"), t_in, "right") - 1; same_day = np.zeros(len(t), bool)
    ok = li >= 0; same_day[ok] = pd.DatetimeIndex(lon.index.values[li[ok]]).normalize() == pd.DatetimeIndex(t_in[ok]).normalize()
    f["oc_london"] = np.where(same_day, side * np.sign(lon.close.values[np.maximum(li, 0)] - lon.open.values[np.maximum(li, 0)]), 0.0)
    # G7
    if news is not None:
        nd = pd.to_datetime(news.day, format="%Y.%m.%d"); ns = pd.Series(news.tone.values, index=nd).sort_index()
        ki = np.searchsorted(ns.index.values + np.timedelta64(1, "D"), pd.DatetimeIndex(t_in).normalize().values, "right") - 1
        f["fn_tone"] = np.where(ki >= 0, ns.values[np.maximum(ki, 0)], np.nan)
    else:
        f["fn_tone"] = np.nan
    if cot is not None:
        cd = pd.to_datetime(cot.iloc[:, 0]).dt.tz_localize(None) + pd.Timedelta(days=3, hours=22)   # Tuesday data, released Friday
        net = (cot.iloc[:, 3].astype(float) - cot.iloc[:, 4].astype(float)) / cot.iloc[:, 2].astype(float)
        s = pd.Series(net.values, index=cd.values).sort_index(); s4 = s - s.shift(4)
        kc = np.searchsorted(s.index.values, t_in, "right") - 1
        f["fn_cot"] = np.where(kc >= 0, side * s.values[np.maximum(kc, 0)], np.nan); f["fn_cot4"] = np.where(kc >= 0, side * s4.values[np.maximum(kc, 0)], np.nan)
    else:
        f["fn_cot"], f["fn_cot4"] = np.nan, np.nan
    # G8
    for n, col in ((20, "tt_20"), (55, "tt_55")):
        hi = d1.high.rolling(n).max().values[kd0]; lo = d1.low.rolling(n).min().values[kd0]
        pos = (price - lo) / np.where(hi - lo > 0, hi - lo, np.nan); f[col] = np.where(side > 0, pos, 1 - pos)
    # G9 (closed trades only)
    order = np.argsort(closed_at, kind="stable"); ct = closed_at[order]; rr = r_ref[order]; names = t.name.values[order]
    loss3 = np.full(len(t), np.nan); last_same = np.full(len(t), np.nan)
    for j in range(len(t)):
        k = np.searchsorted(ct, t_in[j], "right")
        if k >= 3:
            loss3[j] = float((rr[k - 3:k] < 0).sum())
        idx = np.flatnonzero(names[:k] == t.name.values[j])
        if len(idx):
            last_same[j] = rr[idx[-1]]
    f["ps_loss3"], f["ps_setup_last"] = loss3, last_same
    return f
