"""A577 (24 Dec 2026): trailing-stop brain asked by Akhil: "I want our gold to be best and master at trailing sl concept,
train ml model or pick best ml model for only trailing sl". Entries stay the v1.8 list (2016-2026, fixed $10K, OANDA
1-minute, $0.20 an ounce on every new exit, as research/exits_v23.py). Only the trailing stop changes.

Every candidate keeps Akhil's rule: at +0.5R the stop goes to entry + costs (+0.05R), so a trade that reached +0.5R does
not close at a loss (a price gap through the stop can still do it; counted as profit_to_loss). After that the candidates
differ: R steps, keep a share of the best open profit, or trail k x ATR(14, M15, last closed bar) behind the best price.

Pickers, each walk-forward (test year Y uses only trades that closed before 1 Jan Y, 2018-2026):
  fixed: the single candidate with most money on the training trades;
  per setup: per setup, the candidate with most money on its training trades;
  ML: four model families (LightGBM, XGBoost, random forest, ridge) predict each candidate's R from what is known at
      entry (setup, side, hour, weekday, volatility, stop width, momentum 1h/4h/1d, place in the day's range, all
      features the EA can compute) and pick the highest; "auto" uses, for year Y, the family that did best in Y-1.
References (break Akhil's rule): v2.2 (+1.5R -> +0.5R), and the ceiling of perfect hindsight (impossible).
Usage (from 07-trading): python3 research/trail_brain.py /tmp/oanda_m1.parquet. Research only. Demo only."""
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

N = np.nan
BE = (.5, .05)
CANDS = {"Akhil v2.2b (demo now)": X.VARIANTS["AKHIL v2.2b: .5->BE, 1.5->.5, 2.5->1.5, keep 60% from 4R"],
         "BE then nothing": (*BE, N, 0, N, 0, N, 0, N, 0),
         "BE, 1.5->.5": (*BE, 1.5, .5, N, 0, N, 0, N, 0),
         "BE, 2->1": (*BE, 2, 1, N, 0, N, 0, N, 0),
         "BE, 1.5->.5, 3->1.5, 5->3": (*BE, 1.5, .5, 3, 1.5, N, 0, N, 0),
         "BE, 2->1, 4->2.5": (*BE, 2, 1, 4, 2.5, N, 0, N, 0),
         "BE, 3->1.5, 5->3": (*BE, 3, 1.5, 5, 3, N, 0, N, 0)}
for frm in (1.5, 2.5, 4.0):
    for sh in (.4, .5, .6, .7):
        CANDS[f"BE, keep {int(sh * 100)}% from {frm}R"] = (*BE, N, 0, N, 0, frm, sh, N, 0)
for frm in (1.0, 2.0):
    for k in (2, 3, 5, 8):
        CANDS[f"BE, ATR x{k} from {frm}R"] = (*BE, N, 0, N, 0, N, 0, frm, k)
CANDS["BE, 1.5->.5, ATR x5 from 2.5R"] = (*BE, 1.5, .5, N, 0, N, 0, 2.5, 5)
REFS = {"v2.2 (breaks Akhil's rule)": X.VARIANTS["v2.2 lock 0.5 at 1.5"]}
LIVE = ["setup", "side", "hour", "wday", "vol", "stopw", "mom60", "mom240", "mom1440", "rngpos"]


def models():
    import lightgbm as lgb
    import xgboost as xgb
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return {"LightGBM": lambda: lgb.LGBMRegressor(n_estimators=200, learning_rate=0.03, num_leaves=15, min_child_samples=80,
                                                    subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=5.0, verbose=-1, random_state=7),
            "XGBoost": lambda: xgb.XGBRegressor(n_estimators=200, learning_rate=0.03, max_depth=4, min_child_weight=50, subsample=0.8,
                                                colsample_bytree=0.8, reg_lambda=5.0, random_state=7, n_jobs=4),
            "random forest": lambda: RandomForestRegressor(n_estimators=120, max_depth=8, min_samples_leaf=60, n_jobs=-1, random_state=7),
            "ridge": lambda: make_pipeline(StandardScaler(), Ridge(alpha=10.0))}


