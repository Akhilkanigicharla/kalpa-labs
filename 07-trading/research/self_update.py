"""A660: stronger self-updating for the half-hour brain. Plan: self-update-2027-01-02.md, written before any result.
Usage: self_update.py fit YEAR PREDICTIONS_DIR (of high_win_more.py fit) FX_DIR M1_VOL.parquet OUTSIDE.csv MACRO.csv OUT_DIR | join PREDICTIONS_DIR NEW_PREDICTIONS_DIR (the same files) OUT_DIR. Simulated, research only: no server, no orders, not investment advice."""
from __future__ import annotations

import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE / "validation")]
import all_asks as A  # noqa: E402
import high_win as H  # noqa: E402
import high_win_more as M5  # noqa: E402

say, SEEDS, PER = A.say, range(3), ((2013, 2021), (2022, 2024), (2025, 2026)); DAY = np.timedelta64(1, "D"); ns = lambda v: np.asarray(v).astype("datetime64[ns]")  # noqa: E731
LINES = {"1": "every month", "2": "every month, half weight each year", "3": "every month, half weight each 6 months", "4": "every month, its own trades count 5 times", "5": "every month, inputs that stopped working are off"}


def old(preds, n, seeds=SEEDS):
    v = np.full((2 * n, 2), np.nan)
    for f in sorted(Path(preds).rglob("*.npz")): z = np.load(f); v[z["k"]] = np.mean([z[f"quarter-recent-{s}"] for s in seeds], axis=0)
    return v


def link(x, y):
    """Rank correlation of every input with the result, missing values left out."""
    out = np.zeros(x.shape[1]); r = pd.Series(y).rank().values
    for j in range(x.shape[1]):
        ok = np.isfinite(x[:, j])
        if ok.sum() > 500 and np.ptp(x[ok, j]) > 0: out[j] = np.corrcoef(pd.Series(x[ok, j]).rank().values, r[ok])[0, 1]
    return np.nan_to_num(out)


def alive(x, net, tin, end, a):
    """The inputs that still point the way they did: the last 12 months against the 36 before."""
    done = end < a - 10 * DAY; new = np.flatnonzero(done & (tin >= a - 365 * DAY))[::3]; was = np.flatnonzero(done & (tin < a - 365 * DAY) & (tin >= a - 1460 * DAY))[::6]
    if len(new) < 1000 or len(was) < 1000: return np.arange(x.shape[1])
    p, q = link(x[new], net[new]), link(x[was], net[was]); s = np.where(p * q > 0, np.minimum(abs(p), abs(q)), -np.minimum(abs(p), abs(q))); return np.sort(np.argsort(-s)[:max(20, int((s >= .01).sum()))])


def fit(year, preds, fx, price, ext, macro, out):
    year = int(year); m, tp, t, n, Z, X = M5.ready(fx, price, ext, macro); net, end, tin = Z.net.values, ns(Z.end.values), ns(np.r_[t, t]); v = old(preds, n); u, _ = M5.picks(v[:, 0], v[:, 1], t, n); own = np.ones(2 * n); own[u] = 5.0; D = {k: np.full((2 * n, 2), np.nan, np.float32) for k in LINES}; kept = {}
    for mo in range(1, 13):
        a = pd.Timestamp(year, mo, 1); b = ns(a + pd.offsets.MonthBegin(1)); a = ns(a); te = np.flatnonzero((tin >= a) & (tin < b)); tr = np.flatnonzero(end < a - 10 * DAY)
        if not len(te) or len(tr) < 500: continue
        age = (a - tin[tr]) / DAY / 365; w3 = .5 ** (age / 3); use = alive(X, net, tin, end, a); kept[mo] = len(use)
        for k, w, c in (("1", w3, None), ("2", .5 ** age, None), ("3", .5 ** (age / .5), None), ("4", w3 * own[tr], None), ("5", w3, use)):
            x, z, keep = X[tr], X[te], w > .01
            if c is not None: x, z = x[:, c], z[:, c]
            P = []
            for s in SEEDS:
                gb = {**H.GB, "random_state": s, "bagging_seed": s, "feature_fraction_seed": s}; c1 = lgb.LGBMClassifier(**gb).fit(x[keep], net[tr][keep] > 0, sample_weight=w[keep]); c2 = lgb.LGBMRegressor(**gb).fit(x[keep], np.clip(net[tr][keep], -1.2, 6), sample_weight=w[keep]); P.append(np.column_stack([c1.predict_proba(z)[:, 1], c2.predict(z)]))
            D[k][te] = np.mean(P, axis=0)
        print("fitted", year, mo, kept[mo], flush=True)
    say("INPUTS STILL ON", {year: kept}); k = np.flatnonzero(pd.DatetimeIndex(tin).year == year); Path(out).mkdir(parents=True, exist_ok=True); np.savez_compressed(Path(out) / f"{year}.npz", k=k, **{a: v[k] for a, v in D.items()})


