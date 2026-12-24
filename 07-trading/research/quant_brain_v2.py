"""A557 step 2: the "human quant brain" design tested against v1.9 (23 Dec 2026, Akhil: forecast setups ahead, confirm
on all timeframes, enter more trades, take quick wins and let the others run).

Rules fixed before the run (research/quant-brain-2026-12-23.md section 3). All on v1.9's own trade list (its 10 setups
decide WHERE a trade can start), the same data, fixed $10K account, 0.30% x weight risk, 2% open-risk cap, $150 day
stop, double costs, as in A516-A519 and A552:
  a   v1.9 as it runs on the demo.
  q   quick win + runner: each trade is split in two halves; the quick half takes profit at +1R if price gets there
      before the trade's own exit, the runner half keeps the trade's own exit.
  s   scale-in on confirmation: when the trade has the top-down confirmations (td_score >= 3, A552) AND the forecast
      model agrees with its direction (walk-forward probability > 0.55), a second entry of 0.5x size is added at the
      same minute as a quick-win trade (+1R target, same stop). Most risk on one idea = 1.5x normal.
  qs  q + s together.
  g   forecast gate: skip trades the forecast model disagrees with strongly (probability of the trade's direction < 0.40).
  m   g with gold's macro drivers added to the forecast model (US dollar index and 10-year real yield, daily from FRED,
      used only from the day after they are published; CPI/jobs/FOMC timing is already an input).
The forecast model: LightGBM direction classifier, 24 hours ahead, on the hourly price inputs of research/forecast_bench.py
(+ macro for m), refitted every quarter from 2017 on hours whose 24-hour outcome was known before the quarter minus a
5-day embargo. (forecast_bench.py checks whether any foundation model beats it; if one did, it would replace it here.)
Win rule: more profit than v1.9 at double costs 2017 to Dec 2026, worst drop not bigger, better in at least 2 of the 3
blocks, and luck test passed (20 random versions of the same size, same count of skipped or scaled trades: at most 4
reach its profit). Also reported for each: share of green days, worst day, daily Sharpe.
Usage (from 07-trading): python3 research/quant_brain_v2.py /tmp/oanda_m1.parquet [out_dir] [macro_csv]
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
import topdown_features as TF  # noqa: E402
from quant_brain_parts import MACRO, macro_daily, quick_exit, split_rows  # noqa: E402

BASE = "a  v1.9 (on the demo now)"
HZ = 24


def forecast_prob(m, t, macro=None):
    """Walk-forward P(gold higher in 24 h) at each trade's entry, from the last closed hour."""
    import lightgbm as lgb
    h = m.resample("1h", label="left", closed="left").agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                                                          close=("close", "last")).dropna()
    X = FB.features(h)
    if macro is not None:
        mm = macro.reindex(h.index + pd.Timedelta("1h"), method="ffill"); mm.index = h.index; X = X.join(mm[MACRO])
    c = h.close.values; y = (np.r_[c[HZ:], [np.nan] * HZ] > c).astype(float); y[-HZ:] = np.nan
    known = (h.index + pd.Timedelta("1h")).values                               # hour k closes here
    j = np.searchsorted(known, t.t_in.values, "right") - 1; p = np.full(len(t), np.nan)
    tin = t.t_in.values
    for qs in pd.date_range(MB.FIRST_TEST, t.t_in.max(), freq="QS-JAN"):
        qe = qs + pd.DateOffset(months=3); te = np.flatnonzero((tin >= np.datetime64(qs)) & (tin < np.datetime64(qe)) & (j >= 0))
        if not len(te):
            continue
        cut = np.searchsorted(known, np.datetime64(qs - MB.EMBARGO)) - HZ; tr = np.arange(250, max(cut, 250)); tr = tr[~np.isnan(y[tr])]
        md = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=300, subsample=0.8, subsample_freq=1,
                                colsample_bytree=0.8, random_state=0, deterministic=True, force_row_wise=True, verbose=-1)
        md.fit(X.values[tr], y[tr].astype(int)); p[te] = md.predict_proba(X.values[j[te]])[:, 1]
    return p


def account(nm, sel, res, frames):
    r, d = BS.account(nm, sel)
    for p_, (x, y) in BS.PERIODS.items():
        r[p_].update(GD.daily(d[(d.t_in >= x) & (d.t_in < y)]))
    res["variants"][nm] = r; frames.append(d)


