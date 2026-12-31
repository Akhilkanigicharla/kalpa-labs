"""A640, part 3: "12 Must-Know Quant Concepts" (Akhil's picture, 31 Dec 2026) on the final brain. Its 103 inputs stay as they are.
What each concept can and can't do for one gold CFD, the sources and the pass marks: research/reels-2026-12-31.md, written before the run.
Usage (from 07-trading): python3 research/fb_quant12.py FB_DIR M1_VOL.parquet FX_DIR GVZ.csv OUT.json
Research only: no server, no orders."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import fb_plus as X  # noqa: E402
import fb_run as B  # noqa: E402
import gq_judge as J  # noqa: E402
import gq_models as MD  # noqa: E402
import gq_sim as Q  # noqa: E402
import reels_dec31 as Z  # noqa: E402
from learn.luckbar import luck_bar  # noqa: E402

LOW, HIGH = 0.5, 3.0                                       # no trade is ever skipped: a formula that says "bet nothing" still gets the smallest lot


def daily(m, fx_dir, vol):
    """One row a closed day: drift, spread and the ties to silver and the dollar."""
    d = X.ohlc(m, "1D"); r = np.log(d.close).diff(); f = pd.DataFrame(index=d.index); var = (r ** 2).ewm(alpha=0.06, adjust=False, min_periods=60).mean(); f["mu"], f["var"] = r.rolling(60).mean(), var
    R = {}
    for n in ("XAGUSD", "EURUSD"):
        s = B.fx(fx_dir, n); R[n] = np.log(s.groupby(s.index.normalize()).last().reindex(d.index)).diff()
    A = pd.DataFrame(R); g, e = A.XAGUSD, A.EURUSD; both = r.notna() & g.notna() & e.notna(); x, a, b = (v.where(both) for v in (r, g, e)); w = dict(window=120, min_periods=80); cov = lambda p, q: p.rolling(**w).cov(q)  # noqa: E731
    f["beta_silver"], f["beta_dollar"] = cov(x, a) / a.rolling(**w).var(), cov(x, b) / b.rolling(**w).var()                   # beta = Cov(Ri, Rm) / Var(Rm)
    det = a.rolling(**w).var() * b.rolling(**w).var() - cov(a, b) ** 2; ba = (cov(x, a) * b.rolling(**w).var() - cov(x, b) * cov(a, b)) / det; bb = (cov(x, b) * a.rolling(**w).var() - cov(x, a) * cov(a, b)) / det
    f["alpha_5d"] = (x - ba.shift() * a - bb.shift() * b).rolling(5, min_periods=4).sum() / np.sqrt(5 * var); iv = pd.Series(Z.gvz(vol, d.index), index=d.index).astype(float) / 100
    f["iv"] = iv; f["real_to_implied_5d"] = (r ** 2).rolling(5).mean() * 252 / iv ** 2; q = r.rolling(250); f["es"] = -q.apply(lambda v: np.sort(v)[:7].mean(), raw=True); f["end"] = d.end; return f    # worst 7 of 250 days = expected shortfall at 97.5%


def inputs(m, ti, side, entry, stop, fx_dir, vol):
    D = daily(m, fx_dir, vol); j = np.searchsorted(D.end.values, ti.values, "right") - 1; g = {c: np.where(j >= 0, D[c].values.astype(float)[np.maximum(j, 0)], np.nan) for c in D if c != "end"}; a = np.abs(entry - stop) / entry; F = pd.DataFrame(index=range(len(ti)))
    F["kelly_gold"] = side * g["mu"] / g["var"]                                                 # f* = (mu - r) / sigma^2, with the last 60 days and r = 0
    F["gbm_first_touch"] = 1 / (1 + np.exp(np.clip(-2 * side * g["mu"] * a / g["var"], -50, 50)))      # chance that a random walk with this drift gains 1R before it loses 1R
    F["stop_in_sigmas"] = a / np.sqrt(g["var"]); sd = g["iv"] / np.sqrt(252); F["implied_stay_above_stop"] = norm.cdf((a - 0.5 * sd ** 2) / sd)                      # N(d2) of a one-day option struck at the stop
    F["real_to_implied_5d"] = g["real_to_implied_5d"]; F["beta_silver"], F["beta_dollar"] = g["beta_silver"], g["beta_dollar"]; F["alpha_5d"] = side * g["alpha_5d"]; return F.replace([np.inf, -np.inf], np.nan), g["es"]


def by_setup(t, Y, end, yr, how):
    """Lots per setup for each year, from results that had closed before it. how: kelly | meanvar | minvar"""
    out = np.ones(len(t)); names = sorted(t.name.unique()); R = pd.DataFrame(dict(n=t.name.values, r=Y[:, 0]), index=pd.DatetimeIndex(end))
    for y in range(2017, 2027):
        p = R[(R.index < f"{y}-01-01") & R.r.notna()]
        if how == "kelly":
            w = {n: 0.25 * v.r.mean() / v.r.var() / 0.0025 for n, v in p.groupby("n") if len(v) > 30}      # a quarter of (mu / sigma^2), in units of today's 0.25% risk
        else:
            W = p.groupby([pd.Grouper(freq="W"), "n"]).r.sum().unstack(fill_value=0.0); C = W.cov().values; C = 0.5 * C + 0.5 * np.diag(np.diag(C)) + 1e-6 * np.eye(len(C)); v = W.mean().values if how == "meanvar" else np.ones(len(C))
            v = np.maximum(np.linalg.solve(C, v), 0); w = dict(zip(W.columns, v / v.mean())) if v.mean() > 0 else {}
        k = yr == y; out[k] = np.clip(t.name[k].map(w).astype(float).fillna(1.0).values, LOW, HIGH)
    print("LOTS 2026", how, {n: round(float(out[(yr == 2026) & (t.name == n).values][0]), 2) for n in names if ((yr == 2026) & (t.name == n).values).any()}, flush=True); return out


def main(argv):
    fb, price, fx_dir, vol, out = argv[:5]; t, F, z = B.load(fb); ok, Y, end = z["ok"], z["Y"], z["end"]; m = B.prices(price); ti = pd.DatetimeIndex(t.t_in); side, entry, stop = (t[c].values.astype(float) for c in ("side", "entry", "stop")); yr = ti.year.values; n = len(t)
    A, es = inputs(m, ti, side, entry, stop, fx_dir, vol); print("EXTRA", {c: round(float(A[c].notna().mean()), 2) for c in A}, flush=True); rng = np.random.default_rng(6); bad = 0; look = rng.choice(np.flatnonzero(ok & (ti >= "2013-01-01")), 100, replace=False)
    for j in look:                                                                               # leak test: nothing from the entry minute on exists
        a, e = inputs(m[(m.index < ti[j]) & (m.index >= ti[j] - pd.Timedelta("1100D"))], ti[[j]], side[[j]], entry[[j]], stop[[j]], fx_dir, vol); d = np.abs(np.r_[a.values[0], e] - np.r_[A.values[j], es[j]]); d = d[np.isfinite(d)]; ref = np.abs(np.r_[A.values[j], es[j]]); ref = ref[np.isfinite(ref)]
        if len(d) != len(ref) or (d > 1e-3 * (1 + ref)).any():
            bad += 1; print("LEAK?", ti[j], a.values[0], A.values[j], flush=True)
    print("LEAK_TEST trades", len(look), "changed", bad, flush=True)

    def brain(V):
        P = np.full(n, np.nan); v = V.values.astype(float)
        for _, tr, te in MD.folds(t.t_in.values, end, range(2015, 2027)):
            tr, te = tr[ok[tr]], te[ok[te]]; P[te] = B.fit(v[tr], Y[tr, 0]).predict(v[te])
        return P

    def sizes(P):
        s = np.ones(n); h = np.isfinite(P)
        for y in range(2017, 2027):
            s[h & (yr == y)] = B.tier(P[h & (yr == y)], P[h & (yr >= y - 2) & (yr < y)], True)[0]
        return s
    ix = np.flatnonzero(yr >= 2017); part = t.iloc[ix].reset_index(drop=True); g = [z[c][ix] for c in ("A_r", "A_end", "A_safe")]; pk = z["A_peak"][ix]; res = {}

    def judge(name, s, P=None):
        v = {"average_lot": round(float(s[ix].mean()), 2)}
        if P is not None:
            v["rank"] = [round(float(pd.Series(P[k]).corr(pd.Series(Y[k, 0]), method="spearman")), 4) for a, b in ((2017, 2024), (2025, 2026)) for k in [np.isfinite(P) & (yr >= a) & (yr <= b)]]
        for lab, dbl in (("double costs", True), ("normal costs", False)):
            acc = Q.account(part, *g, s[ix], True, dbl)
            for p, sp in (("2017-2024", J.SEL), ("2025-2026", J.WEAK)):
                v[f"{p} {lab}"] = {k: x for k, x in J.row(acc, pk, *sp).items() if k in ("trades", "profit", "worst_drop", "winners", "losers", "pf")}
        res[name] = v; print("ROW", name, json.dumps(v), flush=True)
    P0, P1 = brain(F), brain(pd.concat([F.reset_index(drop=True), A], axis=1)); s0 = sizes(P0); one = np.ones(n); judge("v2.7 brain, its 103 inputs", s0, P0); judge("+ the 8 inputs of the 12 concepts", sizes(P1), P1); judge("no brain, every lot the same", one)
    ref = pd.Series(es).where(pd.Series(yr < 2017)).median(); cut = np.where(np.isfinite(es), np.clip(ref / es, LOW, 1.5), 1.0)
    plan = {"Kelly (mu / sigma^2) for each setup": by_setup(t, Y, end, yr, "kelly"), "mean-variance over the setups": by_setup(t, Y, end, yr, "meanvar"), "smallest variance over the setups": by_setup(t, Y, end, yr, "minvar"), "expected shortfall target": cut}
    for k, w in plan.items():                                                                      # same average lot as what it is compared with: a losing test always looks better with smaller lots
        judge(f"size: {k}, average lot 1", np.clip(w / w[ix].mean(), 0.25, HIGH)); q = s0 * w; judge(f"size: brain x {k}, brain's average lot", np.clip(q * s0[ix].mean() / q[ix].mean(), 0.25, HIGH))
    w = Y[(yr >= 2017) & (yr <= 2024), 0]; w = w[np.isfinite(w)]; print("TAIL one trade in R, 2017-2024: VaR 97.5%", round(float(-np.quantile(w, 0.025)), 2), "expected shortfall 97.5%", round(float(-np.sort(w)[:int(len(w) * 0.025)].mean()), 2), "kurtosis", round(float(pd.Series(w).kurt()), 1), flush=True)
    for k in (len(plan) * 2 + 1, 45, 24157):
        print("LUCK", k, json.dumps(luck_bar(k, 8)), flush=True)
    Path(out).write_text(json.dumps(dict(rows=res, leak_bad=bad), indent=1, default=str)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
