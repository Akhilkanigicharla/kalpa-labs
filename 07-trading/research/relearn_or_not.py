"""A668: does a brain that learns again earn more than one that never does? Rule written first: weekend-relearn-2027-01-02.md, "Never against weekly".
Usage: relearn_or_not.py fit YEAR FX PRICE EXT MACRO OUT_DIR | join PLAIN_PREDS NEW_DIR FX PRICE EXT MACRO | lot FB_DIR FX PRICE EXT MACRO. Simulated, research only: no server, no orders."""
from __future__ import annotations

import sys
from pathlib import Path

import weekend as W  # its path set-up first
import high_win as H
import lightgbm as lgb
import numpy as np
import pandas as pd

A, B, C, M5, S, ns = W.A, W.B, W.C, W.M5, W.S, W.ns; T0 = np.datetime64("2018-01-01", "ns"); SEEDS = range(3); FREQ = {"weekly": "W-MON", "monthly": "MS", "quarterly": "QS"}


def cuts(freq, a, b):
    """The learning moments of a stretch: each one answers until the next."""
    d = ns(pd.date_range(a, b, freq=FREQ[freq], inclusive="left").values); d = np.unique(np.r_[ns(np.array([a], "datetime64[ns]")), d]); return list(zip(d, np.r_[d[1:], ns(np.array([b], "datetime64[ns]"))]))


def learn(x, net, z):
    P = []
    for s in SEEDS: gb = {**H.GB, "random_state": s, "bagging_seed": s, "feature_fraction_seed": s}; P.append(np.column_stack([lgb.LGBMClassifier(**gb).fit(x, net > 0).predict_proba(z)[:, 1], lgb.LGBMRegressor(**gb).fit(x, np.clip(net, -1.2, 6)).predict(z)]))
    return np.mean(P, axis=0)


def fit(year, fx, price, ext, macro, out):
    y = int(year); m, tp, t, n, Z, X = M5.ready(fx, price, ext, macro); net, end, tin = Z.net.values, ns(Z.end.values), ns(np.r_[t, t]); D = {k: np.full((2 * n, 2), np.nan, np.float32) for k in ("never", "weekly", "monthly")}; a, b = f"{y}-01-01", f"{y + 1}-01-01"
    k = np.flatnonzero((tin >= np.datetime64(a)) & (tin < np.datetime64(b))); tr = np.flatnonzero(end < T0); D["never"][k] = learn(X[tr], net[tr], X[k])
    for f in ("weekly", "monthly"):
        for u, v in cuts(f, a, b):
            te = np.flatnonzero((tin >= u) & (tin < v)); tr = np.flatnonzero(end < u)
            if len(te): D[f][te] = learn(X[tr], net[tr], X[te])
        print("fitted", y, f, flush=True)
    Path(out).mkdir(parents=True, exist_ok=True); np.savez_compressed(Path(out) / f"{y}.npz", k=k, **{q: v[k] for q, v in D.items()})


def verdict(name, when, new, old_when, old):
    """Weekly sums of both, redrawn 10,000 times together: the share of draws in which learning again made more."""
    for tag, a, b in (("2018 to 2024, decides", "2018-01-01", "2025-01-01"), ("2025 to 2026, looked at once", "2025-01-01", "2027-01-01")):
        ix = pd.date_range(a, b, freq="W"); w = lambda d, r: pd.Series(r, index=pd.DatetimeIndex(d)).pipe(lambda s: s[(s.index >= a) & (s.index < b)]).resample("W").sum().reindex(ix, fill_value=0.0).values; d = w(when, new) - w(old_when, old); i = np.random.default_rng(668).integers(0, len(d), (10000, len(d)))  # noqa: E731
        print(f"RELEARN | {name} | {tag} | more in risks than never", round(float(d.sum()), 1), "| share of the redrawn weeks in which it made more", round(float((d[i].sum(1) > 0).mean()), 3), flush=True)


