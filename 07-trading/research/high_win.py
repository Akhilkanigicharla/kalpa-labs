"""A654: the highest win rate that still earns. Plan and marks: high-win-2027-01-02.md, written before any result.
Usage: high_win.py STOP(1|2|4) EXIT(0|1|2) FX_DIR M1_VOL.parquet OUTSIDE.csv MACRO.csv OUT_DIR. Simulated, research only: no server, no orders, not investment advice."""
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
import gq_models as MD  # noqa: E402
import gq_sim as Q  # noqa: E402
import high_win_papers as P  # noqa: E402

say = A.say; Q.MIN_LOT_X = 1e9                                                             # 0.01 lot is taken whenever it fits the 2% limit: no trade is left out for its size
A.PERIODS = ((2013, 2021), (2022, 2024), (2025, 2026), (2013, 2024), (2018, 2024)); YEARS = range(2011, 2027)
EXITS = {"his steps exactly": np.inf, "his steps and a target at 0.3R": .3, "his steps and a target at 0.12R": .12}; COUNTS = (5, 10, 15)
GB = dict(n_estimators=250, learning_rate=.03, num_leaves=15, min_child_samples=400, subsample=.8, subsample_freq=1, colsample_bytree=.4, reg_lambda=5.0, verbose=-1, n_jobs=-1, random_state=0)


def moments(m, wide):
    """The first minute of every half hour in which the market is open and the spread is normal."""
    k = m.index.floor("30min"); first = np.r_[True, k[1:] != k[:-1]]; i = np.flatnonzero(first & ~wide & (m.index.minute % 30 < 5)); return i[(i > 20000) & (i < len(m) - 1500)]


def judge(u, w):
    """The account's own limits only (2% open, 15 a day, 1% day stop): each half hour counts as its own setup, so the rules for one setup (two open, two losers a day) don't hold the whole strategy back. Size 1 = 0.25% of the account."""
    return A.judge(u.assign(name=pd.DatetimeIndex(u.t_in).strftime("H%H%M")), .5 * np.asarray(w, float), most=15)


def show(z):
    """orders, real wins, tiny wins, losers, share above zero, share of real wins, dollars on $10,000, worst drop, t, orders a day"""
    out = {}
    for p, v in z.items(): n = max(v["real_wins"] + v["tiny_wins"] + v["losers"], 1); out[p] = [v["orders"], v["real_wins"], v["tiny_wins"], v["losers"], round((v["real_wins"] + v["tiny_wins"]) / n, 3), round(v["real_wins"] / n, 3), v["profit"], v["worst_drop"], v["t"], v["a_day"]]
    return out


