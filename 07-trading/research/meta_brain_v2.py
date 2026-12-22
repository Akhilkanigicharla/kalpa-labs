"""A514b: the second and last try at one ML brain over every strategy (follow-up to meta_brain.py, 19 Dec 2026).

Why a second try: in A514 every brain kept trades that averaged -0.003 R after double costs and skipped trades that
averaged +0.035 R. The label was "the trade made money", so the brain learned win rate: it dropped v1.8's low-win,
big-payoff Pullback M5/M15 trades (24% win, the bot's main profit) and kept high-win, small-payoff ones such as
KalpaGRStyle. The A513 brain had the same flaw. The skip share was also chosen on the model's own training scores,
which flatters LightGBM. This run fixes both, and nothing else changes (same candidates, inputs, quarters, embargo and
portfolio caps as A514):
  - weighted logistic: label "made money", each trade weighted by the size of its result in R (meta-labelling with
    return weights, Lopez de Prado 2018 ch. 3-4); take when the weighted probability is above 0.5;
  - LightGBM return model: predicts the trade's result in R after double costs (clipped to -3..+5); take when the
    prediction is above 0.
  No threshold is fitted. Pre-declared versions: v1.8 alone and all strategies, each with the two brains. Because this is
  a second look at the same years, its result needs the shuffle test even more: 5 label shuffles on the best version.
Usage (from 07-trading): python3 research/meta_brain_v2.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import best_bots_ideas as BB  # noqa: E402
import brain_findings as BF  # noqa: E402
import gr_infer as GI  # noqa: E402
import gr_learn as GL  # noqa: E402
import gr_rebuild2 as R  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import meta_brain as MB  # noqa: E402
import new_families as N  # noqa: E402
import stack_hours_v17 as S  # noqa: E402

OOS = MB.OOS
CLIP = (-3.0, 5.0)


def score(kind, Xtr, rtr, Xte, seed=0):
    """Return scores and the fixed take threshold."""
    if kind == "weighted logistic":
        sc = StandardScaler().fit(Xtr); y = (rtr > 0).astype(int); w = np.abs(rtr) + 1e-6
        md = LogisticRegression(C=0.5, max_iter=3000).fit(sc.transform(Xtr), y, sample_weight=w)
        return md.predict_proba(sc.transform(Xte))[:, 1], 0.5
    md = lgb.LGBMRegressor(n_estimators=200, learning_rate=0.03, num_leaves=7, min_child_samples=200, subsample=0.8, subsample_freq=1,
                           colsample_bytree=0.8, random_state=seed, deterministic=True, force_row_wise=True, verbose=-1).fit(Xtr, np.clip(rtr, *CLIP))
    return md.predict(Xte), 0.0


def walk_forward(t, kind, setups, shuffle_labels=None, row_seed=None):
    keep = np.zeros(len(t), bool); log = []; X = MB.design(t, setups); r = t.r_stress.values.copy()
    rng = np.random.default_rng(shuffle_labels) if shuffle_labels is not None else None
    for qs in pd.date_range(MB.FIRST_TEST, t.t_in.max(), freq="QS-JAN"):
        qe = qs + pd.DateOffset(months=3)
        tr = np.flatnonzero(t.t_out.values < np.datetime64(qs - MB.EMBARGO))
        te = np.flatnonzero((t.t_in.values >= np.datetime64(qs)) & (t.t_in.values < np.datetime64(qe)))
        if not len(te) or len(tr) < 500:
            continue
        if row_seed is not None:
            tr = np.sort(np.random.default_rng(row_seed).permutation(tr))[::-1]
        rtr = r[tr] if rng is None else rng.permutation(r[tr])
        s, thr = score(kind, X[tr], rtr, X[te]); k_ = s > thr; keep[te] = k_
        log.append(dict(quarter=str(qs.date()), train=int(len(tr)), test=int(len(te)), kept=int(k_.sum())))
    return keep, log


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    ngs, nge = L.gates(m, events_csv=S.events_file(m), extended=True, spike=False)
    end = m.index.max(); print("DATA", m.index.min(), end, flush=True)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18 = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))[MB.COLS]
    k = BB.Mkt(m, closed); bars = {r_: GI.tf_bars(m, r_) for r_ in ("1h", "4h", "1D")}
    gr = R.run(k, bars, GL.CHOSEN, pd.Timestamp("2010-01-01"), end).assign(name="KalpaGRStyle", w=MB.NEW_W, setup=-5)[MB.COLS]
    ideas = [t_.assign(w=MB.NEW_W, setup=-2)[MB.COLS] for t_ in MB.idea_lists(k).values() if len(t_)]
    allc = pd.concat([v18, gr] + ideas, ignore_index=True)
    allc = allc[allc.t_in >= allc.t_in[allc.name.isin(v18.name.unique())].min()]
    pools = {"v1.8": MB.extra_features(BF.features(m, v18), ngs, nge), "All strategies": MB.extra_features(BF.features(m, allc), ngs, nge)}
    res = {"periods": MB.PERIODS, "embargo_days": 5, "caps": dict(max_per_hour=MB.MAX_PER_HOUR, max_same_side=MB.MAX_SAME_SIDE), "variants": {}}
    runs = {"v1.8": ("v1.8", None)}
    for p in pools:
        for kind in ("weighted logistic", "LightGBM return"):
            runs[f"{p} + {kind} brain"] = (p, kind)
    lists = []; keeps = {}
    for nm, (p, kind) in runs.items():
        t = pools[p]; setups = sorted(t.name.unique())
        if kind is None:
            sel = t[t.t_in >= "2016-01-01"]; logq = []
        else:
            kp, logq = walk_forward(t, kind, setups); keeps[nm] = kp; sel = MB.caps(MB.selected(t, kp, np.ones(len(t))))
            tt = t.t_in.values >= np.datetime64(MB.FIRST_TEST); kk = kp[tt]; ft = t[tt]
            res.setdefault("skip_stats", {})[nm] = dict(candidates=int(tt.sum()), kept=int(kk.sum()),
                                                        kept_r_stress=round(float(ft.r_stress[kk].mean()), 4) if kk.any() else None,
                                                        skipped_r_stress=round(float(ft.r_stress[~kk].mean()), 4) if (~kk).any() else None,
                                                        per_setup_kept_share={s_: round(float(kk[ft.name.values == s_].mean()), 3) for s_ in setups})
            print("SKIPSTATS", nm, res["skip_stats"][nm], flush=True)
        r, d = MB.account(nm, sel); r["quarters"] = logq
        dd = d[(d.t_in >= "2017-01-01") & (d.t_in < BF.LIVE)]
        r["per_setup_oos"] = {n_: dict(trades=int(len(g)), usd=round(float(g.usd.sum()), 0)) for n_, g in dd.groupby("name")}
        print("SETUPS", nm, r["per_setup_oos"], flush=True)
        res["variants"][nm] = r; lists.append(d)
    brains = [n for n in runs if runs[n][1] is not None]
    best = max(brains, key=lambda n: res["variants"][n][OOS].get("usd_stress", -1e9)); res["best_brain"] = best
    b0 = res["variants"]["v1.8"][OOS]; b1 = res["variants"][best][OOS]
    res["verdict"] = dict(best=best, beats_v18_oos_usd_stress=bool(b1["usd_stress"] > b0["usd_stress"]),
                          beats_v18_oos_pf_stress=bool((b1["pf_stress"] or 0) > (b0["pf_stress"] or 0)), dd_not_worse=bool(b1["max_dd"] <= b0["max_dd"]),
                          more_trades=bool(b1["trades"] > b0["trades"]))
    print("VERDICT", res["verdict"], flush=True)
    p, kind = runs[best]; t = pools[p]; setups = sorted(t.name.unique()); null = []
    for sd in range(5):
        kp, _ = walk_forward(t, kind, setups, shuffle_labels=sd)
        a = LA.account_fixed(MB.caps(MB.selected(t, kp, np.ones(len(t)))).sort_values("t_in").reset_index(drop=True))
        dd = a[(a.skip == "") & (a.t_in >= "2017-01-01") & (a.t_in < BF.LIVE)]
        null.append(round(float(LA.block(dd).get("usd_stress", 0)), 0))
    res["label_shuffle_usd_stress_oos"] = dict(real=b1["usd_stress"], shuffled=null, share_shuffled_at_least_real=round(float(np.mean([x >= b1["usd_stress"] for x in null])), 2))
    print("SHUFFLE", res["label_shuffle_usd_stress_oos"], flush=True)
    kp2, _ = walk_forward(t, kind, setups, row_seed=123)
    res["reproducible_picks_share"] = round(float((kp2 == keeps[best]).mean()), 4); print("REPRO", res["reproducible_picks_share"], flush=True)
    (out / "meta-brain-v2-2026-12-19.json").write_text(json.dumps(res, indent=1, default=str))
    pd.concat(lists, ignore_index=True)[["variant", "t_in", "t_out", "name", "side", "entry", "stop", "r", "w", "lot", "usd"]].round(5).to_csv(out / "meta-brain-v2-account-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