def join(plain, new, fx, price, ext, macro):
    m, tp, t, n, Z, _ = M5.ready(fx, price, ext, macro, False); tin = ns(np.r_[t, t]); q = np.full((2 * n, 2), np.nan)
    for f in sorted(Path(plain).rglob("*.npz")): z = np.load(f); q[z["k"]] = np.mean([z[f"quarter-all-{s}"] for s in SEEDS], axis=0)
    V = {"quarterly": q} | {k: np.where((tin < T0)[:, None], q, np.nan) for k in ("never", "weekly", "monthly")}; R = {}
    for f in sorted(Path(new).rglob("*.npz")):
        z = np.load(f)
        for k in ("never", "weekly", "monthly"): V[k][z["k"]] = z[k]
    for k, v in V.items():
        u, w = M5.picks(v[:, 0], v[:, 1], t, n); keep = tin[u] >= T0; u, w = u[keep], w[keep]; z = Z.iloc[u].reset_index(drop=True); R[k] = (z.end.values, z.net.values * w); yr = pd.DatetimeIndex(z.end).year; rk = {f"{a}-{b}": round(S.rank(v[j, 0], Z.net.values[j] > 0), 4) for a, b in ((2018, 2021), (2022, 2024), (2025, 2026)) for j in [np.flatnonzero((tin >= np.datetime64(f"{a}-01-01")) & (tin < np.datetime64(f"{b + 1}-01-01")))]}
        print(f"HALF | {k} | orders, real wins, tiny wins, losers, above zero, real, dollars, worst drop, t, a day", {p: x for p, x in H.show(H.judge(z, w)).items() if p in ("2018-2024", "2022-2024", "2025-2026")}, "| ranking", rk, "| risks by year", {int(y): round(float(R[k][1][yr == y].sum()), 1) for y in range(2018, 2027)}, flush=True)
    for k in ("weekly", "monthly", "quarterly"): verdict(f"half-hour brain, {k}", *R[k], *R["never"])


def lot(fb, fx, price, ext, macro):
    rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index(); m = B.prices(price); tp = A.Test(m, rd(ext), rd(macro).ry); A.DAYS = tp.g.days; h1 = C.hourly(m); base = tp.book([tp.play(tp.F[n], name=n) for n in A.CORE]); F0 = C.inputs(m, h1, base.t_in, base.side.values, base.risk_px.values, A.ctx_for(base, fx, macro)); fbt, fbF, z = B.load(fb); ok = z["ok"]  # noqa: E731
    x = pd.concat([F0, fbF[ok]], ignore_index=True)[list(F0)].values.astype(float); y = np.r_[base.net.values, z["Y"][ok, 0]]; tin = np.r_[ns(base.t_in), ns(fbt.t_in)[ok]]; end = np.r_[ns(base.end), z["end"][ok].astype("datetime64[ns]")]; good, nb = np.isfinite(y), len(base); ti = tin[:nb]; go = lambda c, te: lgb.LGBMRegressor(random_state=B.SEED, **B.GB).fit(x[k := np.flatnonzero(good & (end < c))], np.clip(y[k], *B.MD.CLIP)).predict(x[te]); warm = np.full(nb, np.nan)  # noqa: E731
    for u, v in cuts("quarterly", "2016-01-01", "2018-01-01"): te = np.flatnonzero((ti >= u) & (ti < v)); warm[te] = go(u, te) if len(te) else []
    P = {k: warm.copy() for k in ("never", *FREQ)}; te = np.flatnonzero(ti >= T0); P["never"][te] = go(T0, te)
    for f in FREQ:
        for u, v in cuts(f, "2018-01-01", "2027-01-01"):
            te = np.flatnonzero((ti >= u) & (ti < v))
            if len(te): P[f][te] = go(u, te)
        print("fitted the lot brain", f, flush=True)
    w0 = tp.size(base, A.CORE)[0]; yr = pd.DatetimeIndex(ti).year.values; R = {}; keep = ti >= T0
    for k, p in ({"no brain, every lot the same": None} | P).items():
        s = np.ones(nb)
        for a in range(2018, 2027):                                                       # the limits for 0.5x, 1x and 1.5x move once a year, from the answers of the two years before, as in the bots
            if p is not None: lo, hi = np.quantile(p[(yr >= a - 2) & (yr < a) & np.isfinite(p)], [1 / 3, 2 / 3]); j = yr == a; s[j] = np.where(p[j] < lo, .5, np.where(p[j] < hi, 1.0, 1.5))
        w = np.where(keep, w0 * s, 0.0); R[k] = (base.end.values[keep], (base.net.values * w)[keep]); rk = {f"{a}-{b}": round(W.rank_ic(p[j], base.net.values[j]), 4) for a, b in ((2018, 2021), (2022, 2024), (2025, 2026)) for j in [np.flatnonzero((yr >= a) & (yr <= b))]} if p is not None else {}
        print(f"LOT | {k} | orders, real wins, tiny wins, losers, above zero, real, dollars, worst drop, t, a day", {q: v for q, v in H.show(A.judge(base, w)).items() if q in ("2018-2024", "2022-2024", "2025-2026")}, "| link with the result", rk, "| average size", round(float(s[keep].mean()), 3), flush=True)
    for k in FREQ: verdict(f"lot brain, {k}", *R[k], *R["never"])
    verdict("lot brain that never learns again, against no brain", *R["never"], *R["no brain, every lot the same"])


if __name__ == "__main__": {"fit": fit, "join": join, "lot": lot}[sys.argv[1]](*sys.argv[2:])
