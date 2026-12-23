"""A511: which of our rebuild's breakouts does Gold Reaper actually take? Learn its skip filter from its public live
trades, then test the filtered rebuild on 2009 - 21 Oct 2024, which neither the calibration (A510) nor this filter saw.

Labels: a rebuild trade in the live weeks is "taken" when Gold Reaper opened a trade on the same side within 3 minutes.
Features are known at the entry minute (no look-ahead): hour, weekday, strategy, H1 and D1 ATR as % of price, how far
the level sat from price an hour before (in H1 ATR), trend vs H1/D1 EMA50 in the trade's direction, the
last 4 hours' and 24 hours' move in the trade's direction, today's range so far vs D1 ATR, minutes since this strategy's
last trade. Model: depth-3 decision tree (readable) and a logistic regression, fitted on the first 60% of live weeks,
checked on the last 40%. The cut keeps about Gold Reaper's own trade count. The same rules are then applied to every
year before it went live.
Exit check: for trades both took, compare outcomes to see where our exits differ from its exits.
Usage (from 07-trading): python3 research/gr_learn.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, export_text

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import best_bots_ideas as BB  # noqa: E402
import gr_infer as GI  # noqa: E402
import gr_rebuild2 as R  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import new_families as N  # noqa: E402
import stack_hours_v17 as S  # noqa: E402

CHOSEN = dict(inside_bp=4.0, tp_pct=0.30, sl_pct=0.5, fo="first", trig_pct=0.15)    # A510 calibration (run 50446850315)
FEATS = ["hour", "dow", "fam_h1", "fam_h4", "fam_d1", "atr_h1_pct", "atr_d1_pct", "gap_atr", "trend_h1", "trend_d1", "mom4h", "mom24h",
         "dayrange_atr", "mins_since_last"]


def add_features(m: pd.DataFrame, t: pd.DataFrame) -> pd.DataFrame:
    t = t.copy(); ti = pd.DatetimeIndex(t.t_in); s = t.side.values; px = t.entry.values
    hb = GI.tf_bars(m, "1h"); db = GI.tf_bars(m, "1D")
    def atr(b, dt):
        pc = b.close.shift(); tr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1)
        a = tr.rolling(14).mean(); a.index = a.index + dt; return a
    ah = atr(hb, pd.Timedelta("1h")).reindex(ti, method="ffill").values; ad = atr(db, pd.Timedelta("1D")).reindex(ti, method="ffill").values
    eh = hb.close.ewm(span=50, adjust=False).mean(); eh.index = eh.index + pd.Timedelta("1h")
    ed = db.close.ewm(span=50, adjust=False).mean(); ed.index = ed.index + pd.Timedelta("1D")
    c_prev = m.close.shift().reindex(ti).values
    t["hour"] = ti.hour; t["dow"] = ti.dayofweek
    t["fam_h1"] = t.name.str.contains(" 1h ").astype(int); t["fam_h4"] = t.name.str.contains(" 4h ").astype(int); t["fam_d1"] = t.name.str.contains(" 1D ").astype(int)
    t["atr_h1_pct"] = ah / px * 100; t["atr_d1_pct"] = ad / px * 100
    t["trend_h1"] = np.sign(c_prev - eh.reindex(ti, method="ffill").values) * s
    t["trend_d1"] = np.sign(c_prev - ed.reindex(ti, method="ffill").values) * s
    c4 = m.close.reindex(ti - pd.Timedelta("4h"), method="ffill").values; c24 = m.close.reindex(ti - pd.Timedelta("24h"), method="ffill").values
    t["mom4h"] = (c_prev - c4) * s / ah; t["mom24h"] = (c_prev - c24) * s / ad
    day0 = ti.normalize()
    dh = m.high.groupby(m.index.normalize()).cummax(); dl = m.low.groupby(m.index.normalize()).cummin()
    t["dayrange_atr"] = (dh.shift().reindex(ti).values - dl.shift().reindex(ti).values) / ad
    # the level: entry is `inside` bp before it; gap from the last close of the strategy's bar
    c60 = m.close.reindex(ti - pd.Timedelta("60min"), method="ffill").values
    t["gap_atr"] = (px / (1 - s * CHOSEN["inside_bp"] / 1e4) - c60) * s / ah        # how far the level was an hour before
    last = t.groupby("name").t_in.shift(); t["mins_since_last"] = ((t.t_in - last).dt.total_seconds() / 60).fillna(1e5).clip(upper=1e5)
    return t


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    end = m.index.max(); print("DATA", m.index.min(), end, flush=True)
    k = BB.Mkt(m, closed); bars = {r: GI.tf_bars(m, r) for r in ("1h", "4h", "1D")}
    full = R.run(k, bars, CHOSEN, m.index[0] + pd.Timedelta(days=40), end)
    full = add_features(m, full).replace([np.inf, -np.inf], np.nan).dropna(subset=FEATS).reset_index(drop=True)
    gr = GI.trades(); gr = gr[(gr["Open Date"] >= R.LIVE_FROM) & (gr["Open Date"] <= end)].copy()
    gr["t_in"] = gr["Open Date"].dt.floor("min"); gr["side"] = gr.s; gr["move"] = (gr.Close - gr.Open) * gr.s
    live = full[full.t_in >= R.LIVE_FROM].copy(); pre = full[full.t_in < R.LIVE_FROM].copy()
    # label: GR took it (same side within 3 min); also carry GR's move for the matched pair
    lab = np.zeros(len(live), bool); grmove = np.full(len(live), np.nan)
    for s in (1, -1):
        li = np.flatnonzero(live.side.values == s); g = gr[gr.side == s].sort_values("t_in"); gt = g.t_in.values
        if not len(li) or not len(gt):
            continue
        tt = live.t_in.values[li]; kk = np.clip(np.searchsorted(gt, tt), 1, len(gt) - 1)
        d0 = np.abs(tt - gt[kk - 1]); d1 = np.abs(tt - gt[kk]); pick = np.where(d0 <= d1, kk - 1, kk); dd = np.minimum(d0, d1)
        ok = dd <= np.timedelta64(3, "m"); lab[li] = ok; grmove[li[ok]] = g.move.values[pick[ok]]
    live["taken"] = lab; live["gr_move"] = grmove
    res = {"chosen_rebuild": CHOSEN, "live_trades": int(len(live)), "taken_share": round(float(lab.mean()), 3)}
    print("LABELS", len(live), "taken", round(float(lab.mean()), 3), flush=True)
    # what differs between taken and skipped
    res["taken_vs_skipped"] = {f: dict(taken=round(float(live.loc[live.taken, f].mean()), 3), skipped=round(float(live.loc[~live.taken, f].mean()), 3)) for f in FEATS}
    for f, v in res["taken_vs_skipped"].items():
        print("FEAT", f, v, flush=True)
    cut = live.t_in.quantile(0.6); tr_ = live[live.t_in <= cut]; te_ = live[live.t_in > cut]
    target_share = len(gr) / max(len(live), 1)                          # keep about GR's own count
    models = {}
    tree = DecisionTreeClassifier(max_depth=3, min_samples_leaf=60, class_weight="balanced", random_state=0).fit(tr_[FEATS], tr_.taken)
    sc = StandardScaler().fit(tr_[FEATS]); lr = LogisticRegression(max_iter=2000, class_weight="balanced").fit(sc.transform(tr_[FEATS]), tr_.taken)
    models["tree"] = (lambda X: tree.predict_proba(X[FEATS])[:, 1]); models["logistic"] = (lambda X: lr.predict_proba(sc.transform(X[FEATS]))[:, 1])
    res["tree_rules"] = export_text(tree, feature_names=FEATS); print("TREE\n" + res["tree_rules"], flush=True)
    res["logistic_coef"] = dict(zip(FEATS, [round(float(c), 3) for c in lr.coef_[0]])); print("LOGIT", res["logistic_coef"], flush=True)
    gr_weeks = (end - R.LIVE_FROM).days / 7; pre_weeks = (R.LIVE_FROM - pre.t_in.min()).days / 7
    res["filters"] = {}
    for nm, f in models.items():
        thr = float(np.quantile(f(tr_), 1 - target_share))
        def keep(X): return f(X) >= thr
        te_k = te_[keep(te_)]; tr_k = tr_[keep(tr_)]
        prec_te = round(float(te_k.taken.mean()), 3) if len(te_k) else None; rec_te = round(float(te_.taken[keep(te_)].sum() / max(te_.taken.sum(), 1)), 3)
        lv = live[keep(live)]; pr = pre[keep(pre)]
        r = dict(threshold=round(thr, 4), holdout_precision=prec_te, holdout_recall=rec_te, base_precision_holdout=round(float(te_.taken.mean()), 3),
                 live_weeks=R.shape(lv, gr_weeks), out_of_sample_2009_2024=R.shape(pr, pre_weeks),
                 oos_by_year={int(y): R.shape(g, 52) for y, g in pr.groupby(pr.t_in.dt.year)})
        res["filters"][nm] = r
        print("FILTER", nm, {q: r[q] for q in ("threshold", "holdout_precision", "holdout_recall", "base_precision_holdout")}, flush=True)
        print("FILTER", nm, "live", r["live_weeks"], flush=True); print("FILTER", nm, "OOS", r["out_of_sample_2009_2024"], flush=True)
        for y, v in r["oos_by_year"].items():
            print("FYEAR", nm, y, v.get("trades"), v.get("win"), v.get("move_pf"), v.get("move_pf_double_cost"), flush=True)
        full[f"keep_{nm}"] = keep(full)
    res["unfiltered"] = dict(live=R.shape(live, gr_weeks), oos=R.shape(pre, pre_weeks))
    print("UNFILTERED", res["unfiltered"], flush=True)
    # exits: matched pairs
    mp = live[live.taken]
    res["exit_check"] = dict(pairs=int(len(mp)), our_win=round(float((mp.move > 0).mean()), 3), gr_win=round(float((mp.gr_move > 0).mean()), 3),
                             both_win=round(float(((mp.move > 0) & (mp.gr_move > 0)).mean()), 3),
                             gr_win_we_lose=round(float(((mp.move <= 0) & (mp.gr_move > 0)).mean()), 3),
                             we_win_gr_loses=round(float(((mp.move > 0) & (mp.gr_move <= 0)).mean()), 3),
                             our_avg_move=round(float(mp.move.mean()), 3), gr_avg_move=round(float(mp.gr_move.mean()), 3),
                             our_median_hold_min=round(float((mp.t_out - mp.t_in).dt.total_seconds().median() / 60), 1))
    print("EXITS", res["exit_check"], flush=True)
    (out / "gr-learn-2026-12-19.json").write_text(json.dumps(res, indent=1, default=str))
    full.round(5).to_csv(out / "gr-learn-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
