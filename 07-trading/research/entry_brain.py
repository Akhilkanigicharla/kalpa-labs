"""A572 (24 Dec 2026): entry "brain" asked by Akhil: "pick all the winning trades and train ml model to work on real money".
Same entries and method as research/exit_brain.py (v1.8 list 2016-2026, fixed $10K list sizes, OANDA 1-minute, $0.20 an
ounce per new exit, exits managed by v2.2: +1.5R -> stop to +0.5R). Every feature is known when the trade opens (setup,
side, hour, weekday, volatility from the last CLOSED 15-minute bar, stop width, momentum up to the bar before entry, place
in the previous day's range, and how that setup's already-CLOSED trades did). Labels come only from trades that closed
before the test year starts. Two models, one fixed setting each, not tuned on test years:
  1. WINNERS ONLY (Akhil's instruction): an IsolationForest learns what winning trades looked like at entry; a new trade is
     taken if it looks at least as "winner-like" as 80% of the training winners did.
  2. WINNERS AND LOSERS (Claude's option): LightGBM learns win vs loss weighted by size of the result; a trade is taken
     when the model expects it to win more than it loses.
Walk-forward 2018-2026 (each year predicted by a model trained only on earlier closed trades) and a fixed holdout from
2024-07-01. Research only: no secrets, no orders. Usage (from 07-trading): python3 research/entry_brain.py /tmp/oanda_m1.parquet"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import exit_brain as EB  # noqa: E402
import exits_v23 as X  # noqa: E402

FEATS = ["setup", "side", "hour", "wday", "vol", "stopw", "mom60", "mom240", "mom1440", "rngpos", "past_b", "past_n"]
HOLD = pd.Timestamp("2024-07-01")


def show(tag, nm, t, r, e, p, take, mask):
    k = mask & take; sk = mask & ~take
    st = X.stats(t, r, e, k); st.update(EB.extra(t[k], r[k], p[k]))
    usd = r * t.risk_px.values * t.lot.values * 100.0
    st["skipped"] = int(sk.sum()); st["skipped_would_make"] = round(float(usd[sk].sum()))
    st["skipped_winners"] = int((sk & (r > 0)).sum()); st["skipped_losers"] = int((sk & (r <= 0)).sum())
    yrs = pd.Series(usd[k], index=t.t_in.dt.year.values[k]).groupby(level=0).sum()
    st["by_year"] = {int(a): round(float(b)) for a, b in yrs.items()}
    print("ROW", tag, nm, json.dumps(st), flush=True)
    return usd, k


def main(path):
    import lightgbm as lgb
    import live_gates as L
    from sklearn.ensemble import IsolationForest
    m = L.load(path); o, h, l = m.open.values, m.high.values, m.low.values; idx = m.index.values; atr = X.atr_m15(m)
    d = pd.read_csv(HERE / "validation" / "final-bot-account-trades.csv", parse_dates=["t_in", "t_out"])
    t = d[d.variant == "v1.8"].sort_values("t_in").reset_index(drop=True)
    t = t[(t.t_in >= m.index[0]) & (t.t_out <= m.index[-1])].reset_index(drop=True)
    t["risk_px"] = (t.entry - t.stop).abs()
    a = np.searchsorted(idx, t.t_in.values); x = np.minimum(np.searchsorted(idx, t.t_out.values), len(idx) - 1)
    s = np.where(t.side.astype(str).isin(["1", "buy", "1.0"]), 1, -1)
    r, ei, p = EB.run(o, h, l, atr, t, a, x, s, EB.B_NAME)
    e = np.where(ei < x, idx[np.minimum(ei, len(idx) - 1)], t.t_out.values).astype("datetime64[ns]")
    F = EB.features(m, atr, t, a, s, r, r, e, e)[FEATS]          # past_d would be 0 here (same rule twice), so left out
    # leakage check: every trade's "past" stats may only use trades that closed before it opened
    for i in np.random.default_rng(1).choice(len(t), size=min(300, len(t)), replace=False):
        assert F.past_n.iat[i] == int(((t.name.values == t.name.iat[i]) & (e <= t.t_in.values[i])).sum()), i
    win = r > 0
    prm = dict(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=80, subsample=0.8, subsample_freq=1,
               colsample_bytree=0.8, reg_lambda=5.0, verbose=-1, random_state=7)

    def winners_only(tr, te):
        Z = F.fillna(F[tr].median()); mu, sd = Z[tr].mean(), Z[tr].std().replace(0, 1); Z = (Z - mu) / sd
        iso = IsolationForest(n_estimators=300, random_state=7).fit(Z[tr & win])
        cut = np.quantile(iso.score_samples(Z[tr & win]), 0.20)    # 80% of training winners score above this
        return iso.score_samples(Z[te]) >= cut

    def both(tr, te):
        mdl = lgb.LGBMClassifier(**prm).fit(F[tr], win[tr].astype(int), sample_weight=np.abs(r[tr]) + 1e-3,
                                            categorical_feature=["setup"])
        return mdl.predict_proba(F[te])[:, 1] > 0.5, mdl

    tw = np.zeros(len(t), bool); tb = np.zeros(len(t), bool); tested = np.zeros(len(t), bool); mdl = None
    for yr in range(2018, int(t.t_in.dt.year.max()) + 1):
        st, en = np.datetime64(f"{yr}-01-01"), np.datetime64(f"{yr + 1}-01-01")
        tr = e < st; te = (t.t_in.values >= st) & (t.t_in.values < en)
        if te.sum() == 0 or tr.sum() < 500:
            continue
        tw[te] = winners_only(tr, te); tb[te], mdl = both(tr, te); tested |= te
        print("YEAR", yr, "train", int(tr.sum()), "test", int(te.sum()), "winners_only_takes", int(tw[te].sum()),
              "both_takes", int(tb[te].sum()), flush=True)
    allt = np.ones(len(t), bool)
    uB, _ = show("WALKFWD_2018_2026", "v2.2 alone (takes every trade)", t, r, e, p, allt, tested)
    for nm, tk in (("1 winners-only model (Akhil)", tw), ("2 winners+losers model (Claude)", tb)):
        u, k = show("WALKFWD_2018_2026", nm, t, r, e, p, tk, tested)
        diff = pd.Series(np.where(k, u, 0.0)[tested] - uB[tested], index=t.t_in.dt.year.values[tested]).groupby(level=0).sum()
        draws = np.random.default_rng(7).choice(diff.values, size=(2000, len(diff)), replace=True).sum(axis=1)
        print("BEATS_V22", nm, "years", int((diff > 0).sum()), "of", len(diff), "boot_share", round(float((draws > 0).mean()), 3))
    tr = e < np.datetime64(HOLD); te = t.t_in.values >= np.datetime64(HOLD)
    hw = np.zeros(len(t), bool); hb = np.zeros(len(t), bool); hw[te] = winners_only(tr, te); hb[te], mdl = both(tr, te)
    show("HOLDOUT_2024H2_2026", "v2.2 alone (takes every trade)", t, r, e, p, allt, te)
    show("HOLDOUT_2024H2_2026", "1 winners-only model (Akhil)", t, r, e, p, hw, te)
    show("HOLDOUT_2024H2_2026", "2 winners+losers model (Claude)", t, r, e, p, hb, te)
    imp = sorted(zip(FEATS, mdl.booster_.feature_importance("gain")), key=lambda z: -z[1])
    print("IMPORTANCE", json.dumps({k: round(float(v)) for k, v in imp}))
    print("MODELS_TRIED", 2, "(one fixed setting each; earlier today: exit brain, 2 models)")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
