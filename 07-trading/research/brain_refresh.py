"""A498: is the ML brain up to date, and would a stronger or fresher model do better? (17 Dec 2026)

Akhil: "the ML setup needs to update according to the market ... make it as human as quant and best model out there".
The live brain (CBrainAll, A491) is one logistic model fitted on 12 Dec to the research trade lists (labels end
24 Nov to 4 Dec 2026), with every past year weighted the same. It blocks News drift and EMT M5 below its setup median
and only logs on the rest.

Bake-off, same inputs, same walk-forward (each year from 2016 scored by a model trained only on earlier data), same
use as the EA (block News drift and EMT below the setup median of the training scores):
  logistic, all years (live now) | logistic, last 3 years only | logistic, recent years weigh more (half-life 2 years)
  LightGBM, all years | LightGBM + logistic average
Scored on money ($10K, 0.30% risk, no lot rounding, as brain_all.score), drawdown, and AUC (how well the score ranks
winners above losers; 0.5 = coin flip). Also scored on 2025-2026 alone, the market the bot trades now.
A model replaces the live one only if it makes more money with no larger drawdown on the walk-forward years AND on
2025-2026. Written before the results.
Usage (from 07-trading): python3 research/brain_refresh.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import brain_all as B  # noqa: E402

BLOCK = (22, 29)                     # the setups the live brain blocks (News drift, EMT M5)
RECENT = 2025


def _std(Xtr):
    mu = Xtr.mean(axis=0); sd = Xtr.std(axis=0); sd[sd == 0] = 1.0; return mu, sd


def m_logit(Xtr, ytr, ttr, Xte, half_life=None, years=None):
    from sklearn.linear_model import LogisticRegression
    keep = np.ones(len(ytr), bool) if years is None else (ttr >= ttr.max() - years)
    Xk, yk, tk = Xtr[keep], ytr[keep], ttr[keep]
    w = None if half_life is None else 0.5 ** ((tk.max() - tk) / half_life)
    mu, sd = _std(Xk); mdl = LogisticRegression(max_iter=1000, C=0.5).fit((Xk - mu) / sd, yk, sample_weight=w)
    return mdl.predict_proba((Xtr - mu) / sd)[:, 1], mdl.predict_proba((Xte - mu) / sd)[:, 1]   # cut from the scores of all training trades


def m_lgbm(Xtr, ytr, ttr, Xte):
    import lightgbm as lgb
    mdl = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=60, subsample=0.8, subsample_freq=1,
                             colsample_bytree=0.8, reg_lambda=1.0, verbose=-1, random_state=7).fit(Xtr, ytr)
    return mdl.predict_proba(Xtr)[:, 1], mdl.predict_proba(Xte)[:, 1]


def m_blend(Xtr, ytr, ttr, Xte):
    a = m_logit(Xtr, ytr, ttr, Xte); b = m_lgbm(Xtr, ytr, ttr, Xte); return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2


MODELS = {"logistic, all years (live now)": m_logit,
          "logistic, last 3 years only": lambda *a: m_logit(*a, years=3.0),
          "logistic, recent years weigh more": lambda *a: m_logit(*a, half_life=2.0),
          "LightGBM, all years": m_lgbm,
          "LightGBM + logistic average": m_blend}


def auc(p, y) -> float:
    from sklearn.metrics import roc_auc_score
    return round(float(roc_auc_score(y, p)), 4) if len(set(y)) == 2 else None


def walk(t, X, fn) -> pd.Series:
    y = (t.r.values > 0).astype(int); yr = t.t_in.dt.year.values; tt = (t.t_in - pd.Timestamp("2000-01-01")).dt.days.values / 365.25
    st = t.setup.values; keep = pd.Series(np.nan, index=t.index); p = pd.Series(np.nan, index=t.index)
    for Y in range(B.FIRST_TEST, int(yr.max()) + 1):
        tr, te = yr < Y, yr == Y
        if not te.any():
            continue
        ptr, pte = fn(X[tr], y[tr], tt[tr], X[te]); p[te] = pte
        cut = {i: (np.median(ptr[st[tr] == i]) if (st[tr] == i).sum() >= 20 else 0.0) for i in np.unique(st)}
        keep[te] = np.array([pte[j] >= cut[st[te][j]] for j in range(te.sum())], dtype=float)
    return p, keep


def summary(t) -> dict:
    out = {}
    for label, d in (("2016 on", t), ("2025-2026", t[t.t_in.dt.year >= RECENT])):
        live = d[(d.setup != 32) & ((d.keep == 1) | ~d.setup.isin(BLOCK))]
        none = d[d.setup != 32]
        blk = d[d.setup.isin(BLOCK)]
        y = (blk.r > 0).astype(int)
        out[label] = dict(bot_with_brain=B.score(live), bot_no_brain=B.score(none), auc_blocked_setups=auc(blk.p.values, y.values),
                          auc_all_setups=auc(d.p.values, (d.r > 0).astype(int).values),
                          per_setup={B.SETUPS[i][0]: dict(no_check=B.score(d[d.setup == i]), brain=B.score(d[(d.setup == i) & (d.keep == 1)])) for i in BLOCK})
    return out


def main(path, out_dir=None):
    import live_gates as L
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); f = B.m5(m); t = B.trades(); x = B.features(f, t); good = x.notna().all(axis=1) & (t.t_in >= f.index[600])
    t, x = t[good].reset_index(drop=True), x[good].reset_index(drop=True); X = B.design(x, t.setup)
    res = {"labels_end": str(t.t_in.max()), "prices_end": str(m.index[-1])}
    keys = ["trades", "win", "r", "usd", "max_dd"]
    for name, fn in MODELS.items():
        d = t.copy(); d["p"], d["keep"] = walk(d, X, fn); d = d[d.t_in.dt.year >= B.FIRST_TEST]; res[name] = s = summary(d)
        for lab, v in s.items():
            print("MODEL", name, "|", lab, "| with brain", [v["bot_with_brain"].get(k) for k in keys], "| no brain", [v["bot_no_brain"].get(k) for k in keys],
                  "| AUC blocked", v["auc_blocked_setups"], "all", v["auc_all_setups"], flush=True)
            for sn, sv in v["per_setup"].items():
                print("SETUP", name, "|", lab, "|", sn, [sv["no_check"].get(k) for k in keys], "->", [sv["brain"].get(k) for k in keys])
        yrs = {int(y): B.score(g[(g.setup != 32) & ((g.keep == 1) | ~g.setup.isin(BLOCK))]).get("usd") for y, g in d.groupby(d.t_in.dt.year)}
        res[name]["years"] = yrs; print("YEARS", name, yrs)
    (out / "brain-refresh-2026-12-17.json").write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
