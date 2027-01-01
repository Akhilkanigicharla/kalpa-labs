"""A655: the chosen line of the high win rate test, made steadier. Plan: high-win-2027-01-02.md, "The second round", written before any result of it.
Usage: high_win_more.py fit YEAR FX_DIR M1_VOL.parquet OUTSIDE.csv MACRO.csv OUT_DIR | join PREDICTIONS_DIR (the same files) OUT_DIR. Simulated, research only: no server, no orders, not investment advice."""
from __future__ import annotations

import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE / "validation")]
import all_asks as A  # noqa: E402
import fb_core as C  # noqa: E402
import fb_run as B  # noqa: E402
import high_win as H  # noqa: E402
import high_win_papers as P  # noqa: E402

say, CORE, STOP, N = A.say, A.CORE, 2.0, 10; SEEDS = range(5)


def ready(fx, price, ext, macro, inputs=True, names=False):
    rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index(); m = B.prices(price); tp = A.Test(m, rd(ext), rd(macro).ry); g = tp.g; A.DAYS = g.days; h1 = C.hourly(m)  # noqa: E731
    tr = pd.concat([h1.high - h1.low, (h1.high - h1.close.shift()).abs(), (h1.low - h1.close.shift()).abs()], axis=1).max(axis=1); atr = tr.ewm(alpha=1 / 14, adjust=False).mean(); atr.index = atr.index + pd.Timedelta(hours=1); i = H.moments(m, g.wide); t = m.index[i]; n = len(i); dist = np.maximum(STOP * atr.reindex(t, method="ffill").values, 1.5); R = []
    for s in (1, -1): R.append(tp.play(pd.DataFrame(dict(a=i, x=np.minimum(i + 1440, len(m) - 2), s=s, dist=dist, stop=np.nan, goal=np.inf, name="HIGH")), one=False, name="HIGH"))
    Z = pd.concat(R, ignore_index=True); X = None
    if inputs:
        q = pd.DataFrame(dict(t_in=np.r_[t, t], end=np.r_[t, t], side=np.r_[np.ones(n), -np.ones(n)].astype(int), net=0.0)); B.own = lambda *_: np.full((2 * n, 4), np.nan); F = pd.concat([C.inputs(m, h1, q.t_in, q.side.values, np.r_[dist, dist], A.ctx_for(q, fx, macro)).reset_index(drop=True), P.turned(P.features(m, i, macro), n)], axis=1); F = F.drop(columns=[c for c in F if c.startswith("own")]); X = F.values.astype(np.float32)
    return (m, tp, t, n, Z, X) + ((list(F),) if names else ())


def fit(year, fx, price, ext, macro, out):
    year = int(year); m, tp, t, n, Z, X = ready(fx, price, ext, macro); net = Z.net.values; end = Z.end.values.astype("datetime64[ns]"); tin = np.r_[t, t].astype("datetime64[ns]"); D = {}
    for cut, name in (((1,), "year"), ((1, 4, 7, 10), "quarter")):
        for k, mo in enumerate(cut):
            a = np.datetime64(pd.Timestamp(year, mo, 1), "ns"); b = np.datetime64(pd.Timestamp(year, cut[k + 1], 1) if k + 1 < len(cut) else pd.Timestamp(year + 1, 1, 1), "ns"); te = np.flatnonzero((tin >= a) & (tin < b)); tr = np.flatnonzero((end < a - np.timedelta64(10, "D")) & (tin < a))
            if not len(te) or len(tr) < 500: continue
            age = (a - tin[tr]) / np.timedelta64(365, "D")
            for w, ww in (("all", None), ("recent", .5 ** (age / 3))):
                if name == "year" and w == "recent": continue
                for s in SEEDS:
                    gb = {**H.GB, "random_state": s, "bagging_seed": s, "feature_fraction_seed": s}; c1 = lgb.LGBMClassifier(**gb).fit(X[tr], net[tr] > 0, sample_weight=ww); c2 = lgb.LGBMRegressor(**gb).fit(X[tr], np.clip(net[tr], -1.2, 6), sample_weight=ww); v = D.setdefault(f"{name}-{w}-{s}", np.full((2 * n, 2), np.nan, np.float32)); v[te, 0] = c1.predict_proba(X[te])[:, 1]; v[te, 1] = c2.predict(X[te])
        print("fitted", year, name, flush=True)
    k = np.flatnonzero(pd.DatetimeIndex(tin).year == year); Path(out).mkdir(parents=True, exist_ok=True); np.savez_compressed(Path(out) / f"{year}.npz", k=k, **{a: v[k] for a, v in D.items()})