def rank(p, win):
    """How well the chance ranks winners before losers: 0.5 = not at all."""
    ok = np.isfinite(p); p, win = p[ok], win[ok]; r = pd.Series(p).rank().values; a, b = win.sum(), (~win).sum(); return (r[win].sum() - a * (a + 1) / 2) / (a * b) if a and b else np.nan


def monthly(p, win, tin, end, months, back):
    """For each month: the ranking over the `back` days before it, from half hours that had ended."""
    return np.array([rank(p[k], win[k]) if (k := (end < a - 10 * DAY) & (tin >= a - back * DAY)).sum() > 500 else np.nan for a in months])


def join(preds, new, fx, price, ext, macro, out):
    m, tp, t, n, Z, _ = M5.ready(fx, price, ext, macro, False); net, tin, end = Z.net.values, ns(np.r_[t, t]), ns(Z.end.values); win = net > 0; Path(out).mkdir(parents=True, exist_ok=True); V = {"0": old(preds, n)} | {k: np.full((2 * n, 2), np.nan) for k in LINES}
    for f in sorted(Path(new).rglob("*.npz")):
        z = np.load(f)
        for k in LINES: V[k][z["k"]] = z[k]
    months = ns(pd.date_range("2011-01-01", "2027-01-01", freq="MS").values); at = np.searchsorted(months, tin, "right") - 1; S = np.array([monthly(V[k][:, 0], win, tin, end, months, 365) for k in LINES]); best = np.where(np.isfinite(S).any(0), np.argmax(np.nan_to_num(S, nan=-1), axis=0), 0); ks = list(LINES)
    V["6"] = np.choose(best[np.maximum(at, 0)][:, None], [V[k] for k in ks]); V["7"] = np.mean([V[k] for k in ks], axis=0); say("WHO LED, months by line 1 to 5", {y: [int((best[pd.DatetimeIndex(months).year == y] == j).sum()) for j in range(5)] for y in range(2013, 2027)}); NAME = {"0": "every quarter, as it is"} | LINES | {"6": "the best of 1 to 5 over the last 12 months takes over", "7": "the average of 1 to 5"}; J, P = {}, {}

    def line(k, name, u, w):
        q = Z.iloc[u].reset_index(drop=True); J[k] = H.judge(q, w); say(f"UPDATE | {k} {name} | orders, real wins, tiny wins, losers, above zero, real, dollars, worst drop, t, a day", H.show(J[k])); y, yp = np.r_[t.year, t.year], pd.DatetimeIndex(q.t_in).year; g = q.net.values + (.20 + 2 * A.SLIP + A.EXTRA) / q.risk_px.values; x = q.net.values * w; ye = pd.DatetimeIndex(q.end).year
        say(f"SKILL | {k} {name} | ranking over every half hour, and a pick's result before costs", {f"{a}-{b}": [round(float(rank(V[k[0]][r, 0], win[r])), 4) if k[0] in V else None, round(float(g[(yp >= a) & (yp <= b)].mean()), 4)] for a, b in PER if (r := (y >= a) & (y <= b)).any()}); say(f"YEARS | {k} {name} | results in risks", {int(z): round(float(x[ye == z].sum()), 1) for z in range(2013, 2027)}); q.assign(w=w).to_parquet(Path(out) / f"line-{k}.parquet")

    for k, name in NAME.items(): P[k] = M5.picks(V[k][:, 0], V[k][:, 1], t, n); line(k, name, *P[k])
    score = lambda j: j["2013-2021"]["profit"] / max(j["2013-2021"]["worst_drop"], 1) if j["2013-2021"]["a_day"] >= 3 else -9; s = {k: round(score(J[k]), 2) for k in NAME}; pick = max(s, key=s.get); say("PROFIT FOR EACH DOLLAR OF WORST DROP, 2013 to 2021", s); say("CHOSEN", [pick, NAME[pick]])  # noqa: E731
    al = monthly(V[pick][:, 0], win, tin, end, months, 92); low = (al < .51)[np.maximum(at, 0)]; say("ALARM ON, months of each year", {y: int((al[pd.DatetimeIndex(months).year == y] < .51).sum()) for y in range(2013, 2027)}); u, w = P[pick]; V["8"] = V["9"] = V[pick]
    line("8", f"line {pick} and half the lot while the alarm is on", u, np.where(low[u], .5 * w, w)); line("9", f"line {pick}, resting while the alarm is on", u[~low[u]], w[~low[u]])


if __name__ == "__main__":
    dict(fit=fit, join=join)[sys.argv[1]](*sys.argv[2:])
