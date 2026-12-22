"""A518: v1.9 candidates built from the methods of trading-competition winners, aimed at Akhil's goal of profit at the
end of as many days as possible (22 Dec 2026). Sources and placings: research/validation/competition-winners-2026-12-22.md.

Base v1.9 = v1.8 + the wild-gold skip (A517 Q1: Donchian H1 and Pullback M15 skipped when D1 volatility is far above its
100-day median, cut refitted quarterly). Layers, fixed here before the run:
  E  ensemble brain, votes only to skip clear losers. Three model families refitted every MONTH on all trades closed
     before the month minus a 5-day embargo (Jane Street 2020-21 1st place: purge gap; Jane Street 2024-25 write-up and
     Optiver 2023 1st place: frequent refits): weighted logistic, labels weighted by |R| (Jane Street 1st place weighting);
     LightGBM classifiers on three labels (R > 0, R > 0.5, R > -0.5) averaged over 3 seeds (multi-label + seed averaging,
     Jane Street 1st place, G-Research winners used LightGBM); LightGBM return model. A trade is skipped only when all
     three agree it is bad (logistic < 0.5, label average below the training base rate, predicted R < 0). No threshold fitted.
  D  day profit lock: no new entries once the day's closed profit (after double costs) reaches X, X picked each quarter
     from {$30, $60, $100, off} on earlier days by the Jane Street daily utility score (total x capped daily Sharpe).
Versions: v1.8; v1.9; v1.9 + E; v1.9 + D; v1.9 + E + D. Inputs: the 31 A517 inputs (regime, volatility, session, news timing,
strategy agreement, crowding, recent results, H1/H4/D1 RSI, Bollinger width, EMA slope, M15/D1 ATR ratio).
Reported per version, 2017 to Dec 2026 out of sample, fixed $10K, double costs: profit, worst drop, trades a day, share
of green days, worst day, daily utility. Luck test for the best: 20 random skips of the same size. verify_ml.py recomputes.
Usage (from 07-trading): python3 research/green_days.py /tmp/oanda_m1.parquet [out_dir]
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
import brain_findings as BF  # noqa: E402
import brain_sizing as BS  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import meta_brain as MB  # noqa: E402
import new_families as N  # noqa: E402
import quant_ml_final as QF  # noqa: E402
import stack_hours_v17 as S  # noqa: E402

MAIN = BS.MAIN
LOCKS = (30.0, 60.0, 100.0, None)


def months(t):
    for ms in pd.date_range(MB.FIRST_TEST, t.t_in.max(), freq="MS"):
        me = ms + pd.DateOffset(months=1)
        tr = np.flatnonzero(t.t_out.values < np.datetime64(ms - MB.EMBARGO))
        te = np.flatnonzero((t.t_in.values >= np.datetime64(ms)) & (t.t_in.values < np.datetime64(me)))
        if len(te) and len(tr) >= 500:
            yield tr, te


def lgbc(seed):
    return lgb.LGBMClassifier(n_estimators=200, learning_rate=0.03, num_leaves=7, min_child_samples=100, subsample=0.8, subsample_freq=1,
                              colsample_bytree=0.8, random_state=seed, deterministic=True, force_row_wise=True, verbose=-1)


def ensemble_keep(t, cols, shuffle_labels=None):
    keep = np.ones(len(t), bool); X = t[cols].fillna(0.0).values
    X = np.hstack([X, np.stack([(t.name.values == s).astype(float) for s in sorted(t.name.unique())], axis=1)])
    r = t.r_stress.values; rng = np.random.default_rng(shuffle_labels) if shuffle_labels is not None else None
    for tr, te in months(t):
        rt = r[tr] if rng is None else rng.permutation(r[tr])
        sc = StandardScaler().fit(X[tr])
        lr = LogisticRegression(C=0.5, max_iter=3000).fit(sc.transform(X[tr]), (rt > 0).astype(int), sample_weight=np.abs(rt) + 1e-6)
        p1 = lr.predict_proba(sc.transform(X[te]))[:, 1]
        labs = [(rt > 0), (rt > 0.5), (rt > -0.5)]; p2 = np.zeros(len(te)); base = np.mean([y.mean() for y in labs])
        for y in labs:
            for sd in range(3):
                p2 += lgbc(sd).fit(X[tr], y.astype(int)).predict_proba(X[te])[:, 1]
        p2 /= 9.0
        reg = lgb.LGBMRegressor(n_estimators=200, learning_rate=0.03, num_leaves=7, min_child_samples=200, subsample=0.8, subsample_freq=1,
                                colsample_bytree=0.8, random_state=0, deterministic=True, force_row_wise=True, verbose=-1).fit(X[tr], np.clip(rt, -3, 5))
        p3 = reg.predict(X[te])
        keep[te] = ~((p1 < 0.5) & (p2 < base) & (p3 < 0))
    return keep


def first_pass_usd(t):
    a = LA.account_fixed(t.sort_values("t_in").reset_index(drop=True))
    s = a.usd - LA.STRESS_EXTRA * a.lot * 100.0
    return a.assign(usd_s=np.where(a.skip == "", s, 0.0))


def daily(d):
    s = (d.usd - LA.STRESS_EXTRA * d.lot * 100.0).groupby(d.t_out.dt.normalize()).sum()
    if not len(s):
        return dict(days=0)
    sh = float(s.mean() / s.std() * np.sqrt(250)) if s.std() > 0 else 0.0
    return dict(days=int(len(s)), green_share=round(float((s > 0).mean()), 4), worst_day=round(float(s.min()), 0), best_day=round(float(s.max()), 0),
                daily_sharpe=round(sh, 2), utility=round(float(s.sum()) * min(max(sh, 0.0), 6.0), 0))


def lock_filter(a, x):
    """Keep a trade unless the day's closed profit (after double costs) of KEPT trades before its entry is >= x."""
    a = a.sort_values("t_in").reset_index(drop=True); keep = np.ones(len(a), bool)
    if x is None:
        return keep
    day = a.t_in.dt.normalize().values; tin = a.t_in.values; tout = a.t_out.values; u = a.usd_s.values
    for dday in np.unique(day):
        ix = np.flatnonzero(day == dday)
        for k, j in enumerate(ix):
            prev = ix[:k]; prev = prev[keep[prev] & (tout[prev] <= tin[j]) & (pd.DatetimeIndex(tout[prev]).normalize() == dday)]
            if u[prev].sum() >= x:
                keep[j] = False
    return keep


