"""A553 setup planner and regime for the gold quant brain's daily loop (split from quant_daily.py by job).
Research only, not investment advice."""
from __future__ import annotations

import numpy as np
import pandas as pd

N_SETUPS = 7
WILD = 1.5                                   # v1.9 inp_WildGoldCut
WILD_SETUPS = ("Donchian H1", "Pullback M15")


def ohlc(df: pd.DataFrame, rule: str) -> pd.DataFrame:
    return df.resample(rule, label="left", closed="left").agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                                                              close=("close", "last")).dropna()


# ------------------------------------------------------------------ regime agent
def atr(b: pd.DataFrame, n=14) -> pd.Series:
    pc = b.close.shift()
    return pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1).rolling(n).mean()


def regime(h: pd.DataFrame) -> dict:
    d = ohlc(h, "1D"); a = atr(d); vr = float(a.iloc[-1] / a.rolling(100, min_periods=60).median().iloc[-1])
    b4 = ohlc(h, "4h"); e20 = b4.close.ewm(span=20, adjust=False).mean(); e50 = b4.close.ewm(span=50, adjust=False).mean(); a4 = atr(b4)
    strength = float((e20.iloc[-1] - e50.iloc[-1]) / a4.iloc[-1])
    kind = "wild" if vr > WILD else ("trend up" if strength > 1 else "trend down" if strength < -1 else "range")
    return dict(kind=kind, d1_volatility_vs_100d=round(vr, 2), h4_trend_strength=round(strength, 2),
                h4_ema50_side=int(np.sign(b4.close.iloc[-1] - e50.iloc[-1])),
                wild_gold_skip_on=bool(vr > WILD))


# ------------------------------------------------------------------ planner agent
def touch_table(h: pd.DataFrame, years: int = 3) -> pd.DataFrame:
    """Share of hours from which price reached +d / -d x H1 ATR within the next 24 hours (last `years` years)."""
    h = h[h.index >= h.index.max() - pd.DateOffset(years=years)]; a = atr(h).values; c = h.close.values
    hi = pd.Series(h.high.values[::-1]).rolling(24, min_periods=24).max().values[::-1]; lo = pd.Series(h.low.values[::-1]).rolling(24, min_periods=24).min().values[::-1]
    up = (np.r_[hi[1:], np.nan] - c) / a; dn = (c - np.r_[lo[1:], np.nan]) / a; rows = []
    for d in (0.25, 0.5, 1, 1.5, 2, 3, 4, 6):
        ok = ~np.isnan(up) & ~np.isnan(a)
        rows.append(dict(d=d, p_up=float((up[ok] >= d).mean()), p_dn=float((dn[ok] >= d).mean())))
    return pd.DataFrame(rows)


def p_touch(tab, d_atr, side):
    col = "p_up" if side > 0 else "p_dn"
    return float(np.interp(d_atr, tab.d.values, tab[col].values, left=tab[col].iloc[0], right=0.0))


