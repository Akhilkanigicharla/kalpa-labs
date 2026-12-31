"""A571 (24 Dec 2026): exit "brain" asked by Akhil: "use both the rule to ml and make brain to pick one and make money".
Two exits on the same entries (v1.8 list, 2016-2026, fixed $10K, OANDA 1-minute, $0.20 an ounce per new exit, as in
research/exits_v23.py):
  A = Akhil's rule  (+0.5R -> stop to entry + costs, +1.5R -> +0.5R, +2.5R -> +1.5R, keep 60% from +4R)
  B = v2.2          (+1.5R -> stop to +0.5R)
For every trade a LightGBM classifier sees only what is known when the trade opens (setup, side, hour, weekday,
volatility, stop width, recent momentum, place in the last day's range, and how A and B did on that setup's trades that
had already closed) and picks A or B. Walk-forward: each test year is predicted by a model trained only on trades that
closed before 1 January of that year (2018-2026). Also a fixed holdout from 2024-07-01, a simple per-setup baseline, and
the "perfect hindsight" ceiling (impossible, shown only as the top of the scale). Research only: no secrets, no orders.
Usage (from 07-trading): python3 research/exit_brain.py /tmp/oanda_m1.parquet"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import exits_v23 as X  # noqa: E402

A_NAME = "AKHIL v2.2b: .5->BE, 1.5->.5, 2.5->1.5, keep 60% from 4R"
B_NAME = "v2.2 lock 0.5 at 1.5"
HOLD = pd.Timestamp("2024-07-01")
FEATS = ["setup", "side", "hour", "wday", "vol", "stopw", "mom60", "mom240", "mom1440", "rngpos", "past_d", "past_b", "past_n"]


def run(o, h, l, atr, t, a, x, s, name):
    v = np.array(X.VARIANTS[name], dtype=np.float64); n = len(t)
    r = np.empty(n); e = np.empty(n, dtype=np.int64); p = np.empty(n)
    for j in range(n):
        r[j], e[j], p[j] = X.manage(o, h, l, atr, int(a[j]), int(x[j]), int(s[j]), float(t.entry.iat[j]),
                                    float(t.stop.iat[j]), float(t.r.iat[j]), v, X.SPREAD)
    return r, e, p


def features(m, atr, t, a, s, rA, rB, endA, endB):
    c = m.close.values; hi = pd.Series(m.high.values).rolling(1440, min_periods=60).max().shift(1).values
    lo = pd.Series(m.low.values).rolling(1440, min_periods=60).min().shift(1).values
    at = np.where(atr[a] > 0, atr[a], np.nan); f = pd.DataFrame(index=t.index)
    f["setup"] = t.name.astype("category").cat.codes; f["side"] = s; f["hour"] = t.t_in.dt.hour; f["wday"] = t.t_in.dt.weekday
    f["vol"] = at / t.entry.values; f["stopw"] = t.risk_px.values / at
    for k in (60, 240, 1440):
        f[f"mom{k}"] = s * (c[np.maximum(a - 1, 0)] - c[np.maximum(a - 1 - k, 0)]) / at
    pos = (c[np.maximum(a - 1, 0)] - lo[a]) / np.where(hi[a] - lo[a] > 0, hi[a] - lo[a], np.nan)
    f["rngpos"] = np.where(s > 0, pos, 1 - pos)
    # how A and B did on this setup's last 40 trades that had CLOSED before this one opened (both rules closed)
    closed = np.maximum(endA, endB); d = rA - rB; past_d = np.full(len(t), np.nan); past_b = past_d.copy(); past_n = np.zeros(len(t))
    for nm, g in t.groupby("name").groups.items():
        g = np.array(sorted(g, key=lambda i: t.t_in.iat[i])); order = g[np.argsort(closed[g], kind="stable")]
        ct = closed[order]
        for i in g:
            k = np.searchsorted(ct, t.t_in.values[i], side="right"); idx = order[max(0, k - 40):k]
            past_n[i] = k
            if len(idx):
                past_d[i] = d[idx].mean(); past_b[i] = rB[idx].mean()
    f["past_d"], f["past_b"], f["past_n"] = past_d, past_b, past_n
    return f


def extra(t, r, p):
    return dict(profit_to_loss=int(((p >= 0.5) & (r < 0)).sum()),
                winners_cut_near_zero=int(((t.r.values > 0.5) & (r < 0.25)).sum()))


def report(tag, t, mask, rules):
    for nm, (r, e, p) in rules.items():
        st = X.stats(t, r, e, mask); st.update(extra(t[mask], r[mask], p[mask]))
        yrs = pd.Series(r[mask] * t.risk_px.values[mask] * t.lot.values[mask] * 100.0, index=t.t_in.dt.year.values[mask]).groupby(level=0).sum()
        st["by_year"] = {int(k): round(float(v)) for k, v in yrs.items()}
        print("ROW", tag, nm, json.dumps(st), flush=True)


def main(path):
    import lightgbm as lgb
    import live_gates as L
    m = L.load(path); o, h, l = m.open.values, m.high.values, m.low.values; idx = m.index.values; atr = X.atr_m15(m)
    d = pd.read_csv(HERE / "validation" / "final-bot-account-trades.csv", parse_dates=["t_in", "t_out"])
    t = d[d.variant == "v1.8"].sort_values("t_in").reset_index(drop=True)
    t = t[(t.t_in >= m.index[0]) & (t.t_out <= m.index[-1])].reset_index(drop=True)
    t["risk_px"] = (t.entry - t.stop).abs()
    a = np.searchsorted(idx, t.t_in.values); x = np.minimum(np.searchsorted(idx, t.t_out.values), len(idx) - 1)
    s = np.where(t.side.astype(str).isin(["1", "buy", "1.0"]), 1, -1)
    rA, eA, pA = run(o, h, l, atr, t, a, x, s, A_NAME); rB, eB, pB = run(o, h, l, atr, t, a, x, s, B_NAME)
    endA = np.where(eA < x, idx[np.minimum(eA, len(idx) - 1)], t.t_out.values).astype("datetime64[ns]")
    endB = np.where(eB < x, idx[np.minimum(eB, len(idx) - 1)], t.t_out.values).astype("datetime64[ns]")
    F = features(m, atr, t, a, s, rA, rB, endA, endB)
    y = (rA > rB).astype(int); w = np.abs(rA - rB) + 1e-3; closed = np.maximum(endA, endB)
    prm = dict(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=80, subsample=0.8, subsample_freq=1,
               colsample_bytree=0.8, reg_lambda=5.0, verbose=-1, random_state=7)

    def fit_predict(tr, te):
        mdl = lgb.LGBMClassifier(**prm).fit(F[tr], y[tr], sample_weight=w[tr], categorical_feature=["setup"])
        return mdl.predict_proba(F[te])[:, 1], mdl

    pick_ml = np.zeros(len(t), bool); pick_base = np.zeros(len(t), bool); tested = np.zeros(len(t), bool); mdl = None
    for yr in range(2018, int(t.t_in.dt.year.max()) + 1):
        start = np.datetime64(f"{yr}-01-01"); end = np.datetime64(f"{yr + 1}-01-01")
        tr = closed < start; te = (t.t_in.values >= start) & (t.t_in.values < end)
        if te.sum() == 0 or tr.sum() < 500:
            continue
        pr, mdl = fit_predict(tr, te); pick_ml[te] = pr > 0.5; tested |= te
        for nm in t.name.unique():          # baseline: per setup, the rule that made more R in the training trades
            g = (t.name == nm).values
            pick_base[g & te] = (rA - rB)[g & tr].sum() > 0 if (g & tr).sum() >= 30 else False
        print("YEAR", yr, "train", int(tr.sum()), "test", int(te.sum()), "ml_picks_A", int(pick_ml[te].sum()), flush=True)

    def mix(pick):
        return (np.where(pick, rA, rB), np.where(pick, endA, endB), np.where(pick, pA, pB))
    oracle = rA > rB
    rules = {"A Akhil rule alone": (rA, endA, pA), "B v2.2 alone": (rB, endB, pB), "ML brain picks A or B": mix(pick_ml),
             "simple per-setup pick": mix(pick_base), "perfect hindsight (impossible, ceiling)": mix(oracle)}
    report("WALKFWD_2018_2026", t, tested, rules)
    print("ML_ACCURACY", round(float((pick_ml[tested] == oracle[tested]).mean()), 3), "share_A", round(float(pick_ml[tested].mean()), 3))
    # fixed holdout: one model trained on trades closed before 1 Jul 2024, never retrained
    tr = closed < np.datetime64(HOLD); te = t.t_in.values >= np.datetime64(HOLD)
    pr, mdl = fit_predict(tr, te); ph = np.zeros(len(t), bool); ph[te] = pr > 0.5
    rules_h = {k: v for k, v in rules.items() if k != "ML brain picks A or B"}; rules_h["ML brain picks A or B"] = mix(ph)
    report("HOLDOUT_2024H2_2026", t, te, rules_h)
    imp = sorted(zip(FEATS, mdl.booster_.feature_importance("gain")), key=lambda z: -z[1])
    print("IMPORTANCE", json.dumps({k: round(float(v)) for k, v in imp}))
    # how sure: resample the walk-forward test years 2,000 times, share of draws where the brain beats B alone
    usd = lambda r: r * t.risk_px.values * t.lot.values * 100.0  # noqa: E731
    yr = t.t_in.dt.year.values[tested]; diff = pd.Series((usd(mix(pick_ml)[0]) - usd(rB))[tested], index=yr).groupby(level=0).sum()
    rng = np.random.default_rng(7); draws = rng.choice(diff.values, size=(2000, len(diff)), replace=True).sum(axis=1)
    print("YEARS_BRAIN_BEATS_B", int((diff > 0).sum()), "of", len(diff), "BOOT_SHARE_BEATS_B", round(float((draws > 0).mean()), 3))
    print("MODELS_TRIED", 2, "(LightGBM picker + simple per-setup baseline; one fixed setting, not tuned on test years)")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
