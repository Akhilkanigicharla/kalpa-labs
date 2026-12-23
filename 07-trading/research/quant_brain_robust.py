"""A546b robustness of the one A546 version that passed (g: forecast gate, skip a v1.9 trade when the 24-hour forecast
gives its direction less than 40%). Written after A546's result, before this run. Nothing here picks a new version:
the candidate stays g at 0.40; these checks only say whether that pass is solid.
  1. Neighbouring cut-offs 0.35 / 0.45 / 0.50 (a real effect should not vanish next door).
  2. Three model seeds (LightGBM randomness).
  3. Monthly instead of quarterly refits.
  4. Five label-shuffle twins (the model trained on shuffled 24-hour outcomes): if they pass as often, the gate is luck.
  5. Year by year, last 12 months, share of green days, worst day, daily Sharpe for v1.9 vs g.
Usage (from 07-trading): python3 research/quant_brain_robust.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import brain_findings as BF  # noqa: E402
import brain_sizing as BS  # noqa: E402
import forecast_bench as FB  # noqa: E402
import green_days as GD  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import meta_brain as MB  # noqa: E402
import new_families as N  # noqa: E402
import quant_ml_final as QF  # noqa: E402
import stack_hours_v17 as S  # noqa: E402
import topdown_brain as TB  # noqa: E402

HZ = 24


def forecast_prob(m, t, seed=0, shuffle=None, freq="QS-JAN"):
    import lightgbm as lgb
    h = m.resample("1h", label="left", closed="left").agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                                                          close=("close", "last")).dropna()
    X = FB.features(h).values; c = h.close.values; y = (np.r_[c[HZ:], [np.nan] * HZ] > c).astype(float); y[-HZ:] = np.nan
    known = (h.index + pd.Timedelta("1h")).values; j = np.searchsorted(known, t.t_in.values, "right") - 1
    p = np.full(len(t), np.nan); tin = t.t_in.values; rng = np.random.default_rng(shuffle) if shuffle is not None else None
    step = pd.DateOffset(months=3) if freq.startswith("QS") else pd.DateOffset(months=1)
    for qs in pd.date_range(MB.FIRST_TEST, t.t_in.max(), freq=freq):
        te = np.flatnonzero((tin >= np.datetime64(qs)) & (tin < np.datetime64(qs + step)) & (j >= 0))
        if not len(te):
            continue
        cut = np.searchsorted(known, np.datetime64(qs - MB.EMBARGO)) - HZ; tr = np.arange(250, max(cut, 250)); tr = tr[~np.isnan(y[tr])]
        ytr = y[tr].astype(int) if rng is None else rng.permutation(y[tr].astype(int))
        md = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=300, subsample=0.8, subsample_freq=1,
                                colsample_bytree=0.8, random_state=seed, deterministic=True, force_row_wise=True, verbose=-1)
        md.fit(X[tr], ytr); p[te] = md.predict_proba(X[j[te]])[:, 1]
    return p


def summary(sel):
    a = LA.account_fixed(sel.sort_values("t_in").reset_index(drop=True)); d = a[(a.skip == "") & (a.t_in >= "2017-01-01")]
    b = LA.block(d); dl = GD.daily(d)
    yrs = {int(y): round(float((g.usd - LA.STRESS_EXTRA * g.lot * 100.0).sum()), 0) for y, g in d.groupby(d.t_in.dt.year)}
    l12 = d[d.t_in >= d.t_in.max() - pd.Timedelta(days=365)]
    return dict(trades=b.get("trades"), usd_stress=b.get("usd_stress"), max_dd=b.get("max_dd"), pf_stress=b.get("pf_stress"), win=b.get("win"),
                green_share=dl.get("green_share"), worst_day=dl.get("worst_day"), daily_sharpe=dl.get("daily_sharpe"),
                last12_usd_stress=LA.block(l12).get("usd_stress"), years_usd_stress=yrs)


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18 = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))[MB.COLS]
    t = BF.features(m, v18); oos = t.t_in.values >= np.datetime64(MB.FIRST_TEST); t16 = t.t_in.values >= np.datetime64("2016-01-01")
    k1 = np.where(oos, QF.q1_wild(t), True); s = t.side.values
    def gate(p, cut):
        pdir = np.where(s > 0, p, 1 - p); return t[k1 & np.where(oos, ~(pdir < cut), True) & t16]
    res = {"v1.9": summary(t[k1 & t16])}; print("V19", res["v1.9"], flush=True)
    p0 = forecast_prob(m, t)
    for cut in (0.35, 0.40, 0.45, 0.50):
        res[f"g cut {cut}"] = summary(gate(p0, cut)); print("CUT", cut, res[f"g cut {cut}"], flush=True)
    for sd in (1, 2, 3):
        res[f"g seed {sd}"] = summary(gate(forecast_prob(m, t, seed=sd), 0.40)); print("SEED", sd, res[f"g seed {sd}"], flush=True)
    res["g monthly refit"] = summary(gate(forecast_prob(m, t, freq="MS"), 0.40)); print("MONTHLY", res["g monthly refit"], flush=True)
    sh = []
    for k in range(5):
        r = summary(gate(forecast_prob(m, t, shuffle=k), 0.40)); sh.append(r["usd_stress"]); print("SHUFFLE", k, r["usd_stress"], r["max_dd"], flush=True)
    real = res["g cut 0.4"]["usd_stress"]
    res["label_shuffles"] = dict(real=real, shuffled=sh, at_least_real=int(sum(x >= real for x in sh)))
    print("SHUFFLES", res["label_shuffles"], flush=True)
    (out / "quant-brain-robust-2026-12-23.json").write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
