"""A366: strategy 15, pullback scalps inside a higher-timeframe trend (ICT OTE + MSS, Al Brooks H2) and an
"AI mind" context filter (news, VIX, geopolitical risk, dollar, real yields, Fed, tick volume).

Pass rules: research/validation/scalp15-pullback-test-2026-12-04.md section 0 (written before results).
Shorts reuse the long-only engines on negated prices (high' = -low, low' = -high).
Usage (from 07-trading): python3 research/scalp15.py /path/xauusd_M1.parquet /tmp/wa21_1x.pkl
Context files: /tmp/ctx/*.csv (FRED), /tmp/ctx/gpr.xls, /tmp/hfdata/data/events/high_impact_events.csv,
/tmp/hfdata/data/training/xauusd_H1_train.parquet. Research only, not investment advice."""
from __future__ import annotations

import bisect
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scalp14 as S  # noqa: E402  (load_m1, atr, closed_asof, verdict, with_bot, AGG)

COST, MIN_STOP, MAX_STOP = 0.40, 1.50, 20.0
SPLIT = pd.Timestamp("2018-01-01")
KZ = ((2 * 60, 5 * 60), (8 * 60 + 30, 11 * 60))


# ----------------------------------------------------------------- engines (long orientation)
@njit(cache=True)
def ote_engine(T, O, H, L, C, ok, legs_t, legs_lo, legs_hi, k):
    """Returns rows (i, entry, stop, target, leg_lo, leg_hi, retrace_low) for OTE + LTF MSS entries."""
    n = len(O); out = []
    li = 0; leg = -1; alive = False; touched = False; rlow = 1e18; lastph = np.nan; start = 0
    for i in range(n):
        while li < len(legs_t) and legs_t[li] <= T[i]:
            leg = li; alive = True; touched = False; rlow = 1e18; lastph = np.nan; start = i; li += 1
        if leg < 0 or not alive:
            continue
        lo, hi = legs_lo[leg], legs_hi[leg]
        p = i - k
        if p - k >= start:
            isp = True
            for q in range(p - k, p + k + 1):
                if H[q] > H[p]:
                    isp = False
                    break
            if isp:
                lastph = H[p]
        if L[i] <= lo or H[i] > hi:
            alive = False
            continue
        if L[i] <= hi - 0.618 * (hi - lo):
            touched = True
            if L[i] < rlow:
                rlow = L[i]
        if touched and not np.isnan(lastph) and C[i] > lastph and ok[i] and i + 1 < n:
            out.append((i, O[i + 1], rlow, hi, lo, hi, rlow))
            alive = False
    return out


@njit(cache=True)
def h2_engine(H, L, C, E, ok):
    """Al Brooks H2 on the signal bars. Returns rows (i, trigger, pullback_low)."""
    n = len(H); out = []
    started = False; pbl = 1e18; cnt = 0
    for i in range(20, n):
        hh = H[i - 19]
        for q in range(i - 19, i + 1):
            if H[q] > hh:
                hh = H[q]
        if H[i] >= hh:
            started = True; pbl = 1e18; cnt = 0
            continue
        if not started:
            continue
        if L[i] < pbl:
            pbl = L[i]
        if H[i] > H[i - 1] and H[i - 1] <= H[i - 2]:
            cnt += 1
            if cnt == 2:
                if ok[i] and E[i] > E[i - 10]:
                    out.append((i, H[i] + 0.01, pbl))
                started = False
    return out


@njit(cache=True)
def run_exit(o, h, l, c, j, jt, side, entry, stop, target, partial):
    """Exit from minute j (included, pessimistic). partial=1: half at 1R then stop to entry.
    Returns gross result in price units for 1 unit (average of the two halves when partial)."""
    risk = abs(entry - stop); half_done = False; got = 0.0
    one_r = entry + side * risk
    n = len(o)
    while j < n and j <= jt:
        if side > 0:
            if l[j] <= stop:
                px = stop
                return (got + (px - entry) * 0.5) if half_done else (px - entry) * (1.0 if partial == 0 else 1.0)
            if partial == 1 and not half_done and h[j] >= one_r:
                half_done = True; got = 0.5 * risk; stop = entry
            if h[j] >= target:
                return (got + (target - entry) * 0.5) if half_done else (target - entry)
        else:
            if h[j] >= stop:
                px = stop
                return (got + (entry - px) * 0.5) if half_done else (entry - px)
            if partial == 1 and not half_done and l[j] <= one_r:
                half_done = True; got = 0.5 * risk; stop = entry
            if l[j] <= target:
                return (got + (entry - target) * 0.5) if half_done else (entry - target)
        j += 1
    jj = min(jt, n - 1)
    return (got + side * (c[jj] - entry) * 0.5) if half_done else side * (c[jj] - entry)