def main(stop, which_exit, fx, price, ext, macro, out):
    stop = float(stop); Path(out).mkdir(parents=True, exist_ok=True); rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index(); m = B.prices(price); tp = A.Test(m, rd(ext), rd(macro).ry); g = tp.g; A.DAYS = g.days; h1 = C.hourly(m)  # noqa: E731
    tr = pd.concat([h1.high - h1.low, (h1.high - h1.close.shift()).abs(), (h1.low - h1.close.shift()).abs()], axis=1).max(axis=1); atr = tr.ewm(alpha=1 / 14, adjust=False).mean(); atr.index = atr.index + pd.Timedelta(hours=1); i = moments(m, g.wide); t = m.index[i]; dist = np.maximum(stop * atr.reindex(t, method="ffill").values, 1.5); n = len(i); last = len(m) - 2
    say(f"MOMENTS {n}, {t[0]} to {t[-1]}, stop {stop:g} x the hourly range, middle value ${np.median(dist):.2f}"); pap = P.features(m, i, macro); q = pd.DataFrame(dict(t_in=np.r_[t, t], end=np.r_[t, t], side=np.r_[np.ones(n), -np.ones(n)].astype(int), net=0.0)); B.own = lambda *_: np.full((2 * n, 4), np.nan); ctx = A.ctx_for(q, fx, macro)                 # no memory of its own earlier trades
    F = pd.concat([C.inputs(m, h1, q.t_in, q.side.values, np.r_[dist, dist], ctx).reset_index(drop=True), P.turned(pap, n)], axis=1); own = [c for c in F if c.startswith("p_")]; F = F.drop(columns=[c for c in F if c.startswith("own")]); X0 = F.values.astype(np.float32); plain = [k for k, c in enumerate(F) if not c.startswith("p_")]; say(f"INPUTS {len(F.columns)}, of them from the papers {len(own)}"); yr = np.r_[t.year, t.year]; tin = np.r_[t, t].astype("datetime64[ns]")
    for name, goal in list(EXITS.items())[int(which_exit):int(which_exit) + 1]:
        R = []
        for s in (1, -1): f = pd.DataFrame(dict(a=i, x=np.minimum(i + 1440, last), s=s, dist=dist, stop=np.nan, goal=goal, name="HIGH")); z = tp.play(f, one=False, name="HIGH"); assert len(z) == n; R.append(z)
        Z = pd.concat(R, ignore_index=True); net = Z.net.values; end = Z.end.values.astype("datetime64[ns]"); base = {f"{a}-{b}": [round(float((net[k] > 0).mean()), 3), round(float((net[k] >= .25).mean()), 3), round(float(net[k].mean()), 4)] for a, b in A.PERIODS for k in [(yr >= a) & (yr <= b)]}; say(f"EVERY MOMENT, both sides | {name} | share above zero, share of real wins, average in risks", base)
        S = {}
        for which, cols in (("with the papers", list(range(X0.shape[1]))), ("without the papers", plain)):
            pc, pe = np.full(2 * n, np.nan), np.full(2 * n, np.nan); gain = np.zeros(len(cols))
            for y, a, b in MD.folds(tin, end, YEARS):
                c1 = lgb.LGBMClassifier(**GB).fit(X0[np.ix_(a, cols)], net[a] > 0); c2 = lgb.LGBMRegressor(**GB).fit(X0[np.ix_(a, cols)], np.clip(net[a], -1.2, 6)); pc[b] = c1.predict_proba(X0[np.ix_(b, cols)])[:, 1]; pe[b] = c2.predict(X0[np.ix_(b, cols)]); gain += c1.booster_.feature_importance("gain") + 0.0
            S[which] = (pc, pe); k = np.isfinite(pc) & (yr >= 2013); say(f"HOW GOOD THE ESTIMATE IS | {name} | {which} | share above zero by tenth of the estimate, lowest first; the same for the average result", dict(chance=[round(float(v), 3) for v in pd.Series(net[k] > 0).groupby(pd.qcut(pc[k], 10, labels=False, duplicates="drop")).mean()], earns=[round(float(v), 3) for v in pd.Series(net[k]).groupby(pd.qcut(pe[k], 10, labels=False, duplicates="drop")).mean()]))
            if which == "with the papers": gs = pd.Series(gain / gain.sum(), index=F.columns); say(f"SHARE OF THE WORK EACH PAPER DOES | {name}", {k: round(float(gs[[c for c in own if c.startswith(k)]].sum()), 4) for k in sorted({"_".join(c.split("_")[:2]) for c in own})})
        for which, (pc, pe) in S.items():
            for rank, v in {"chance": pc, "earnings": pe, "chance, positive only": np.where(pe > 0, pc, np.where(np.isfinite(pc), -1.0, np.nan))}.items():
                up = np.where(np.nan_to_num(v[:n], nan=-9) >= np.nan_to_num(v[n:], nan=-9), np.arange(n), np.arange(n) + n); best, e, y1 = v[up], pe[up], yr[up]
                for N in COUNTS:
                    w = np.zeros(n)
                    for y in range(2013, 2027):
                        ref = np.isfinite(best) & (y1 >= y - 2) & (y1 < y); k = np.flatnonzero((y1 == y) & np.isfinite(best)); days = len(np.unique(t[ref].normalize()))
                        if ref.sum() < 1000: continue
                        cut = np.sort(best[ref])[::-1][min(int(N * days), ref.sum() - 1)]; took = e[ref & (best >= cut)]; lo, hi = np.quantile(took, [1 / 3, 2 / 3]); on = k[(best[k] >= cut) & (best[k] > -1)]; w[on] = np.where(e[on] < lo, .5, np.where(e[on] < hi, 1.0, 1.5))
                    k = np.flatnonzero(w > 0)
                    if len(k) < 200: say(f"LINE | {stop:g} | {name} | {which} | {rank} | {N} a day", "too few trades"); continue
                    u = Z.iloc[up[k]].reset_index(drop=True); J = judge(u, w[k]); say(f"LINE | {stop:g} | {name} | {which} | {rank} | {N} a day", show(J) | dict(left_out=J["2013-2021"]["skipped"]))
                    if which == "with the papers" and N == 10:
                        r = np.random.default_rng(0); L = []
                        for _ in range(20): o = np.sort(r.choice(np.flatnonzero(y1 >= 2013), len(k), replace=False)); L.append(judge(Z.iloc[o + n * r.integers(0, 2, len(o))].reset_index(drop=True), np.ones(len(o))))
                        say(f"RANDOM | {stop:g} | {name} | {rank} | 20 random picks as many as this line, averages", {p: [round(float(np.mean([z[p][c] for z in L])), 1) for c in ("orders", "real_wins", "tiny_wins", "losers", "profit", "worst_drop")] for p in L[0]})
                    u.assign(w=w[k]).to_parquet(Path(out) / f"{stop:g}-{int(goal * 100) if np.isfinite(goal) else 0}-{which.split()[0]}-{rank.replace(', ', '-').replace(' ', '-')}-{N}.parquet")
        for pname, sg in P.rules(pap).items():
            k = np.flatnonzero(sg != 0)
            if len(k) < 30: say(f"PAPER RULE | {stop:g} | {name} | {pname}", f"{len(k)} trades, too few"); continue
            say(f"PAPER RULE | {stop:g} | {name} | {pname}", show(judge(Z.iloc[np.where(sg[k] > 0, k, k + n)].reset_index(drop=True), np.ones(len(k)))))


if __name__ == "__main__":
    main(*sys.argv[1:])