def day_lock(t):
    """Pick X each quarter on earlier days by daily utility; apply it to the quarter."""
    a = first_pass_usd(t); keep = np.ones(len(a), bool); picks = {}
    for qs in pd.date_range(MB.FIRST_TEST, a.t_in.max(), freq="QS-JAN"):
        qe = qs + pd.DateOffset(months=3); trm = (a.t_out < qs - MB.EMBARGO) & (a.t_in >= qs - pd.DateOffset(years=4)); tem = (a.t_in >= qs) & (a.t_in < qe)
        if not tem.any() or trm.sum() < 500:
            continue
        best, bu = None, -1e18
        for x in LOCKS:
            sub = a[trm]; k = lock_filter(sub, x); dd = sub.sort_values("t_in").reset_index(drop=True)[k]
            s = dd.usd_s.groupby(dd.t_out.dt.normalize()).sum(); sh = float(s.mean() / s.std() * np.sqrt(250)) if s.std() > 0 else 0.0
            u = float(s.sum()) * min(max(sh, 0.0), 6.0)
            if u > bu + 1e-9:
                best, bu = x, u
        picks[str(qs.date())] = best
        idx = np.flatnonzero(tem.values); sub = a.iloc[idx]; k = lock_filter(sub, best)
        order = np.argsort(sub.t_in.values, kind="stable"); keep[idx[order]] = k
    a = a.assign(keep=keep)
    return a[a.keep][list(t.columns)], picks


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    ngs, nge = L.gates(m, events_csv=S.events_file(m), extended=True, spike=False)
    print("DATA", m.index.min(), m.index.max(), flush=True)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18 = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))[MB.COLS]
    t = QF.mtf_features(m, MB.extra_features(BF.features(m, v18), ngs, nge)); cols = MB.NUM + QF.MTF
    oos = t.t_in.values >= np.datetime64(MB.FIRST_TEST)
    k1 = np.where(oos, QF.q1_wild(t), True); ke = np.where(oos, ensemble_keep(t, cols), True)
    t16 = t.t_in.values >= np.datetime64("2016-01-01")
    v19 = t[k1 & t16]; v19e = t[k1 & ke & t16]
    v19d, picks_d = day_lock(v19); v19ed, picks_ed = day_lock(v19e)
    lists = {"v1.8": t[t16], "v1.9 (v1.8 + wild-gold skip)": v19, "v1.9 + ensemble brain": v19e, "v1.9 + day profit lock": v19d,
             "v1.9 + ensemble brain + day profit lock": v19ed}
    res = {"periods": BS.PERIODS, "features": cols, "lock_picks": {"v1.9 + day profit lock": picks_d, "v1.9 + ensemble brain + day profit lock": picks_ed},
           "ensemble_skipped_oos": int((~ke & oos).sum()), "ensemble_skipped_r_stress": round(float(t.r_stress.values[~ke & oos].mean()), 4) if (~ke & oos).any() else None,
           "variants": {}}
    print("ENSEMBLE skipped", res["ensemble_skipped_oos"], res["ensemble_skipped_r_stress"], "LOCKS", res["lock_picks"], flush=True)
    frames = []
    for nm, sel in lists.items():
        r, d = BS.account(nm, sel)
        for p, (x, y) in BS.PERIODS.items():
            r[p].update(daily(d[(d.t_in >= x) & (d.t_in < y)]))
        print("DAILY", nm, {p: {k: r[p].get(k) for k in ("green_share", "worst_day", "daily_sharpe", "utility")} for p in BS.PERIODS}, flush=True)
        res["variants"][nm] = r; frames.append(d)
    b0 = res["variants"]["v1.8"][MAIN]; cands = [n for n in lists if n != "v1.8"]
    best = max(cands, key=lambda n: res["variants"][n][MAIN]["utility"]); b1 = res["variants"][best][MAIN]
    res["verdict"] = dict(best_by_daily_utility=best, more_green_days=bool(b1["green_share"] > b0["green_share"]), more_profit=bool(b1["usd_stress"] > b0["usd_stress"]),
                          smaller_worst_drop=bool(b1["max_dd"] < b0["max_dd"]), smaller_worst_day=bool(b1["worst_day"] > b0["worst_day"]),
                          higher_utility=bool(b1["utility"] > b0["utility"]))
    print("VERDICT", res["verdict"], flush=True)
    nskip = len(lists["v1.8"]) - len(lists[best]); rng = np.random.default_rng(5); null = []
    base = lists["v1.8"]; ob = np.flatnonzero(base.t_in.values >= np.datetime64(MB.FIRST_TEST))
    for _ in range(20):
        k = np.ones(len(base), bool)
        if nskip > 0:
            k[rng.choice(ob, nskip, replace=False)] = False
        a = LA.account_fixed(base[k].sort_values("t_in").reset_index(drop=True)); dd = a[(a.skip == "") & (a.t_in >= "2017-01-01")]
        null.append(dict(usd_stress=round(float(LA.block(dd).get("usd_stress", 0)), 0), **{q: daily(dd)[q] for q in ("green_share", "utility")}))
    res["random_skip_same_size"] = dict(real=dict(usd_stress=b1["usd_stress"], green_share=b1["green_share"], utility=b1["utility"]), random=null,
                                        share_random_utility_at_least_real=round(float(np.mean([x["utility"] >= b1["utility"] for x in null])), 2),
                                        share_random_green_at_least_real=round(float(np.mean([x["green_share"] >= b1["green_share"] for x in null])), 2))
    print("RANDOMSKIP", res["random_skip_same_size"]["share_random_utility_at_least_real"], res["random_skip_same_size"]["share_random_green_at_least_real"], flush=True)
    (out / "green-days-2026-12-22.json").write_text(json.dumps(res, indent=1, default=str))
    pd.concat(frames, ignore_index=True)[["variant", "t_in", "t_out", "name", "side", "entry", "stop", "r", "w", "lot", "usd"]].round(5).to_csv(out / "green-days-account-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