# ----------------------------------------------------------------- higher-timeframe legs
def h1_legs(h1: pd.DataFrame, k: int = 3):
    """Bullish impulse legs on (oriented) H1 bars, usable from the close of the confirming bar."""
    H, L = h1.high.values, h1.low.values
    a = S.atr(h1).values
    n = len(h1); piv_h, piv_l = [], []
    legs = []
    for j in range(2 * k, n):
        p = j - k
        if H[p] == H[p - k:p + k + 1].max():
            piv_h.append(p)
            if piv_l and piv_l[-1] < p:
                pl = piv_l[-1]
                b = bisect.bisect_left(piv_h, pl, 0, len(piv_h) - 1)
                if b > 0 and H[p] > H[piv_h[b - 1]] and np.isfinite(a[p]) and H[p] - L[pl] >= 1.5 * a[p]:
                    legs.append((h1.index[j] + pd.Timedelta("1h"), L[pl], H[p]))
        if L[p] == L[p - k:p + k + 1].min():
            piv_l.append(p)
    return legs


def orient(df: pd.DataFrame, side: int) -> pd.DataFrame:
    if side > 0:
        return df
    return pd.DataFrame({"open": -df.open, "high": -df.low, "low": -df.high, "close": -df.close}, index=df.index)


# ----------------------------------------------------------------- candidates
def ltf_frame(m1, bar):
    d = m1 if bar == "1min" else m1.resample(bar).agg(S.AGG).dropna()
    ny = d.index.tz_localize("UTC").tz_convert("America/New_York")
    nym = ny.hour * 60 + ny.minute
    sess = np.zeros(len(d), bool)
    for a, b in KZ:
        sess |= (nym >= a) & (nym < b)
    return d, sess


def bias(m1, when):
    h1 = m1.resample("1h").agg(S.AGG).dropna(); h4 = m1.resample("4h").agg(S.AGG).dropna()
    e1, e4 = h1.close.ewm(span=9, adjust=False).mean(), h4.close.ewm(span=9, adjust=False).mean()
    u = (S.closed_asof(h1.close > e1, pd.Timedelta("1h"), when) == True) & (S.closed_asof(h4.close > e4, pd.Timedelta("4h"), when) == True)  # noqa: E712
    d = (S.closed_asof(h1.close < e1, pd.Timedelta("1h"), when) == True) & (S.closed_asof(h4.close < e4, pd.Timedelta("4h"), when) == True)  # noqa: E712
    return u, d


def candidates(name, m1, h1, frames):
    bar = "1min" if name == "S15d" else "5min"
    d, sess, up, dn = frames[bar]
    rows = []
    for side in (1, -1):
        od = orient(d, side)
        ok = (up if side > 0 else dn) & (sess if name == "S15b" else True)
        ok = np.asarray(ok, bool)
        T = pd.DatetimeIndex(d.index + pd.Timedelta(bar)).as_unit("ns").asi8      # decision at bar close
        if name == "S15c":
            E = od.close.ewm(span=20, adjust=False).mean().values
            for i, trig, pbl in h2_engine(od.high.values, od.low.values, od.close.values, E, ok):
                rows.append(dict(i=i, side=side, trig=side * trig, stop=side * pbl, kind="h2", ts=d.index[i] + pd.Timedelta(bar)))
            continue
        legs = h1_legs(orient(h1, side))
        lt = np.array([pd.Timestamp(x[0]).as_unit("ns").value for x in legs], "int64")
        lo = np.array([x[1] for x in legs]); hi = np.array([x[2] for x in legs])
        for i, en, st, tg, llo, lhi, rl in ote_engine(T, od.open.values, od.high.values, od.low.values, od.close.values,
                                                      ok, lt, lo, hi, 2):
            rows.append(dict(i=i, side=side, entry=side * en, stop=side * st, target=side * tg, kind="ote",
                             leg_size=lhi - llo, depth=(lhi - rl) / (lhi - llo), ts=d.index[i + 1]))
    return pd.DataFrame(rows), d


