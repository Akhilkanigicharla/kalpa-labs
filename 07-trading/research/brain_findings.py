"""A513: the gold bot's ML brain with everything found on 19 Dec added (Akhil: "Enhance our current existing ml with
all the things you found").

What is added to the brain (the live brain is brain_all.py: one logistic model on 8 M5 inputs + setup flags):
  - a new candidate setup it can take or skip: the Gold Reaper rebuild (A510 rules, research/gr_rebuild2.py), at half
    size, unfiltered (its Gold Reaper-fitted filter is NOT used, so 2017-2024 stays unseen for it);
  - regime inputs: H1 and D1 volatility, volatility vs its own 100-day median ("wild gold" days that hurt Donchian H1
    and Pullback M15 in PR 129), 20-day trend in the trade's direction, distance to the 20-day high/low, 4 h and 24 h
    momentum, today's range, session hour and weekday, stop size in H1 ATR, D1 EMA50 side;
  - rolling retrain, as Gold Reaper's author keeps re-tuning: refit every quarter on all earlier trades, with trades
    still open at the cut purged and a 5-day embargo before the quarter;
  - v1.8 as the base (EMT off, PR 132).
Label: the trade made money after double costs. Cut: the share of lowest-scored trades to skip (0-50%) is chosen on the
training trades only, then applied to the next quarter.

Pre-declared variants (no others were run): v1.8 as is; v1.8 + logistic brain; v1.8 + Gold Reaper setup, no brain;
v1.8 + Gold Reaper setup + logistic brain; same + LightGBM brain. Out of sample: every quarter from 2017 (2016 is the
first training year). Fixed $10K account, 0.20 spread, stress adds 0.20 more. A label-shuffle test checks that any gain
is not luck, a reproducibility re-run checks the picks, and research/verify_ml.py recomputes the headline numbers.
Usage (from 07-trading): python3 research/brain_findings.py /tmp/oanda_m1.parquet [out_dir]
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
import gr_infer as GI  # noqa: E402
import gr_learn as GL  # noqa: E402
import gr_rebuild2 as R  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import new_families as N  # noqa: E402
import stack_hours_v17 as S  # noqa: E402

LIVE = str(R.LIVE_FROM)
EMBARGO = pd.Timedelta(days=5)
FIRST_TEST = pd.Timestamp("2017-01-01")
GR_W = 0.5
CUTS = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5)
PERIODS = {"2017 to 21 Oct 2024 (out of sample)": ("2017-01-01", LIVE), "2017-2020": ("2017-01-01", "2021-01-01"),
           "2021 to 21 Oct 2024": ("2021-01-01", LIVE), "Gold Reaper's live weeks": (LIVE, "2100-01-01"), "2017 on": ("2017-01-01", "2100-01-01")}
NUM = ["side", "hour_sin", "hour_cos", "dow", "atr_h1_pct", "atr_d1_pct", "vol_ratio", "trend20", "dist20", "mom4h", "mom24h",
       "dayrange_atr", "stop_atr", "ema_d1_side"]


def features(m: pd.DataFrame, t: pd.DataFrame) -> pd.DataFrame:
    t = t.sort_values("t_in").reset_index(drop=True).copy(); ti = pd.DatetimeIndex(t.t_in); s = t.side.values.astype(float)
    hb = GI.tf_bars(m, "1h"); db = GI.tf_bars(m, "1D")
    def atr(b, dt):
        pc = b.close.shift(); tr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1)
        a = tr.rolling(14).mean(); a.index = a.index + dt; return a
    ah_s = atr(hb, pd.Timedelta("1h")); ad_s = atr(db, pd.Timedelta("1D"))
    ah = ah_s.reindex(ti, method="ffill").values; ad = ad_s.reindex(ti, method="ffill").values
    med = ad_s.rolling(100, min_periods=60).median().reindex(ti, method="ffill").values
    hi20 = db.high.rolling(20).max(); hi20.index = hi20.index + pd.Timedelta("1D"); lo20 = db.low.rolling(20).min(); lo20.index = lo20.index + pd.Timedelta("1D")
    c20 = db.close.shift(19); c20.index = c20.index + pd.Timedelta("1D")
    ed = db.close.ewm(span=50, adjust=False).mean(); ed.index = ed.index + pd.Timedelta("1D")
    cp = m.close.shift().reindex(ti).values
    c4 = m.close.reindex(ti - pd.Timedelta("4h"), method="ffill").values; c24 = m.close.reindex(ti - pd.Timedelta("24h"), method="ffill").values
    dh = m.high.groupby(m.index.normalize()).cummax().shift(); dl = m.low.groupby(m.index.normalize()).cummin().shift()
    h = ti.hour + ti.minute / 60.0
    t["hour_sin"] = np.sin(2 * np.pi * h / 24); t["hour_cos"] = np.cos(2 * np.pi * h / 24); t["dow"] = ti.dayofweek
    t["atr_h1_pct"] = ah / cp * 100; t["atr_d1_pct"] = ad / cp * 100; t["vol_ratio"] = ad / med
    t["trend20"] = (cp - c20.reindex(ti, method="ffill").values) * s / ad
    ext = np.where(s > 0, hi20.reindex(ti, method="ffill").values, lo20.reindex(ti, method="ffill").values)
    t["dist20"] = (cp - ext) * s / ad
    t["mom4h"] = (cp - c4) * s / ah; t["mom24h"] = (cp - c24) * s / ad
    t["dayrange_atr"] = (dh.reindex(ti).values - dl.reindex(ti).values) / ad
    t["stop_atr"] = (t.entry - t.stop).abs().values / ah
    t["ema_d1_side"] = np.sign(cp - ed.reindex(ti, method="ffill").values) * s
    t["r_stress"] = t.r - BB.STRESS / (t.entry - t.stop).abs()
    t["y"] = (t.r_stress > 0).astype(int)
    return t.replace([np.inf, -np.inf], np.nan)


def design(t: pd.DataFrame, setups: list) -> np.ndarray:
    oh = np.stack([(t.name.values == s).astype(float) for s in setups], axis=1)
    return np.hstack([t[NUM].fillna(0.0).values, oh])


def fit_predict(kind: str, Xtr, ytr, Xte, seed=0):
    if kind == "logistic":
        sc = StandardScaler().fit(Xtr); md = LogisticRegression(C=0.5, max_iter=3000).fit(sc.transform(Xtr), ytr)
        return md.predict_proba(sc.transform(Xtr))[:, 1], md.predict_proba(sc.transform(Xte))[:, 1]
    md = lgb.LGBMClassifier(n_estimators=200, learning_rate=0.03, num_leaves=7, min_child_samples=100, subsample=0.8, subsample_freq=1,
                            colsample_bytree=0.8, random_state=seed, deterministic=True, force_row_wise=True, verbose=-1).fit(Xtr, ytr)
    return md.predict_proba(Xtr)[:, 1], md.predict_proba(Xte)[:, 1]


def walk_forward(t: pd.DataFrame, kind: str, setups: list, shuffle_labels: int | None = None, row_seed: int | None = None):
    """keep[] for every trade from FIRST_TEST; quarter by quarter, trained only on trades closed before the cut - embargo."""
    keep = np.zeros(len(t), bool); log = []; X = design(t, setups); y = t.y.values.copy()
    rng = np.random.default_rng(shuffle_labels) if shuffle_labels is not None else None
    for qs in pd.date_range(FIRST_TEST, t.t_in.max(), freq="QS-JAN"):
        qe = qs + pd.DateOffset(months=3)
        tr = np.flatnonzero(t.t_out.values < np.datetime64(qs - EMBARGO))
        te = np.flatnonzero((t.t_in.values >= np.datetime64(qs)) & (t.t_in.values < np.datetime64(qe)))
        if not len(te) or len(tr) < 500:
            continue
        if row_seed is not None:
            tr = np.sort(np.random.default_rng(row_seed).permutation(tr))[::-1]      # same rows, reversed order
        ytr = y[tr] if rng is None else rng.permutation(y[tr])
        ptr, pte = fit_predict(kind, X[tr], ytr, X[te])
        best, bsum = 0.0, -1e18
        for c in CUTS:                                                 # choose the skip share on training trades only
            thr = np.quantile(ptr, c) if c > 0 else -1.0
            k_ = ptr >= thr; val = float((t.r_stress.values[tr] * t.w.values[tr])[k_].sum())
            if val > bsum + 1e-9:
                best, bsum = c, val
        thr = np.quantile(ptr, best) if best > 0 else -1.0
        keep[te] = pte >= thr
        log.append(dict(quarter=str(qs.date()), train=int(len(tr)), test=int(len(te)), skip_share=best, kept=int((pte >= thr).sum())))
    return keep, log


def account(name: str, t: pd.DataFrame):
    a = LA.account_fixed(t.sort_values("t_in").reset_index(drop=True)); d = a[a.skip == ""].copy(); out = {}
    for p, (x, y) in PERIODS.items():
        dd = d[(d.t_in >= x) & (d.t_in < y)]; b = LA.block(dd); b["max_dd_pct"] = LA.dd_pct(dd) if len(dd) else None; out[p] = b
        print("ACCOUNT", name, "|", p, {q: b.get(q) for q in ("trades", "win", "usd", "usd_per_trade", "pf", "pf_stress", "usd_stress", "max_dd", "max_dd_pct")}, flush=True)
    out["years"] = {int(yy): round(float(g.usd.sum()), 0) for yy, g in d.groupby(d.t_in.dt.year)}
    print("YEARS", name, out["years"], flush=True)
    return out, d.assign(variant=name)


def selected(t, kp):
    sel = pd.concat([t[t.t_in < FIRST_TEST], t[(t.t_in >= FIRST_TEST) & kp]])
    return sel[sel.t_in >= "2016-01-01"]


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    end = m.index.max(); print("DATA", m.index.min(), end, flush=True)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18 = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))[["t_in", "t_out", "side", "entry", "stop", "r", "name", "w", "setup"]]
    k = BB.Mkt(m, closed); bars = {r_: GI.tf_bars(m, r_) for r_ in ("1h", "4h", "1D")}
    gr = R.run(k, bars, GL.CHOSEN, pd.Timestamp("2015-06-01"), end)
    gr = gr.assign(name="Gold Reaper rebuild", w=GR_W, setup=-5)[["t_in", "t_out", "side", "entry", "stop", "r", "name", "w", "setup"]]
    base = features(m, v18); both = features(m, pd.concat([v18, gr], ignore_index=True))
    s_base = sorted(base.name.unique()); s_both = sorted(both.name.unique())
    res = {"periods": PERIODS, "embargo_days": 5, "gr_weight": GR_W, "features": NUM, "setups": s_both, "variants": {}}
    print("CANDIDATES v1.8", len(base), "with GR", len(both), flush=True)
    runs = {"v1.8": (base, None, s_base), "v1.8 + logistic brain": (base, "logistic", s_base),
            "v1.8 + Gold Reaper setup, no brain": (both, None, s_both), "v1.8 + Gold Reaper setup + logistic brain": (both, "logistic", s_both),
            "v1.8 + Gold Reaper setup + LightGBM brain": (both, "lgbm", s_both)}
    lists = []; keeps = {}
    for nm, (t, kind, st) in runs.items():
        if kind is None:
            sel = t[t.t_in >= "2016-01-01"]; logq = []
        else:
            kp, logq = walk_forward(t, kind, st); keeps[nm] = kp; sel = selected(t, kp)
            tt = t[t.t_in >= FIRST_TEST]; kk = kp[t.t_in.values >= np.datetime64(FIRST_TEST)]
            res.setdefault("skip_stats", {})[nm] = dict(candidates=int(len(tt)), kept=int(kk.sum()),
                                                        kept_r_stress=round(float(tt.r_stress[kk].mean()), 4),
                                                        skipped_r_stress=round(float(tt.r_stress[~kk].mean()), 4) if (~kk).any() else None,
                                                        per_setup_kept_share={s_: round(float(kk[tt.name.values == s_].mean()), 3) for s_ in st})
            print("SKIPSTATS", nm, res["skip_stats"][nm], flush=True)
        r, d = account(nm, sel); r["quarters"] = logq; res["variants"][nm] = r; lists.append(d)
    oos = "2017 to 21 Oct 2024 (out of sample)"
    brains = [n for n in runs if runs[n][1] is not None]
    best = max(brains, key=lambda n: res["variants"][n][oos].get("usd_stress", -1e9)); res["best_brain"] = best
    b0 = res["variants"]["v1.8"][oos]; b1 = res["variants"][best][oos]
    res["verdict"] = dict(best=best, beats_v18_oos_usd_stress=bool(b1["usd_stress"] > b0["usd_stress"]),
                          beats_v18_oos_pf_stress=bool((b1["pf_stress"] or 0) > (b0["pf_stress"] or 0)), dd_not_worse=bool(b1["max_dd"] <= b0["max_dd"]))
    print("VERDICT", res["verdict"], flush=True)
    t, kind, st = runs[best]; null = []
    for sd in range(5):                                                # label-shuffle test on the best brain
        kp, _ = walk_forward(t, kind, st, shuffle_labels=sd)
        a = LA.account_fixed(selected(t, kp).sort_values("t_in").reset_index(drop=True)); dd = a[(a.skip == "") & (a.t_in >= "2017-01-01") & (a.t_in < LIVE)]
        null.append(round(float(LA.block(dd).get("usd_stress", 0)), 0))
    res["label_shuffle_usd_stress_oos"] = dict(real=b1["usd_stress"], shuffled=null, share_shuffled_at_least_real=round(float(np.mean([x >= b1["usd_stress"] for x in null])), 2))
    print("SHUFFLE", res["label_shuffle_usd_stress_oos"], flush=True)
    kp2, _ = walk_forward(t, kind, st, row_seed=123)                   # same rows, another order: picks must not change
    res["reproducible_picks_share"] = round(float((kp2 == keeps[best]).mean()), 4); print("REPRO", res["reproducible_picks_share"], flush=True)
    (out / "brain-findings-2026-12-19.json").write_text(json.dumps(res, indent=1, default=str))
    pd.concat(lists, ignore_index=True)[["variant", "t_in", "t_out", "name", "side", "entry", "stop", "r", "w", "lot", "usd"]].round(5).to_csv(out / "brain-findings-account-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
