"""A568 (24 Dec 2026): stepped trailing stops on top of v2.2's lock (+0.5R once +1.5R), asked by Akhil ("move the stop
step by step / % wise", "use the ML"). Same entries and method as research/exits_v21.py (v1.8 list, 2016-2026, fixed $10K,
OANDA 1-minute, $0.20 an ounce on every new exit). Steps lock R levels; "keep" keeps a share of the best open profit;
"atr" trails k x ATR(14, M15, last closed bar) behind the best price. Then a walk-forward pick: for each setup and
volatility third, the exit that made most money in 2016 - mid 2021 is used on mid 2021 - 2026 only (never seen).
Usage (from 07-trading): python3 research/exits_v23.py /tmp/oanda_m1.parquet. Research only."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
SPREAD, SPLIT = 0.20, pd.Timestamp("2021-07-01")
N = np.nan
# name: (step1 at, to, step2 at, to, step3 at, to, keep from R, keep share, atr from R, atr k)
VARIANTS = {
    "v2.1 (no lock)":            (N, 0, N, 0, N, 0, N, 0, N, 0),
    "v2.2 lock 0.5 at 1.5":      (1.5, .5, N, 0, N, 0, N, 0, N, 0),
    "steps 1.5/2.5/4 -> .5/1.5/3": (1.5, .5, 2.5, 1.5, 4, 3, N, 0, N, 0),
    "steps 1.5/2.5/4 -> .5/1/2": (1.5, .5, 2.5, 1, 4, 2, N, 0, N, 0),
    "steps 1.5/3/5 -> .5/1.5/3": (1.5, .5, 3, 1.5, 5, 3, N, 0, N, 0),
    "steps 1.5/3/5 + keep 70% from 5R": (1.5, .5, 3, 1.5, 5, 3, 5, .7, N, 0),
    "lock 1.5 + keep 40% from 2.5R": (1.5, .5, N, 0, N, 0, 2.5, .4, N, 0),
    "lock 1.5 + keep 50% from 3R": (1.5, .5, N, 0, N, 0, 3, .5, N, 0),
    "lock 1.5 + keep 60% from 4R": (1.5, .5, N, 0, N, 0, 4, .6, N, 0),
    "lock 1.5 + ATR x3 from 2R": (1.5, .5, N, 0, N, 0, N, 0, 2, 3),
    "lock 1.5 + ATR x5 from 2R": (1.5, .5, N, 0, N, 0, N, 0, 2, 5),
    "lock 1.5 + ATR x8 from 2R": (1.5, .5, N, 0, N, 0, N, 0, 2, 8),
    "lock 1.5 + ATR x5 from 3R": (1.5, .5, N, 0, N, 0, N, 0, 3, 5),
    "AKHIL v2.2b: .5->BE, 1.5->.5, 2.5->1.5, keep 60% from 4R": (.5, .05, 1.5, .5, 2.5, 1.5, 4, .6, N, 0),
    "middle: +.5R stop to -.5R, then v2.2": (.5, -.5, 1.5, .5, N, 0, N, 0, N, 0),
    "middle: +.75R stop to -.25R, then v2.2": (.75, -.25, 1.5, .5, N, 0, N, 0, N, 0),
    "middle: +1R stop to BE, then v2.2": (1, .05, 1.5, .5, N, 0, N, 0, N, 0),
    "middle: +.5R stop to -.25R, +1R BE, then v2.2": (.5, -.25, 1, .05, 1.5, .5, N, 0, N, 0),
}


@njit(cache=True)
def manage(o, h, l, atr, a, x, s, entry, stop, r_orig, v, spread):
    risk = abs(entry - stop)
    d = o[a] - (entry - spread if s > 0 else entry)
    cur = stop; peak = 0.0; best = entry
    for i in range(a, x):
        adv = (l[i] if s > 0 else h[i] + spread) - d
        fav = (h[i] if s > 0 else l[i] + spread) - d
        if cur != stop:
            if (s > 0 and adv <= cur) or (s < 0 and adv >= cur):
                px = cur; oi = o[i] - d
                if (s > 0 and oi < cur) or (s < 0 and oi + spread > cur):
                    px = oi if s > 0 else oi + spread
                return s * (px - entry) / risk, i, peak
        elif (s > 0 and adv <= stop) or (s < 0 and adv >= stop):
            return r_orig, x, peak
        pk = s * (fav - entry) / risk
        if pk > peak:
            peak = pk; best = fav
        want = -1e9
        for k in range(3):
            at = v[2 * k]; to = v[2 * k + 1]
            if at == at and peak >= at:
                want = max(want, to)
        if v[6] == v[6] and peak >= v[6]:
            want = max(want, v[7] * peak)
        if v[8] == v[8] and peak >= v[8] and atr[i] == atr[i]:
            want = max(want, s * (best - s * v[9] * atr[i] - entry) / risk)
        if want > -1e9:
            lk = entry + s * want * risk
            cur = max(cur, lk) if s > 0 else min(cur, lk)
    return r_orig, x, peak


def atr_m15(m: pd.DataFrame) -> np.ndarray:
    b = m.resample("15min").agg({"high": "max", "low": "min", "close": "last"}).dropna()
    tr = pd.concat([b.high - b.low, (b.high - b.close.shift()).abs(), (b.low - b.close.shift()).abs()], axis=1).max(axis=1)
    a = tr.rolling(14).mean().shift(1)                     # last closed bar only
    return a.reindex(m.index, method="ffill").values


def stats(t, r, end, mask=None) -> dict:
    k = np.ones(len(t), bool) if mask is None else mask
    usd = r[k] * t.risk_px.values[k] * t.lot.values[k] * 100.0
    s = pd.Series(usd, index=pd.DatetimeIndex(end[k])).sort_index(); eq = s.cumsum()
    yrs = pd.Series(usd, index=t.t_in.dt.year.values[k]).groupby(level=0).sum()
    return dict(trades=int(k.sum()), win=round(float((r[k] > 0).mean()), 3), usd=round(float(usd.sum())),
                usd_cost2=round(float((usd - 20.0 * t.lot.values[k]).sum())), max_dd=round(float((eq.cummax() - eq).max())),
                worst_year=round(float(yrs.min())), losing_years=int((yrs < 0).sum()))


def main(path):
    import live_gates as L
    m = L.load(path); o, h, l = m.open.values, m.high.values, m.low.values; idx = m.index.values; atr = atr_m15(m)
    d = pd.read_csv(HERE / "validation" / "final-bot-account-trades.csv", parse_dates=["t_in", "t_out"])
    t = d[d.variant == "v1.8"].sort_values("t_in").reset_index(drop=True)
    t = t[(t.t_in >= m.index[0]) & (t.t_out <= m.index[-1])].reset_index(drop=True)
    t["risk_px"] = (t.entry - t.stop).abs()
    a = np.searchsorted(idx, t.t_in.values); x = np.minimum(np.searchsorted(idx, t.t_out.values), len(idx) - 1)
    s = np.where(t.side.astype(str).isin(["1", "buy", "1.0"]), 1, -1)
    R, E = {}, {}
    for vn, v in VARIANTS.items():
        vv = np.array(v, dtype=np.float64); rr = np.empty(len(t)); pp = np.empty(len(t)); ee = np.empty(len(t), dtype="datetime64[ns]")
        for j in range(len(t)):
            r, e, pk = manage(o, h, l, atr, int(a[j]), int(x[j]), int(s[j]), float(t.entry.iat[j]), float(t.stop.iat[j]), float(t.r.iat[j]), vv, SPREAD)
            rr[j] = r; ee[j] = idx[e] if e < x[j] else np.datetime64(t.t_out.iat[j]); pp[j] = pk
        R[vn], E[vn] = rr, ee
        st = stats(t, rr, ee); st["profit_to_loss"] = int(((pp >= 0.5) & (rr < 0)).sum()); st["full_loss_after_+0.5R"] = int(((pp >= 0.5) & (rr <= -0.9)).sum())
        cut = (t.r.values > 0.5) & (rr < 0.25); st["winners_cut_near_zero"] = int(cut.sum()); st["R_given_up_by_cut_winners"] = round(float((t.r.values - rr)[cut].sum()), 1)
        print("ROW", vn, json.dumps(st), flush=True)
    # walk-forward pick by setup x volatility third (thirds cut on the training years only)
    vol = atr[a] / t.entry.values; tr = (t.t_in < SPLIT).values; te = ~tr
    cuts = np.nanquantile(vol[tr], [1 / 3, 2 / 3]); third = np.digitize(vol, cuts)
    names = list(VARIANTS); usd = {vn: R[vn] * t.risk_px.values * t.lot.values * 100.0 for vn in names}
    pick_r = R["v2.2 lock 0.5 at 1.5"].copy(); pick_e = E["v2.2 lock 0.5 at 1.5"].copy(); chosen = {}
    for nm in t.name.unique():
        for th in range(3):
            g = (t.name == nm).values & (third == th)
            best = max(names, key=lambda vn: usd[vn][g & tr].sum()) if (g & tr).sum() >= 30 else "v2.2 lock 0.5 at 1.5"
            chosen[f"{nm} | vol third {th}"] = best
            pick_r[g & te] = R[best][g & te]; pick_e[g & te] = E[best][g & te]
    print("PICKS", json.dumps(chosen))
    for vn in ["v2.1 (no lock)", "v2.2 lock 0.5 at 1.5"]:
        print("TEST_ONLY", vn, json.dumps(stats(t, R[vn], E[vn], te)))
    print("TEST_ONLY", "walk-forward pick", json.dumps(stats(t, pick_r, pick_e, te)))
    best_fixed = max(names, key=lambda vn: usd[vn][tr].sum())
    print("TEST_ONLY", f"best on train years: {best_fixed}", json.dumps(stats(t, R[best_fixed], E[best_fixed], te)))
    print("VARIANTS_TRIED", len(VARIANTS) + 2)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