def trades(name, m1, h1, frames):
    c, d = candidates(name, m1, h1, frames)
    o1, hh, ll, cc, t1 = m1.open.values, m1.high.values, m1.low.values, m1.close.values, m1.index
    out = []
    for r in c.itertuples():
        side = r.side
        if r.kind == "h2":
            j0 = t1.searchsorted(r.ts); je = t1.searchsorted(r.ts + pd.Timedelta("15min"))
            seg = hh[j0:je] if side > 0 else ll[j0:je]
            hit = np.nonzero(seg >= r.trig)[0] if side > 0 else np.nonzero(seg <= r.trig)[0]
            if not len(hit):
                continue
            j = j0 + hit[0]
            entry = max(r.trig, o1[j]) if side > 0 else min(r.trig, o1[j])
            stop = r.stop; risk = abs(entry - stop)
            if risk < MIN_STOP:
                stop = entry - side * MIN_STOP; risk = MIN_STOP
            if risk > MAX_STOP or side * (entry - stop) <= 0:
                continue
            target = entry + side * 2 * risk
            jt = t1.searchsorted(t1[j] + pd.Timedelta("4h"))
            g = run_exit(o1, hh, ll, cc, j, jt, side, entry, stop, target, 0)
            out.append(dict(t=t1[j], side=side, risk=risk, g=g, strat="H2", leg_size=np.nan, depth=np.nan))
            continue
        j = t1.searchsorted(r.ts)
        if j >= len(o1):
            continue
        entry, stop, target = o1[j], r.stop, r.target
        risk = abs(entry - stop)
        if risk < MIN_STOP:
            stop = entry - side * MIN_STOP; risk = MIN_STOP
        if risk > MAX_STOP or side * (entry - stop) <= 0 or side * (target - entry) < 1.5 * risk:
            continue
        jt = t1.searchsorted(t1[j] + pd.Timedelta("24h"))
        g = run_exit(o1, hh, ll, cc, j, jt, side, entry, stop, target, 1 if name == "S15e" else 0)
        out.append(dict(t=t1[j], side=side, risk=risk, g=g, strat=name if name != "S15e" else "S15a",
                        leg_size=r.leg_size, depth=r.depth))
    t = pd.DataFrame(out)
    t["r"] = (t.g - COST) / t.risk; t["r2"] = (t.g - 2 * COST) / t.risk
    return t


# ----------------------------------------------------------------- AI mind context
def context(t: pd.DataFrame, h1: pd.DataFrame) -> pd.DataFrame:
    ev = pd.to_datetime(pd.read_csv("/tmp/hfdata/data/events/high_impact_events.csv").event_utc, utc=True).dt.tz_localize(None).sort_values().values
    ts = t.t.values
    k = np.searchsorted(ev, ts)
    nxt = np.where(k < len(ev), (ev[np.minimum(k, len(ev) - 1)] - ts) / np.timedelta64(1, "m"), 1e5)
    prv = np.where(k > 0, (ts - ev[np.maximum(k - 1, 0)]) / np.timedelta64(1, "m"), 1e5)
    X = pd.DataFrame(dict(min_to_event=nxt, min_since_event=prv))
    day = pd.DatetimeIndex(t.t).normalize() - pd.Timedelta("1D")          # only the previous day's values
    def fred(s):
        x = pd.read_csv(f"/tmp/ctx/{s}.csv", na_values=".")
        return pd.Series(x.iloc[:, 1].astype(float).values, index=pd.to_datetime(x.iloc[:, 0])).dropna()
    def at(s, lag="0D"):
        return s.reindex(day - pd.Timedelta(lag), method="ffill").values
    vix, dx, ry, ff = fred("VIXCLS"), fred("DTWEXBGS"), fred("DFII10"), fred("DFF")
    X["vix"] = at(vix); X["vix_chg5"] = X.vix - at(vix, "7D")
    X["dxy_pct5"] = at(dx) / at(dx, "7D") - 1
    X["realyld_chg5"] = at(ry) - at(ry, "7D")
    X["fed_chg90"] = at(ff) - at(ff, "90D")
    g = pd.read_excel("/tmp/ctx/gpr.xls")
    g = pd.Series(g.GPRD.values, index=pd.to_datetime(g.DAY.astype(str), format="%Y%m%d")).dropna()
    X["gpr"] = at(g); X["gpr_chg7"] = X.gpr - at(g, "7D")
    tv = pd.read_parquet("/tmp/hfdata/data/training/xauusd_H1_train.parquet", columns=["time_utc", "tick_volume_ratio"])
    tv = pd.Series(tv.tick_volume_ratio.values, index=pd.DatetimeIndex(tv.time_utc).tz_localize(None) + pd.Timedelta("1h"))
    tv = tv[~tv.index.duplicated()]
    X["tick_vol_ratio"] = tv.sort_index().reindex(pd.DatetimeIndex(t.t), method="ffill").values
    a = S.atr(h1); reg = (a / a.rolling(500).median())
    reg.index = reg.index + pd.Timedelta("1h")
    X["atr_regime"] = reg.reindex(pd.DatetimeIndex(t.t), method="ffill").values
    a1 = a.copy(); a1.index = a1.index + pd.Timedelta("1h")
    ah = a1.reindex(pd.DatetimeIndex(t.t), method="ffill").values
    X["hour"] = pd.DatetimeIndex(t.t).hour; X["dow"] = pd.DatetimeIndex(t.t).dayofweek
    X["leg_atr"] = t.leg_size.values / ah; X["depth"] = t.depth.values; X["stop_atr"] = t.risk.values / ah
    X["strat"] = t.strat.map({"S15a": 0, "H2": 1, "S15d": 2}).values; X["side"] = t.side.values
    return X