def picks(pc, pe, t, n):
    """The chosen line's own rule: best side by chance among those with a positive estimate, the cut from the two years before, size by the earnings estimate."""
    v = np.where(pe > 0, pc, np.where(np.isfinite(pc), -1.0, np.nan)); up = np.where(np.nan_to_num(v[:n], nan=-9) >= np.nan_to_num(v[n:], nan=-9), np.arange(n), np.arange(n) + n); best, e, y1 = v[up], pe[up], t.year.values; w = np.zeros(n)
    for y in range(2013, 2027):
        ref = np.isfinite(best) & (y1 >= y - 2) & (y1 < y); k = np.flatnonzero((y1 == y) & np.isfinite(best))
        if ref.sum() < 1000: continue
        cut = np.sort(best[ref])[::-1][min(int(N * len(np.unique(t[ref].normalize()))), ref.sum() - 1)]; lo, hi = np.quantile(e[ref & (best >= cut)], [1 / 3, 2 / 3]); on = k[(best[k] >= cut) & (best[k] > -1)]; w[on] = np.where(e[on] < lo, .5, np.where(e[on] < hi, 1.0, 1.5))
    k = np.flatnonzero(w > 0); return up[k], w[k]


def join(preds, fx, price, ext, macro, out):
    m, tp, t, n, Z, _ = ready(fx, price, ext, macro, False); V = {}
    for f in sorted(Path(preds).rglob("*.npz")):
        z = np.load(f)
        for a in z.files:
            if a != "k": V.setdefault(a, np.full((2 * n, 2), np.nan))[z["k"]] = z[a]
    mean = lambda p, S=SEEDS: np.mean([V[f"{p}-{s}"] for s in S], axis=0); E = {"1 the chosen line again": V["year-all-0"], "2 five brains": mean("year-all"), "3 trained every quarter": V["quarter-all-0"], "4 five brains, every quarter": mean("quarter-all"), "5 five brains, every quarter, newer trades count more": mean("quarter-recent")}; base = tp.book([tp.play(tp.F[x], name=x) for x in CORE]); w0 = tp.size(base, CORE)[0]; Path(out).mkdir(parents=True, exist_ok=True)  # noqa: E731
    say("FORMULA alone", H.show(A.judge(base, w0)))
    for a, p in E.items():
        u, w = picks(p[:, 0], p[:, 1], t, n); q = Z.iloc[u].reset_index(drop=True); J = H.judge(q, w); say(f"MORE | {a}", H.show(J) | dict(left_out=J["2013-2021"]["skipped"])); net = q.net.values * w; yr = pd.DatetimeIndex(q.end).year; say(f"YEARS | {a} | sum of results in risks, and trades", {int(y): [round(float(net[yr == y].sum()), 1), int((yr == y).sum())] for y in range(2013, 2027)}); q.assign(w=w).to_parquet(Path(out) / f"{a[0]}.parquet")
        if a[0] in "45": b = pd.concat([q.assign(name=pd.DatetimeIndex(q.t_in).strftime("H%H%M"), w=.5 * w), base.assign(w=w0)]).sort_values("t_in", kind="stable").reset_index(drop=True); say(f"MORE | {a}, with the formula under one 2% limit", H.show(A.judge(b.drop(columns="w"), b.w.values, most=15)))
        r = np.random.default_rng(1); ok = np.flatnonzero(t.year >= 2013); L = [H.judge(Z.iloc[np.sort(r.choice(ok, len(u), replace=False)) + n * r.integers(0, 2, len(u))].reset_index(drop=True), w) for _ in range(10)]; say(f"RANDOM | {a} | 10 random picks as many as this line, average dollars", {k: round(float(np.mean([z[k]["profit"] for z in L]))) for k in L[0]})
        for extra, name in ((.0, "costs as in every test"), (.2, "$0.20 an ounce more"), (-.2, "$0.20 an ounce less")): z = q.assign(net=q.net - extra / q.risk_px, r=q.r - extra / q.risk_px); say(f"COSTS | {a} | {name}", {k: v["profit"] for k, v in H.judge(z, w).items()})


if __name__ == "__main__":
    dict(fit=fit, join=join)[sys.argv[1]](*sys.argv[2:])
