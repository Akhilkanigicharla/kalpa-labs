"""A640: do the formulas and reel ideas Akhil sent make the final brain better as EXTRA inputs? Its 103 inputs stay as they are.
Which formula, from which picture or reel, and the pass marks: research/reels-2026-12-31.md (written before any result).
Usage (from 07-trading): python3 research/fb_plus.py FB_DIR M1_VOL.parquet SILVER_DIR GVZ.csv OUT.json
FB_DIR holds fb_trades, fb_inputs and fb_arrays of a finished fb_run.py. Research only: no server, no orders."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import fb_run as B  # noqa: E402
import gq_judge as J  # noqa: E402
import gq_models as MD  # noqa: E402
import gq_sim as Q  # noqa: E402
import reels_dec31 as Z  # noqa: E402
from learn import market as K  # noqa: E402

T = pd.Timedelta


def ohlc(m, rule):
    b = m.resample(rule).agg(dict(open="first", high="max", low="min", close="last", vol="sum")).dropna(); b["end"] = b.index + pd.Timedelta(rule); return b


def daily_formulas(d, vol_index):
    """One row a closed day. Names: the formula in the picture, reel or the 49-formula tool."""
    r = np.log(d.close / d.close.shift()); f = pd.DataFrame(index=d.index); year = np.sqrt(252)
    ew = np.sqrt((r ** 2).ewm(alpha=0.06, adjust=False, min_periods=60).mean()); f["ewma_vol"] = ew * year
    gk = 0.5 * np.log(d.high / d.low) ** 2 - (2 * np.log(2) - 1) * np.log(d.close / d.open) ** 2; f["garman_klass"] = np.sqrt(gk.clip(lower=0).rolling(20).mean()) * year
    f["parkinson_to_close"] = np.sqrt((np.log(d.high / d.low) ** 2 / (4 * np.log(2))).rolling(20).mean()) / r.rolling(20).std()
    long = (r ** 2).expanding(250).mean().values; v = np.full(len(r), np.nan); x = (r ** 2).values                       # GARCH(1,1), usual daily weights 0.06 and 0.92
    for i in range(251, len(r)):
        v[i] = 0.02 * long[i] + 0.06 * x[i] + 0.92 * (v[i - 1] if np.isfinite(v[i - 1]) else long[i])
    f["garch_to_ewma"] = np.sqrt(v) / ew.values
    real = r.rolling(21).std() * year; f["variance_premium"] = (vol_index / 100) ** 2 - real ** 2; f["tsmom_12m"] = np.log(d.close / d.close.shift(252)) / (ew * year); f["sharpe_60d"] = r.rolling(60).mean() / r.rolling(60).std()
    down = np.sqrt((r.clip(upper=0) ** 2).rolling(60).mean()); f["sortino_60d"] = r.rolling(60).mean() / down; f["drawdown_250d"] = d.close / d.close.rolling(250).max() - 1
    f["cvar_250d"] = r.rolling(250).apply(lambda w: np.sort(w)[:12].mean(), raw=True) / ew; f["skew_60d"] = r.rolling(60).skew(); f["kurtosis_60d"] = r.rolling(60).kurt()
    f["vol_clustering"] = r.abs().rolling(120).corr(r.abs().shift()); return f


def hourly_formulas(h, m):
    c = np.log(h.close); r = c.diff(); f = pd.DataFrame(index=h.index); n = 120
    f["autocorrelation"] = r.rolling(n).corr(r.shift()); var = {k: (c - c.shift(k)).rolling(500).var() for k in (1, 4, 16, 64)}; ks = np.log(np.array([1, 4, 16, 64])); ys = np.stack([np.log(var[k]) for k in var], 1); f["hurst"] = ((ys - ys.mean(1, keepdims=True)) * (ks - ks.mean())).sum(1) / ((ks - ks.mean()) ** 2).sum() / 2
    lag = c.shift(); b = r.rolling(n).cov(lag) / lag.rolling(n).var(); f["ou_half_life"] = np.where(b < 0, np.log(2) / -b.clip(upper=-1e-4), 500.0); f["zscore_120h"] = (c - c.rolling(n).mean()) / c.rolling(n).std()
    dm = m.close.diff(); cov = dm.rolling(240).cov(dm.shift()); roll = 2 * np.sqrt((-cov).clip(lower=0)); f["roll_spread"] = roll.reindex(h.end - T("1min"), method="ffill", limit=10).values
    signed = (np.sign(dm) * m.vol).rolling(60).sum().reindex(h.end - T("1min"), method="ffill", limit=10).values; s = pd.Series(signed, index=h.index); dp = h.close.diff(); f["kyle_lambda"] = dp.rolling(n).cov(s) / s.rolling(n).var() * s.rolling(n).std()
    o, hi, lo, cl = h.open, h.high, h.low, h.close; rg = (hi - lo).clip(lower=1e-6); body = (cl - o).abs(); lw, uw = np.minimum(o, cl) - lo, hi - np.maximum(o, cl)
    f["cdl_hammer_star"] = np.where((lw > 2 * body) & (uw < 0.3 * rg), 1, np.where((uw > 2 * body) & (lw < 0.3 * rg), -1, 0)); po, pc = o.shift(), cl.shift()
    f["cdl_engulfing"] = np.where((pc < po) & (cl > o) & (cl > po) & (o <= pc), 1, np.where((pc > po) & (cl < o) & (cl < po) & (o >= pc), -1, 0)); o2, c2, small = o.shift(2), cl.shift(2), body.shift() < 0.3 * rg.shift()
    f["cdl_morning_evening"] = np.where((c2 < o2) & small & (cl > (o2 + c2) / 2) & (cl > o), 1, np.where((c2 > o2) & small & (cl < (o2 + c2) / 2) & (cl < o), -1, 0)); return f


def kalman_z(y, x, q=1e-6, r=1e-4):
    """Gold on silver with a slowly moving slope and level; the last surprise in its own standard deviations."""
    b = np.zeros(2); P = np.eye(2); out = np.full(len(y), np.nan); ok = np.isfinite(y) & np.isfinite(x); started = False
    for i in np.flatnonzero(ok):
        h = np.array([x[i], 1.0])
        if not started:
            b = np.array([0.0, y[i]]); started = True; continue
        P = P + q * np.eye(2); e = y[i] - h @ b; S = h @ P @ h + r; g = P @ h / S; b = b + g * e; P = P - np.outer(g, h @ P); out[i] = e / np.sqrt(S)
    return out


SIGNED = {"tsmom_12m", "sharpe_60d", "sortino_60d", "skew_60d", "zscore_120h", "cdl_hammer_star", "cdl_engulfing", "cdl_morning_evening", "range_30min", "sweep_yesterday", "gold_silver_20d", "gold_silver_60d", "gold_silver_kalman", "iv_wall_day", "iv_wall_week"}


def extras(m, ti, side, entry, silver, vol):
    """Every extra input at each entry, from bars that had closed. -> formulas, reels"""
    d, h = ohlc(m, "1D"), ohlc(m, "1h"); known = Z.gvz(vol, d.index); D, H = daily_formulas(d, known), hourly_formulas(h, m); t = ti.values
    jd, jh = np.searchsorted(d.end.values, t, "right") - 1, np.searchsorted(h.end.values, t, "right") - 1

    def pick(f, j):
        v = f.values.astype(float)[np.maximum(j, 0)]; v[j < 0] = np.nan; return pd.DataFrame(v, columns=f.columns)
    F = pd.concat([pick(D, jd), pick(H, jh)], axis=1); k = K.Market(m); day = ti.normalize(); days = pd.DatetimeIndex(np.unique(day)); at = np.searchsorted(days.values, day.values); W = pd.DataFrame(index=range(len(ti)))
    s0 = Z.opening(k, days, "America/New_York", "9h30min"); i0, i1 = Z.at(k, s0), Z.at(k, s0 + T("30min")); hi = np.array([k.h[a:b].max() if b - a > 15 else np.nan for a, b in zip(i0, i1)]); lo = np.array([k.l[a:b].min() if b - a > 15 else np.nan for a, b in zip(i0, i1)])
    late = t >= (s0 + T("30min")).values[at]; W["range_30min"] = np.where(late, (entry - (hi + lo)[at] / 2) / np.maximum(hi - lo, 0.2)[at], np.nan)
    b5 = Z.m5(k); g = b5.index.normalize(); ph, pl = d.high.shift().reindex(g).values, d.low.shift().reindex(g).values; sw = np.where((b5.low < pl) & (b5.close > pl), 1.0, np.where((b5.high > ph) & (b5.close < ph), -1.0, np.nan)); last = pd.Series(sw, index=b5.index).groupby(g).ffill().fillna(0.0).values
    j5 = np.searchsorted(b5.end.values, t, "right") - 1; W["sweep_yesterday"] = np.where((j5 >= 0) & (g.values[np.maximum(j5, 0)] == day.values), last[np.maximum(j5, 0)], 0.0)
    for n in (20, 60):
        W[f"gold_silver_{n}d"] = Z.silver_z(k, silver, n).reindex(h.index).values[np.maximum(jh, 0)]
    sv = pd.concat([pd.read_parquet(f) for f in sorted(Path(silver).glob("OANDA_XAGUSD*.parquet"))]); sv = pd.Series(np.log(sv["close"].astype(float).values), index=K.to_server(pd.to_datetime(sv["time"], unit="s", utc=True))).sort_index(); sv = sv[~sv.index.duplicated()].reindex(h.index).ffill(limit=6)
    W["gold_silver_kalman"] = kalman_z(np.log(h.close).values, sv.values)[np.maximum(jh, 0)]; v = Z.gvz(vol, days).values[at] / 100; first = pd.Series(k.o, index=k.idx); od = first.groupby(k.idx.normalize()).first().reindex(day).values
    wk = k.idx.normalize() - pd.to_timedelta(k.idx.weekday, unit="D"); ow = first.groupby(wk).first().reindex(day - pd.to_timedelta(day.weekday, unit="D")).values; W["iv_wall_day"] = (entry - od) / (od * v / np.sqrt(252)); W["iv_wall_week"] = (entry - ow) / (ow * v * np.sqrt(5 / 252))
    for f in (F, W):
        for c in f:
            if c in SIGNED:
                f[c] = f[c] * side
        f.replace([np.inf, -np.inf], np.nan, inplace=True)
    return F, W


def main(argv):
    fb, price, silver, vol, out = argv[:5]; t, F, z = B.load(fb); ok, Y, end = z["ok"], z["Y"], z["end"]; m = B.prices(price); m = m.rename(columns={c: "vol" for c in m.columns if c.lower().startswith("vol")}); ti = pd.DatetimeIndex(t.t_in); side, entry = t.side.values.astype(float), t.entry.values.astype(float)
    A, W = extras(m, ti, side, entry, silver, vol); print("EXTRA", list(A), list(W), "filled", {c: round(float(x[c].notna().mean()), 2) for x in (A, W) for c in x}, flush=True)
    rng = np.random.default_rng(4); bad = 0; pickd = rng.choice(np.flatnonzero(ok & (ti >= "2013-01-01")), int(argv[5]) if len(argv) > 5 else 60, replace=False)                # leak test: nothing after the entry minute exists
    for j in pickd:
        cut = m[(m.index < ti[j]) & (m.index >= ti[j] - T("1500D"))]; a, w = extras(cut, ti[[j]], side[[j]], entry[[j]], silver, vol)
        for new, old in ((a, A), (w, W)):
            for c in new:
                p, q = float(new[c].iloc[0]), float(old[c].iloc[j])
                if c in ("cvar_250d", "garch_to_ewma", "gold_silver_kalman"):
                    if np.isfinite(p) and np.isfinite(q) and abs(p - q) > 0.05 * (1 + abs(q)): bad += 1; print("LEAK?", c, ti[j], p, q)
                elif np.isfinite(p) != np.isfinite(q) or (np.isfinite(p) and abs(p - q) > 1e-3 * (1 + abs(q))):
                    bad += 1; print("LEAK?", c, ti[j], p, q)
    print("LEAK_TEST trades", len(pickd), "inputs changed", bad, flush=True); yr = ti.year.values; n = len(t); have = None

    def brain(X):
        P = np.full(n, np.nan); v = X.values.astype(float)
        for _, tr, te in MD.folds(t.t_in.values, end, range(2015, 2027)):
            tr, te = tr[ok[tr]], te[ok[te]]; P[te] = B.fit(v[tr], Y[tr, 0]).predict(v[te])
        return P

    def sizes(P):
        s = np.ones(n); h = np.isfinite(P)
        for y in range(2017, 2027):
            s[h & (yr == y)] = B.tier(P[h & (yr == y)], P[h & (yr >= y - 2) & (yr < y)], True)[0]
        return s
    ix = np.flatnonzero(yr >= 2017); part = t.iloc[ix].reset_index(drop=True); cols = ("A_r", "A_end", "A_safe"); g = [z[c][ix] for c in cols]; pk = z["A_peak"][ix]

    def account(s, double=True):
        return Q.account(part, *g, s[ix], True, double)

    def judge(name, P, s, res, show=True):
        acc, one = account(s), account(s, False); v = {"rank": {f"{a}-{b}": round(float(pd.Series(P[k]).corr(pd.Series(Y[k, 0]), method="spearman")), 4) for a, b in ((2017, 2024), (2025, 2026)) for k in [np.isfinite(P) & (yr >= a) & (yr <= b)]} if P is not None else None}
        for lab, a, sp in (("2017-2024 double costs", acc, J.SEL), ("2025-2026 double costs", acc, J.WEAK), ("2017-2024 normal costs", one, J.SEL), ("2025-2026 normal costs", one, J.WEAK)):
            v[lab] = {k: x for k, x in J.row(a, pk, *sp).items() if k in ("trades", "profit", "worst_drop", "winners", "losers", "pf")}
        res[name] = v
        if show: print("ROW", name, json.dumps(v), flush=True)
        return v
    res = {}; P0 = brain(F); s0 = sizes(P0); judge("v2.7 brain, its 103 inputs", P0, s0, res); kept = {}
    for nm, X in (("+ formulas", A), ("+ reel ideas", W), ("+ formulas and reel ideas", pd.concat([A, W], axis=1))):
        P = brain(pd.concat([F.reset_index(drop=True), X], axis=1)); kept[nm] = P; judge(nm, P, sizes(P), res)
    k = A.shape[1] + W.shape[1]; noise = []
    for sd in range(10):                                                                             # the same number of made-up inputs: what luck alone does
        X = pd.DataFrame(np.random.default_rng(100 + sd).normal(size=(n, k)), columns=[f"noise{i}" for i in range(k)]); P = brain(pd.concat([F.reset_index(drop=True), X], axis=1)); noise.append(judge(f"noise {sd}", P, sizes(P), res, False))
    print("NOISE profit 2017-2024", [v["2017-2024 double costs"]["profit"] for v in noise], "2025-2026", [v["2025-2026 double costs"]["profit"] for v in noise], "rank", [list(v["rank"].values()) for v in noise], flush=True)
    vt = np.clip(np.nanmedian(A.ewma_vol) / A.ewma_vol.values, 0.5, 1.5); vt = np.where(np.isfinite(vt), vt, 1.0); judge("size: volatility target only", None, vt, res); judge("size: brain x volatility target", None, np.minimum(s0 * vt, 3.0), res)
    kel = np.ones(n)                                                                                  # Kelly: a quarter of p - (1-p)/b per score third, from earlier years only
    for y in range(2017, 2027):
        past = np.isfinite(P0) & (yr < y) & (end < np.datetime64(f"{y}-01-01")); q = np.quantile(P0[past], [1 / 3, 2 / 3]); now = np.isfinite(P0) & (yr == y); a, b = np.searchsorted(q, P0[past]), np.searchsorted(q, P0[now]); f = []
        for c in range(3):
            r = Y[past, 0][a == c]; p = (r > 0).mean(); w = r[r > 0].mean() / max(1e-9, -r[r <= 0].mean()); f.append(p - (1 - p) / w)
        kel[now] = np.clip(np.maximum(np.array(f), 0)[b] * 0.25 / 0.0025, 0.5, 3.0)
    judge("size: quarter Kelly", None, kel, res); one = {}                                              # each input alone against the result
    for c in list(A) + list(W):
        x = (A if c in A else W)[c].values; one[c] = [round(float(pd.Series(x[q]).corr(pd.Series(Y[q, 0]), method="spearman")), 3) for a, b in ((2010, 2016), (2017, 2024), (2025, 2026)) for q in [np.isfinite(x) & ok & (yr >= a) & (yr <= b)]]
    print("SINGLE rank correlation 2010-16, 2017-24, 2025-26", json.dumps(one), flush=True); Path(out).write_text(json.dumps(dict(rows=res, single=one, leak_trades=len(pickd), leak_bad=bad, extra=k), indent=1, default=str)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