def main(path, out_dir=None, macro_csv=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    ngs, nge = L.gates(m, events_csv=S.events_file(m), extended=True, spike=False)
    print("DATA", m.index.min(), m.index.max(), flush=True)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18 = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))[MB.COLS]
    t = TF.topdown_features(m, MB.extra_features(BF.features(m, v18), ngs, nge))
    oos = t.t_in.values >= np.datetime64(MB.FIRST_TEST); t16 = t.t_in.values >= np.datetime64("2016-01-01")
    k1 = np.where(oos, QF.q1_wild(t), True)
    hit, th = quick_exit(m, t); macro = macro_daily(macro_csv)
    p_up = forecast_prob(m, t); pd_dir = np.where(t.side.values > 0, p_up, 1 - p_up)
    res = {"periods": BS.PERIODS, "macro_used": macro is not None, "variants": {},
           "quick_hit_share_v19_oos": round(float(hit[k1 & oos].mean()), 4)}
    # forecast quality at the trades (v1.9, out of sample): does a higher probability mean better trades?
    ok = k1 & oos & ~np.isnan(pd_dir); bins = pd.cut(pd_dir[ok], [0, 0.4, 0.45, 0.5, 0.55, 0.6, 1.0])
    res["forecast_vs_trade_r"] = {str(b): dict(trades=int(g.size), avg_r_double_cost=round(float(g.mean()), 4))
                                  for b, g in pd.Series(t.r_stress.values[ok]).groupby(bins, observed=True)}
    print("FORECAST_BINS", json.dumps(res["forecast_vs_trade_r"]), flush=True)
    variants = {}
    base = t[k1 & t16]; variants[BASE] = base
    hb, thb = hit[k1 & t16], th[k1 & t16]
    variants["q  quick win + runner"] = split_rows(base.reset_index(drop=True), hb, thb)
    conf = (t.td_score.values >= 3) & (pd_dir > 0.55) & oos
    add = t[k1 & t16 & conf].copy(); ha = hit[k1 & t16 & conf]; tha = th[k1 & t16 & conf]
    add_rows = add.assign(w=add.w * 0.5, r=np.where(ha, 1.0, add.r), t_out=np.where(ha, tha, add.t_out), name=add.name + " (add)")
    variants["s  scale-in on confirmation"] = pd.concat([base, add_rows], ignore_index=True)
    variants["qs quick win + runner + scale-in"] = pd.concat([variants["q  quick win + runner"], add_rows], ignore_index=True)
    kg = np.where(oos, ~(pd_dir < 0.40), True); variants["g  forecast gate"] = t[k1 & kg & t16]
    if macro is not None:
        p2 = forecast_prob(m, t, macro); pd2 = np.where(t.side.values > 0, p2, 1 - p2)
        km = np.where(oos, ~(pd2 < 0.40), True); variants["m  forecast gate + macro"] = t[k1 & km & t16]
    res["scaled_in_trades_oos"] = int(conf[k1 & t16].sum())
    frames = []
    for nm, sel in variants.items():
        account(nm, sel, res, frames)
    # luck tests
    b0 = res["variants"][BASE]; rng = np.random.default_rng(46); ob = np.flatnonzero(base.t_in.values >= np.datetime64(MB.FIRST_TEST)); luck = {}
    elig = np.flatnonzero((t.t_in.values >= np.datetime64(MB.FIRST_TEST)) & k1 & t16)
    for nm in [n for n in variants if n != BASE]:
        real = res["variants"][nm][BS.MAIN]["usd_stress"]; rs = []
        for _ in range(20):
            if nm.startswith(("g", "m")):
                nskip = len(base) - len(variants[nm]); k = np.ones(len(base), bool)
                if nskip > 0:
                    k[rng.choice(ob, nskip, replace=False)] = False
                rs.append(TB.oos_usd(base[k]))
            elif nm.startswith("q "):
                rs = None; break                                          # not a selection: no random twin
            else:
                pick = rng.choice(elig, int(conf[k1 & t16].sum()), replace=False); ad = t.iloc[pick]
                rows = ad.assign(w=ad.w * 0.5, r=np.where(hit[pick], 1.0, ad.r), t_out=np.where(hit[pick], th[pick], ad.t_out), name=ad.name + " (add)")
                sel = pd.concat([variants["q  quick win + runner"] if nm.startswith("qs") else base, rows], ignore_index=True)
                rs.append(TB.oos_usd(sel))
        v = res["variants"][nm]; blocks = sum(1 for p_ in TB.BLOCKS if v[p_].get("usd_stress", -1e9) > b0[p_].get("usd_stress", -1e9))
        luck[nm] = dict(random=rs, random_at_least_real=None if rs is None else int(sum(x >= real for x in rs)))
        luck[nm].update(more_profit=bool(real > b0[BS.MAIN]["usd_stress"]), drop_not_bigger=bool(v[BS.MAIN]["max_dd"] <= b0[BS.MAIN]["max_dd"]),
                        blocks_better=blocks, more_green_days=bool(v[BS.MAIN].get("green_share", 0) > b0[BS.MAIN].get("green_share", 0)))
        luck[nm]["wins"] = bool(luck[nm]["more_profit"] and luck[nm]["drop_not_bigger"] and blocks >= 2 and (rs is None or luck[nm]["random_at_least_real"] <= 4))
        print("RULE", nm, json.dumps(luck[nm]), flush=True)
    res["win_rule"] = luck; res["verdict"] = dict(winners=[n for n in luck if luck[n]["wins"]], keep_v19=not any(luck[n]["wins"] for n in luck))
    print("VERDICT", res["verdict"], flush=True)
    (out / "quant-brain-2026-12-23.json").write_text(json.dumps(res, indent=1, default=str))
    pd.concat(frames, ignore_index=True)[["variant", "t_in", "t_out", "name", "side", "entry", "stop", "r", "w", "lot", "usd"]].to_csv(
        out / "quant-brain-account-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None, sys.argv[3] if len(sys.argv) > 3 else None))
