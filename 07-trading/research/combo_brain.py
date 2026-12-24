"""A578 (24 Dec 2026): Akhil: "keep working on gold ml brain, use ml model and best sl rule and our rule ... make it profit".
Entry brain and exit brain together, on the v1.8 list (2016-2026, fixed $10K, OANDA 1-minute, $0.20 an ounce on every
new exit, as research/exits_v23.py). Only features the EA can compute at entry are used (research/exit_brain_export.py).

Exits:  A Akhil's rule (demo rule: +0.5R -> entry + costs, then steps); C stop to entry + costs at +0.5R, then the trade
        runs to its own exit (best rule-keeping stop in research/trail_brain.py); EXIT BRAIN = LightGBM picks A or v2.2
        per trade (the model on the demo since 24 Dec 7:45 PM IST); v2.2 shown as reference (breaks Akhil's rule).
Entries: all trades; sizer (winners+losers model, every trade taken, lot 1.5x if p(win) > 0.5 else 0.5x); winners-only (IsolationForest fitted on the training winners of that exit, takes a trade if it
        scores at least the 20th percentile of those winners); winners+losers (LightGBM, takes if p(win) > 0.5).
Walk-forward: test year Y uses only trades closed before 1 Jan Y (2018-2026). Usage (from 07-trading):
python3 research/combo_brain.py /tmp/oanda_m1.parquet. Research only. Demo only."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import exit_brain as EB  # noqa: E402
import exit_brain_export as EX  # noqa: E402
import exits_v23 as X  # noqa: E402

C_NAME = "BE then run to own exit"
X.VARIANTS[C_NAME] = (.5, .05, np.nan, 0, np.nan, 0, np.nan, 0, np.nan, 0)


def main(path):
    import lightgbm as lgb
    import live_gates as L
    from sklearn.ensemble import IsolationForest
    m = L.load(path); o, h, l = m.open.values, m.high.values, m.low.values; idx = m.index.values; atr = X.atr_m15(m)
    d = pd.read_csv(HERE / "validation" / "final-bot-account-trades.csv", parse_dates=["t_in", "t_out"])
    t = d[d.variant == "v1.8"].sort_values("t_in").reset_index(drop=True)
    t = t[(t.t_in >= m.index[0]) & (t.t_out <= m.index[-1])].reset_index(drop=True); t["risk_px"] = (t.entry - t.stop).abs()
    a = np.searchsorted(idx, t.t_in.values); x = np.minimum(np.searchsorted(idx, t.t_out.values), len(idx) - 1)
    s = np.where(t.side.astype(str).isin(["1", "buy", "1.0"]), 1, -1)
    out = {}
    for k, nm in (("A", EB.A_NAME), ("B", EB.B_NAME), ("C", C_NAME)):
        r, e, p = EB.run(o, h, l, atr, t, a, x, s, nm)
        out[k] = (r, np.where(e < x, idx[np.minimum(e, len(idx) - 1)], t.t_out.values).astype("datetime64[ns]"), p)
    (rA, eA, pA), (rB, eB, pB) = out["A"], out["B"]
    names = sorted(t.name.unique())
    F = EB.features(m, atr, t, a, s, rA, rB, eA, eB)[EX.FEATS].copy()
    F["setup"] = t.name.map({n: i for i, n in enumerate(names)}).astype(float)
    closed = np.max(np.vstack([out[k][1] for k in out]), axis=0)
    prm = dict(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=80, subsample=0.8, subsample_freq=1,
               colsample_bytree=0.8, reg_lambda=5.0, verbose=-1, random_state=7)
    pick = np.zeros(len(t), bool); tested = np.zeros(len(t), bool); years = []
    for yr in range(2018, int(t.t_in.dt.year.max()) + 1):
        st, en = np.datetime64(f"{yr}-01-01"), np.datetime64(f"{yr + 1}-01-01")
        tr = closed < st; te = (t.t_in.values >= st) & (t.t_in.values < en)
        if te.sum() == 0 or tr.sum() < 500:
            continue
        mdl = lgb.LGBMClassifier(**EX.PRM).fit(F[tr], (rA > rB).astype(int)[tr], sample_weight=np.abs(rA - rB)[tr] + 1e-3)
        pick[te] = mdl.booster_.predict(F[te], raw_score=True) > 0; tested |= te; years.append((yr, tr, te))
    out["EXIT BRAIN"] = (np.where(pick, rA, rB), np.where(pick, eA, eB), np.where(pick, pA, pB))
    lotk = t.risk_px.values * t.lot.values * 100.0

    def filters(r, SIZE):
        win = r > 0; tw = np.ones(len(t), bool); tb = np.ones(len(t), bool)
        for yr, tr, te in years:
            Z = F.fillna(F[tr].median()); mu, sd = Z[tr].mean(), Z[tr].std().replace(0, 1); Z = (Z - mu) / sd
            iso = IsolationForest(n_estimators=300, random_state=7).fit(Z[tr & win])
            tw[te] = iso.score_samples(Z[te]) >= np.quantile(iso.score_samples(Z[tr & win]), 0.20)
            mdl = lgb.LGBMClassifier(**prm).fit(F[tr], win[tr].astype(int), sample_weight=np.abs(r[tr]) + 1e-3)
            pw = mdl.predict_proba(F[te])[:, 1]; tb[te] = pw > 0.5; SIZE[te] = np.where(pw > 0.5, 1.5, 0.5)
        return {"all trades": np.ones(len(t), bool), "winners-only entry brain": tw, "winners+losers entry brain": tb, "SIZE": None}

    base = None
    for ek, label in (("A", "A Akhil rule"), ("C", "C entry+costs at +0.5R then run"), ("EXIT BRAIN", "exit brain A or v2.2 (demo now)"), ("B", "v2.2 (breaks Akhil's rule)")):
        r, e, p = out[ek]
        SIZE = np.ones(len(t)); fl = filters(r, SIZE)
        for fk, take in fl.items():
            sized = take is None; take = np.ones(len(t), bool) if sized else take
            rs = r * SIZE if sized else r; fk = "all trades, entry brain sizes lots 1.5x / 0.5x" if sized else fk
            k = tested & take; st = X.stats(t, rs, e, k); st["usd_cost2"] = round(st["usd_cost2"] - (20.0 * t.lot.values * (SIZE - 1))[k].sum()) if sized else st["usd_cost2"]
            st["profit_to_loss"] = int(((p >= 0.5) & (r < 0))[k].sum()); st["skipped"] = int((tested & ~take).sum())
            yrs = pd.Series((rs * lotk)[k], index=t.t_in.dt.year.values[k]).groupby(level=0).sum()
            st["by_year"] = {int(y): round(float(v)) for y, v in yrs.items()}
            if base is None:
                base = pd.Series((r * lotk)[tested], index=t.t_in.dt.year.values[tested]).groupby(level=0).sum()
            diff = yrs.reindex(base.index, fill_value=0.0) - base; st["years_beat_demo_rule"] = int((diff > 0).sum())
            print("ROW", label, "|", fk, json.dumps(st), flush=True)
    print("COMBOS", 16, "(3 entry filters + 1 sizer x 4 exits; one fixed setting per model, not tuned on test years)")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