def candidates(h: pd.DataFrame) -> list:
    m30, h1, h4, d1 = ohlc(h, "30min"), h, ohlc(h, "4h"), ohlc(h, "1D")
    px = float(h.close.iloc[-1]); a1 = float(atr(h1).iloc[-1]); out = []
    for nm, b, n in (("Donchian H4", h4, 20), ("Donchian H1", h1, 20), ("Donchian M30", m30, 20)):
        hh, ll = float(b.high.iloc[-n:].max()), float(b.low.iloc[-n:].min())
        out.append(dict(setup=nm, side=1, trigger=hh, cancel=ll, kind="breakout above the channel"))
        out.append(dict(setup=nm, side=-1, trigger=ll, cancel=hh, kind="breakout below the channel"))
    pdh, pdl = float(d1.high.iloc[-2]), float(d1.low.iloc[-2])
    out.append(dict(setup="Prior-day high/low", side=1, trigger=pdh, cancel=pdl, kind="break of yesterday's high"))
    out.append(dict(setup="Prior-day high/low", side=-1, trigger=pdl, cancel=pdh, kind="break of yesterday's low"))
    w1 = ohlc(h, "W-FRI")
    if len(w1) >= 2:
        pwh, pwl = float(w1.high.iloc[-2]), float(w1.low.iloc[-2])
        out.append(dict(setup="Prior-week high/low", side=1, trigger=pwh, cancel=pwl, kind="break of last week's high"))
        out.append(dict(setup="Prior-week high/low", side=-1, trigger=pwl, cancel=pwh, kind="break of last week's low"))
    import topdown_features as TF
    hv, lv = h1.high.values, h1.low.values; sh, sl = TF.swings(hv, lv); nxh = TF.next_beyond(hv, True); nxl = TF.next_beyond(lv, False)
    c = len(h1) - 1; ish = np.flatnonzero(sh); isl = np.flatnonzero(sl)
    ups = sorted(hv[i] for i in ish if i >= c - 300 and i + TF.N_SW <= c and nxh[i] > c and hv[i] > px)[:2]
    dns = sorted((lv[i] for i in isl if i >= c - 300 and i + TF.N_SW <= c and nxl[i] > c and lv[i] < px), reverse=True)[:2]
    for lv_ in ups:
        out.append(dict(setup="H1 liquidity (untaken swing high)", side=1, trigger=float(lv_), cancel=float(px - 2 * a1), kind="run through resting buy stops"))
    for lv_ in dns:
        out.append(dict(setup="H1 liquidity (untaken swing low)", side=-1, trigger=float(lv_), cancel=float(px + 2 * a1), kind="run through resting sell stops"))
    e20 = float(h1.close.ewm(span=20, adjust=False).mean().iloc[-1]); e50 = float(h1.close.ewm(span=50, adjust=False).mean().iloc[-1])
    if e20 > e50:
        out.append(dict(setup="Pullback M15", side=1, trigger=e20, cancel=e50 - a1, kind="pull-back to the H1 EMA20 in an up-trend"))
    else:
        out.append(dict(setup="Pullback M15", side=-1, trigger=e20, cancel=e50 + a1, kind="pull-back to the H1 EMA20 in a down-trend"))
    for o in out:
        o["distance_atr"] = round(abs(o["trigger"] - px) / a1, 2)
        o["direction_to_reach"] = 1 if o["trigger"] > px else -1
    return out


def plan(h: pd.DataFrame, reg: dict, fc: dict, macro: dict) -> list:
    tab = touch_table(h); px = float(h.close.iloc[-1]); rows = []
    for o in candidates(h):
        if (o["side"] > 0 and px <= o["cancel"]) or (o["side"] < 0 and px >= o["cancel"]):
            continue                                                            # already cancelled before it starts
        if not o["setup"].startswith("Pullback") and (o["trigger"] - px) * o["side"] <= 0:
            continue                                                            # a breakout level price is already past
        if o["setup"].startswith("Pullback") and (px - o["trigger"]) * o["side"] < 0:
            continue                                                            # price is past the pull-back level: no pull-back to wait for
        pt = p_touch(tab, o["distance_atr"], o["direction_to_reach"])
        p_side = fc["p_up"] if o["side"] > 0 else 1 - fc["p_up"]
        conf = []
        if reg["h4_ema50_side"] == o["side"]:
            conf.append("4H EMA50 agrees")
        if reg["kind"].startswith("trend") and (reg["h4_trend_strength"] > 0) == (o["side"] > 0):
            conf.append("4H trend agrees")
        if macro.get("available") and ((macro["gold_reading"] == "tailwind" and o["side"] > 0) or (macro["gold_reading"] == "headwind" and o["side"] < 0)):
            conf.append("dollar and real yields agree")
        allowed = not (reg["wild_gold_skip_on"] and o["setup"] in WILD_SETUPS)
        rows.append(dict(o, trigger=round(o["trigger"], 2), skip_by_forecast_gate=bool(p_side < 0.40), cancel=round(o["cancel"], 2), p_reach_24h=round(pt, 3),
                         p_side_24h=round(p_side, 3), confirmations=conf, allowed_by_v19=allowed,
                         score=round(pt * p_side * (1 + 0.25 * len(conf)) * (1.0 if allowed else 0.0), 4)))
    merged = {}
    for r in sorted(rows, key=lambda r: -r["score"]):                       # one scenario per side and level
        key = (r["side"], r["trigger"])
        if key in merged:
            merged[key]["setup"] += " + " + r["setup"]; merged[key]["allowed_by_v19"] |= r["allowed_by_v19"]
        else:
            merged[key] = dict(r)
    rows = sorted(merged.values(), key=lambda r: -r["score"])[:N_SETUPS]
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    return rows
