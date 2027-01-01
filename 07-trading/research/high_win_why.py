"""A658: why the 67% version loses in 2022 to 2024, and seven fixes. Plan: high-win-why-2027-01-02.md, written before any result.
Usage: high_win_why.py PREDICTIONS_DIR (of high_win_more.py fit) FX_DIR M1_VOL.parquet OUTSIDE.csv MACRO.csv OUT_DIR. Simulated, research only: no server, no orders, not investment advice."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE / "validation")]
import all_asks as A  # noqa: E402
import high_win as H  # noqa: E402
import high_win_more as M5  # noqa: E402
import high_win_papers as P  # noqa: E402

say, PER = A.say, ((2013, 2021), (2022, 2024), (2025, 2026)); ns = lambda v: np.asarray(v).astype("datetime64[ns]")  # noqa: E731


def own_mean(net, tin, end, k, last=200):
    """For each pick: the average of the last `last` picks that had ended before it starts, nan before there are as many."""
    o = np.argsort(end[k], kind="stable"); c = np.r_[0, np.cumsum(net[k][o])]; j = np.searchsorted(end[k][o], tin[k], "left"); return np.where(j >= last, (c[j] - c[np.maximum(j - last, 0)]) / last, np.nan)


def corrected(pe, net, tin, end):
    """Each month: result = a + b x estimate, from the half hours of the last two years that had ended; b held to 0..1.5."""
    out = np.full(len(pe), np.nan); ok = np.isfinite(pe)
    for a in pd.date_range("2013-01-01", "2026-12-01", freq="MS"):
        a = a.to_datetime64(); b = (pd.Timestamp(a) + pd.offsets.MonthBegin(1)).to_datetime64(); r = ok & (end < a) & (tin >= a - np.timedelta64(730, "D")); k = ok & (tin >= a) & (tin < b)
        if r.sum() < 5000: continue
        x, y = pe[r], np.clip(net[r], -1.2, 6); s = np.clip(((x - x.mean()) * (y - y.mean())).mean() / x.var(), 0, 1.5); out[k] = y.mean() + s * (pe[k] - x.mean())
    return out


def choose(pc, pe, t, n, least=0.0):
    """high_win_more.picks with a least expected result."""
    v = np.where(pe > least, pc, np.where(np.isfinite(pc), -1.0, np.nan)); best = np.where(np.nan_to_num(v[:n], nan=-9) >= np.nan_to_num(v[n:], nan=-9), 0, n) + np.arange(n); q, e, y1 = v[best], pe[best], t.year.values; w = np.zeros(n)
    for y in range(2013, 2027):
        ref = np.isfinite(q) & (y1 >= y - 2) & (y1 < y); k = np.flatnonzero((y1 == y) & np.isfinite(q))
        if ref.sum() < 1000: continue
        cut = np.sort(q[ref])[::-1][min(int(M5.N * len(np.unique(t[ref].normalize()))), ref.sum() - 1)]; took = e[ref & (q >= cut) & (q > -1)]; lo, hi = np.quantile(took, [1 / 3, 2 / 3]) if len(took) > 50 else (-9.0, 9.0); on = k[(q[k] >= cut) & (q[k] > -1)]; w[on] = np.where(e[on] < lo, .5, np.where(e[on] < hi, 1.0, 1.5))
    k = np.flatnonzero(w > 0); return best[k], w[k]


def look(Z, v, u, w, net, tin, end, bull, t, n, vix):
    """Part 1."""
    q = Z.iloc[u]; y = pd.DatetimeIndex(q.t_in).year.values; r = q.net.values; cost = A.EXTRA / q.risk_px.values; gross = r + (.20 + 2 * A.SLIP + A.EXTRA) / q.risk_px.values; h = pd.DatetimeIndex(q.t_in).hour.values; side = q.side.values; G = {"stop under $3, 3 to 5, 5 to 8, 8 to 15, over 15": np.digitize(q.risk_px.values, [3, 5, 8, 15]), "sell, buy": (side > 0) * 1, "against the slow trend, with it": (bull[u] >= .5) * 1, "server hours 0-7, 8-13, 14-18, 19-23": np.digitize(h, [8, 14, 19]), "VIX under 15, 15-20, 20-25, over 25": np.digitize(np.nan_to_num(vix[u % n], nan=18), [15, 20, 25]), "lot 0.5x, 1x, 1.5x": (w * 2 - 1).astype(int)}
    for a, b in PER:
        k = (y >= a) & (y <= b); say(f"WHY | {a}-{b} | picks, share above zero, real wins, result after costs, before spread, slippage and extra, median stop in dollars, the extra cost alone in risks", [int(k.sum()), *[round(float(x), 4) for x in ((r[k] > 0).mean(), (r[k] >= .25).mean(), r[k].mean(), gross[k].mean(), np.median(q.risk_px.values[k]), cost[k].mean())]])
        for g, c in G.items(): say(f"WHY | {a}-{b} | {g} | picks, share above zero, average result", [[int((k & (c == j)).sum()), round(float((r[k & (c == j)] > 0).mean()), 3), round(float(r[k & (c == j)].mean()), 4)] if (k & (c == j)).sum() > 20 else None for j in range(c.max() + 1)])
    yy = np.r_[t.year, t.year]; out = {}
    for a in range(2013, 2027):
        k = (yy == a) & np.isfinite(v[:, 0]); o = y == a; rk = pd.Series(v[k, 0]).rank().values; win = net[k] > 0; auc = (rk[win].sum() - win.sum() * (win.sum() + 1) / 2) / (win.sum() * (~win).sum()); out[a] = [round(float(x), 4) for x in (auc, win.mean(), net[k].mean(), v[u[o], 0].mean(), (r[o] > 0).mean(), v[u[o], 1].mean(), r[o].mean())]
    say("PROMISE AGAINST RESULT | each year: how well it ranks (0.5 = not at all), share of all half hours above zero, their average result | the picks: promised chance, came true, promised result, came", out)


def main(preds, fx, price, ext, macro, out):
    m, tp, t, n, Z, _ = M5.ready(fx, price, ext, macro, False); v = np.full((2 * n, 2), np.nan); Path(out).mkdir(parents=True, exist_ok=True)
    for f in sorted(Path(preds).rglob("*.npz")): z = np.load(f); v[z["k"]] = np.mean([z[f"quarter-recent-{s}"] for s in M5.SEEDS], axis=0)
    i = H.moments(m, tp.g.wide); F = P.turned(P.features(m, i, macro), n); bull = F.p_bull_side.values; vix = (F.p_rev_vix / F.p_rev_z * 20).values[:n]; net, tin, end = Z.net.values, ns(np.r_[t, t]), ns(Z.end.values); pc, pe = v[:, 0], v[:, 1]; u, w = choose(pc, pe, t, n); look(Z, v, u, w, net, tin, end, bull, t, n, vix)
    gate = own_mean(net, tin, end, u); good = ~(gate < 0); fixed = corrected(pe, net, tin, end); u1, w1 = choose(pc, pe, t, n, .05); u2, w2 = choose(pc, pe, t, n, .10); u6, w6 = choose(pc, fixed, t, n, .05); far = Z.risk_px.values >= 5
    L = {"0 as it is": (u, w), "1 expected result over 0.05": (u1, w1), "2 expected result over 0.10": (u2, w2), "3 only with the slow trend": (u[bull[u] >= .5], w[bull[u] >= .5]), "4 rests while its own last 200 lose": (u[good], w[good]), "5 half the lot while its own last 200 lose": (u, np.where(good, w, .5 * w)), "6 corrected by what came": (u6, w6), "7 stop at least $5 away": (u[far[u]], w[far[u]])}
    J = {}; score = lambda j: j["2013-2021"]["profit"] / max(j["2013-2021"]["worst_drop"], 1)  # noqa: E731

    def line(name, a, b):
        q = Z.iloc[a].reset_index(drop=True); J[name] = H.judge(q, b); x = q.net.values * b; yr = pd.DatetimeIndex(q.end).year; say(f"FIX | {name}", H.show(J[name])); say(f"FIX YEARS | {name} | results in risks", {int(y): round(float(x[yr == y].sum()), 1) for y in range(2013, 2027)})
        r = np.random.default_rng(3); ok = np.flatnonzero(t.year >= 2013); z = [H.judge(Z.iloc[np.sort(r.choice(ok, len(a), replace=False)) + n * r.integers(0, 2, len(a))].reset_index(drop=True), b) for _ in range(5)]; say(f"RANDOM | {name} | average dollars of 5 random picks as many", {k: round(float(np.mean([s[k]["profit"] for s in z]))) for k in z[0]})
    for name, (a, b) in L.items(): line(name, a, b)
    s0 = score(J["0 as it is"]); better = [k for k in L if k[0] != "0" and score(J[k]) > s0]; pair = lambda a, b: [k for k in better if k[0] not in (a, b)] + sorted([k for k in better if k[0] in (a, b)], key=lambda k: -score(J[k]))[:1]  # noqa: E731
    better = pair("1", "2"); better = pair("4", "5"); say("BETTER THAN LINE 0 on 2013 to 2021 (profit for each dollar of worst drop)", {k: round(score(J[k]), 2) for k in J}); ids = {k[0] for k in better}; est = fixed if "6" in ids else pe; a, b = choose(pc, est, t, n, .10 if "2" in ids else .05 if ids & {"1", "6"} else 0.0)
    keep = np.ones(len(a), bool); keep &= (bull[a] >= .5) if "3" in ids else True; keep &= far[a] if "7" in ids else True; a, b = a[keep], b[keep]; ok = ~(own_mean(net, tin, end, a) < 0)
    if "4" in ids: a, b = a[ok], b[ok]
    elif "5" in ids: b = np.where(ok, b, .5 * b)
    line(f"8 together: {', '.join(sorted(ids))}", a, b); base = tp.book([tp.play(tp.F[x], name=x) for x in A.CORE]); w0 = tp.size(base, A.CORE)[0]; q = Z.iloc[a].reset_index(drop=True); z = pd.concat([q.assign(name=pd.DatetimeIndex(q.t_in).strftime("H%H%M"), w=.5 * b), base.assign(w=w0)]).sort_values("t_in", kind="stable").reset_index(drop=True); say("FIX | 9 line 8 with the formula", H.show(A.judge(z.drop(columns="w"), z.w.values, most=15))); say("FIX | the formula alone", H.show(A.judge(base, w0)))


if __name__ == "__main__":
    main(*sys.argv[1:])