def ai_mind(pool: pd.DataFrame, h1) -> tuple[pd.DataFrame, dict]:
    from sklearn.ensemble import HistGradientBoostingClassifier
    pool = pool.sort_values("t").reset_index(drop=True)
    X = context(pool, h1); y = (pool.r > 0).astype(int).values; yr = pd.DatetimeIndex(pool.t).year.values
    keep = np.zeros(len(pool), bool); test = np.zeros(len(pool), bool); years = []
    for Y in range(2012, int(yr.max()) + 1):
        tr, te = yr < Y, yr == Y
        if te.sum() < 20:
            continue
        m = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, max_leaf_nodes=15, random_state=0)
        m.fit(X[tr], y[tr])
        cut = np.quantile(m.predict_proba(X[tr])[:, 1], 1 / 3)
        k = m.predict_proba(X[te])[:, 1] >= cut
        keep[te] = k; test[te] = True
        years.append(dict(year=Y, all=int(te.sum()), kept=int(k.sum()), avg_r_all=round(float(pool.r[te].mean()), 4),
                          avg_r_kept=round(float(pool.r[te][k].mean()), 4) if k.any() else None))
    kept = pool[keep]
    a, b = kept[kept.t < pd.Timestamp("2019-01-01")], kept[kept.t >= pd.Timestamp("2019-01-01")]
    res = dict(test_trades=int(test.sum()), avg_r_test_all=round(float(pool.r[test].mean()), 4), kept=int(len(kept)),
               win_pct_kept=round(float((kept.r > 0).mean() * 100), 1), avg_r_kept=round(float(kept.r.mean()), 4),
               avg_r_2012_2018=round(float(a.r.mean()), 4), avg_r_2019_2026=round(float(b.r.mean()), 4),
               avg_r_2x_cost=round(float(kept.r2.mean()), 4), total_r=round(float(kept.r.sum()), 1), years=years)
    res["pass_alone"] = bool(len(kept) >= 300 and res["avg_r_2012_2018"] >= 0.05 and res["avg_r_2019_2026"] >= 0.05
                             and res["avg_r_2x_cost"] > 0)
    return kept, res


def main(path, pkl):
    m1 = S.load_m1(path)
    h1 = m1.resample("1h").agg(S.AGG).dropna()
    frames = {}
    for bar in ("5min", "1min"):
        d, sess = ltf_frame(m1, bar)
        up, dn = bias(m1, d.index + pd.Timedelta(bar))
        frames[bar] = (d, sess, up, dn)
    res, pool = {}, []
    for name in ("S15a", "S15b", "S15c", "S15d", "S15e"):
        t = trades(name, m1, h1, frames)
        t.to_csv(f"/tmp/scalp15_{name}.csv", index=False)
        res[name] = S.verdict(t)
        res[name]["with_bot"] = S.with_bot(t, pkl, m1.index[0], m1.index[-1])
        res[name]["pass"] = res[name]["pass_alone"] and res[name]["with_bot"]["adds"]
        print(name, {k: v for k, v in res[name].items()}, flush=True)
        if name in ("S15a", "S15c", "S15d"):
            pool.append(t)
    kept, r = ai_mind(pd.concat(pool), h1)
    r["with_bot"] = S.with_bot(kept, pkl, pd.Timestamp("2012-01-01"), m1.index[-1])
    r["pass"] = r["pass_alone"] and r["with_bot"]["adds"]
    res["S15f AI mind"] = r
    print("S15f", {k: v for k, v in r.items() if k != "years"}, flush=True)
    out = Path(__file__).resolve().parents[1] / "reports" / "scalp15-2026-12-04.json"
    out.write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