def main(path):
    import live_gates as L
    m = L.load(path); o, h, l = m.open.values, m.high.values, m.low.values; idx = m.index.values; atr = X.atr_m15(m)
    d = pd.read_csv(HERE / "validation" / "final-bot-account-trades.csv", parse_dates=["t_in", "t_out"])
    t = d[d.variant == "v1.8"].sort_values("t_in").reset_index(drop=True)
    t = t[(t.t_in >= m.index[0]) & (t.t_out <= m.index[-1])].reset_index(drop=True); t["risk_px"] = (t.entry - t.stop).abs()
    a = np.searchsorted(idx, t.t_in.values); x = np.minimum(np.searchsorted(idx, t.t_out.values), len(idx) - 1)
    s = np.where(t.side.astype(str).isin(["1", "buy", "1.0"]), 1, -1)
    X.VARIANTS.update(CANDS); X.VARIANTS.update(REFS); names = list(CANDS); R, E, P = {}, {}, {}
    for nm in names + list(REFS):
        r, e, p = EB.run(o, h, l, atr, t, a, x, s, nm)
        R[nm], P[nm] = r, p; E[nm] = np.where(e < x, idx[np.minimum(e, len(idx) - 1)], t.t_out.values).astype("datetime64[ns]")
    closed = np.max(np.vstack([E[n] for n in names]), axis=0)
    F = EB.features(m, atr, t, a, s, R[names[0]], R[names[1]], E[names[0]], E[names[1]])[LIVE].astype(float).fillna(0.0)
    Rm = np.vstack([R[n] for n in names]).T; lotk = t.risk_px.values * t.lot.values * 100.0; usdm = Rm * lotk[:, None]
    fams = models(); years = range(2018, int(t.t_in.dt.year.max()) + 1)
    pick = {k: np.zeros(len(t), int) for k in ["fixed", "per setup", *fams, "auto"]}; tested = np.zeros(len(t), bool)
    fam_year = {f: {} for f in fams}; auto_used = {}

    def fit(fam, tr, te):
        out = np.zeros((te.sum(), len(names)))
        for j in range(len(names)):
            out[:, j] = fams[fam]().fit(F.values[tr], Rm[tr, j]).predict(F.values[te])
        return out.argmax(axis=1)

    for yr in years:
        st = np.datetime64(f"{yr}-01-01"); en = np.datetime64(f"{yr + 1}-01-01")
        tr = closed < st; te = (t.t_in.values >= st) & (t.t_in.values < en)
        if te.sum() == 0 or tr.sum() < 500:
            continue
        tested |= te; pick["fixed"][te] = usdm[tr].sum(axis=0).argmax()
        for nm in t.name.unique():
            g = (t.name == nm).values
            pick["per setup"][g & te] = usdm[g & tr].sum(axis=0).argmax() if (g & tr).sum() >= 30 else pick["fixed"][te][0]
        for fam in fams:
            pick[fam][te] = fit(fam, tr, te); fam_year[fam][yr] = float(usdm[np.flatnonzero(te), pick[fam][te]].sum())
        prev = {f: fam_year[f].get(yr - 1) for f in fams}; best = max(prev, key=lambda f: prev[f]) if None not in prev.values() else "LightGBM"
        auto_used[yr] = best; pick["auto"][te] = pick[best][te]
        print("YEAR", yr, "train", int(tr.sum()), "test", int(te.sum()), "auto_family", best, json.dumps({f: round(v[yr]) for f, v in fam_year.items()}), flush=True)

    def row(tag, r, e, p):
        stt = X.stats(t, r, e, tested); stt["profit_to_loss"] = int(((p >= 0.5) & (r < 0))[tested].sum())
        stt["winners_cut_near_zero"] = int(((t.r.values > 0.5) & (r < 0.25))[tested].sum())
        print("ROW", tag, json.dumps(stt), flush=True)
        return float((r * lotk)[tested].sum())

    for nm in names + list(REFS):
        row(f"candidate | {nm}", R[nm], E[nm], P[nm])
    ii = np.arange(len(t)); res = {}
    for k, pk in pick.items():
        res[k] = row(f"picker | {k}", Rm[ii, pk], np.vstack([E[n] for n in names]).T[ii, pk], np.vstack([P[n] for n in names]).T[ii, pk])
    orc = usdm.argmax(axis=1)
    row("ceiling | perfect hindsight (impossible)", Rm[ii, orc], np.vstack([E[n] for n in names]).T[ii, orc], np.vstack([P[n] for n in names]).T[ii, orc])
    base = R[names[0]] * lotk; yr = t.t_in.dt.year.values[tested]
    for k in ("auto", "per setup", "fixed"):
        diff = pd.Series((Rm[ii, pick[k]] * lotk - base)[tested], index=yr).groupby(level=0).sum()
        draws = np.random.default_rng(7).choice(diff.values, size=(2000, len(diff)), replace=True).sum(axis=1)
        print("VS_DEMO_NOW", k, "years_better", int((diff > 0).sum()), "of", len(diff), "boot_share_better", round(float((draws > 0).mean()), 3),
              "by_year", json.dumps({int(y): round(float(v)) for y, v in diff.items()}), flush=True)
    print("AUTO_FAMILY_BY_YEAR", json.dumps(auto_used))
    print("PICK_SHARES_auto", json.dumps({names[j]: int((pick["auto"][tested] == j).sum()) for j in np.unique(pick["auto"][tested])}))
    print("CANDIDATES", len(names), "MODEL_FAMILIES", len(fams), "(one fixed setting each, not tuned on test years)")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
