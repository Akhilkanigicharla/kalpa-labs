"""A512: the final candidate gold bot. Gold Reaper rebuild (A510 rules + A511 skip filter refitted on all of Gold
Reaper's live weeks) on its own and combined with v1.8, on a fixed $10K like the demo, against v1.8 alone.

Out of sample for the rebuild: everything before 22 Oct 2024 (its rules and filter were fitted only to match Gold
Reaper's live trades after that date). Costs: 0.20 spread on every trade; stress adds 0.20 more. A random-direction null
test checks the rebuild's entries. Every trade is saved with its $ result so research/verify_final.py can recompute the
headline numbers independently, and 300 trades are re-simulated by a separate plain-Python loop as a third check.
The filter's coefficients, scaler and cut are saved for the MT5 build.
Usage (from 07-trading): python3 research/final_bot.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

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
PERIODS = (("2016-2020", "2016-01-01", "2021-01-01"), ("2021 to 21 Oct 2024", "2021-01-01", LIVE),
           ("Gold Reaper's live weeks", LIVE, "2100-01-01"), ("2016 on", "2016-01-01", "2100-01-01"))


def label(live: pd.DataFrame, gr: pd.DataFrame) -> np.ndarray:
    lab = np.zeros(len(live), bool)
    for s in (1, -1):
        li = np.flatnonzero(live.side.values == s); gt = np.sort(gr.t_in.values[gr.side.values == s])
        if not len(li) or not len(gt):
            continue
        tt = live.t_in.values[li]; k = np.clip(np.searchsorted(gt, tt), 1, len(gt) - 1)
        lab[li] = np.minimum(np.abs(tt - gt[k - 1]), np.abs(tt - gt[k])) <= np.timedelta64(3, "m")
    return lab


def plain_resim(m: pd.DataFrame, row, p: dict) -> tuple[float, pd.Timestamp]:
    """Independent re-simulation of one rebuild trade with a plain loop over 1-minute bars (third check)."""
    sp = BB.SP; s = int(row.side); entry = float(row.entry); risk = entry * p["sl_pct"] / 100.0
    stop = entry - s * risk; tp = entry + s * entry * p["tp_pct"] / 100.0
    trig = entry * p["trig_pct"] / 100.0; lock = entry * R.LOCK_PCT / 100.0
    seg = m.loc[row.t_in:].iloc[: R.MAX_HOLD + 2]
    o, h, l, c = seg.open.values, seg.high.values, seg.low.values, seg.close.values; ts = seg.index
    peak = 0.0; checked = False; n_max = min(len(seg) - 1, R.MAX_HOLD)
    for j in range(n_max):
        if s > 0:
            if l[j] <= stop: return (min(stop, o[j]) if j > 0 else stop), ts[j]
            if h[j] >= tp: return tp, ts[j]
            best = h[j] - entry
        else:
            if h[j] + sp >= stop: return (max(stop, o[j] + sp) if j > 0 else stop), ts[j]
            if l[j] + sp <= tp: return tp, ts[j]
            best = entry - l[j] - sp
        if not checked and ts[j].minute % 15 == 14:
            checked = True
            if (s > 0 and c[j] < entry) or (s < 0 and c[j] > entry):
                return (o[j + 1] if s > 0 else o[j + 1] + sp), ts[j + 1]
        if best > peak:
            peak = best
            if peak >= trig:
                new = entry + s * max(lock, peak - trig)
                stop = max(stop, new) if s > 0 else min(stop, new)
    return (o[n_max] if s > 0 else o[n_max] + sp), ts[n_max]


def report(name: str, t: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    a = LA.account_fixed(t.sort_values("t_in").reset_index(drop=True)); d = a[a.skip == ""].copy()
    out = {}
    for nm, x, y in PERIODS:
        dd = d[(d.t_in >= x) & (d.t_in < y)]; b = LA.block(dd); b["max_dd_pct"] = LA.dd_pct(dd) if len(dd) else None
        b["expectancy_usd"] = b.get("usd_per_trade"); out[nm] = b
        print("ACCOUNT", name, "|", nm, {q: b.get(q) for q in ("trades", "win", "usd", "usd_per_trade", "pf", "pf_stress", "usd_stress", "max_dd", "max_dd_pct")}, flush=True)
    last = d.t_in.max() - pd.Timedelta(days=365); out["last 12 months"] = LA.block(d[d.t_in >= last])
    out["years"] = {int(y): round(float(g.usd.sum()), 0) for y, g in d.groupby(d.t_in.dt.year)}
    out["skipped"] = {q: int(v) for q, v in a.skip.value_counts().items() if q}
    print("YEARS", name, out["years"], flush=True)
    return out, d.assign(variant=name)


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    end = m.index.max(); print("DATA", m.index.min(), end, flush=True)
    k = BB.Mkt(m, closed); bars = {r: GI.tf_bars(m, r) for r in ("1h", "4h", "1D")}
    full = R.run(k, bars, GL.CHOSEN, m.index[0] + pd.Timedelta(days=40), end)
    full = GL.add_features(m, full).replace([np.inf, -np.inf], np.nan).dropna(subset=GL.FEATS).reset_index(drop=True)
    gr = GI.trades(); gr = gr[(gr["Open Date"] >= R.LIVE_FROM) & (gr["Open Date"] <= end)].copy()
    gr["t_in"] = gr["Open Date"].dt.floor("min"); gr["side"] = gr.s
    live = full[full.t_in >= R.LIVE_FROM]; y = label(live, gr)
    sc = StandardScaler().fit(live[GL.FEATS]); lr = LogisticRegression(max_iter=3000, class_weight="balanced").fit(sc.transform(live[GL.FEATS]), y)
    pr = lr.predict_proba(sc.transform(full[GL.FEATS]))[:, 1]
    thr = float(np.quantile(pr[full.t_in >= R.LIVE_FROM], 1 - len(gr) / max(len(live), 1)))
    keep = pr >= thr; rb = full[keep].copy()
    res = {"data_end": str(end), "rebuild_rules": GL.CHOSEN, "filter": dict(features=GL.FEATS, mean=list(np.round(sc.mean_, 6)), scale=list(np.round(sc.scale_, 6)),
                                                                          coef=list(np.round(lr.coef_[0], 6)), intercept=round(float(lr.intercept_[0]), 6), threshold=round(thr, 6))}
    print("FILTER", res["filter"], flush=True)
    lk = keep[full.t_in.values >= np.datetime64(R.LIVE_FROM)]
    res["live_match_after_filter"] = dict(precision=round(float(y[lk].mean()), 3), recall=round(float(y[lk].sum() / max(y.sum(), 1)), 3))
    print("MATCH", res["live_match_after_filter"], flush=True)
    pre = rb[rb.t_in < R.LIVE_FROM]
    res["rebuild_R_2009_2015"] = BB.rstats(rb[rb.t_in < "2016-01-01"]); print("R 2009-2015", res["rebuild_R_2009_2015"], flush=True)
    res["rebuild_R_before_live"] = BB.rstats(pre); print("R before live", res["rebuild_R_before_live"], flush=True)
    res["null_test_before_live"] = BB.null_test(k, pre.reset_index(drop=True), runs=50); print("NULL", res["null_test_before_live"], flush=True)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    g = rb[rb.t_in.dt.year >= 2016]
    variants = {"v1.8": v18, "Gold Reaper rebuild": BB.with_bot(v18.iloc[0:0], g, 1.0, "GR rebuild"),
                "v1.8 + rebuild (0.5)": BB.with_bot(v18, g, 0.5, "GR rebuild"), "v1.8 + rebuild (1.0)": BB.with_bot(v18, g, 1.0, "GR rebuild")}
    lists = []
    res["accounts"] = {}
    for nm, t in variants.items():
        r, d = report(nm, t); res["accounts"][nm] = r; lists.append(d)
    # third check: plain-Python re-simulation of 300 rebuild trades
    smp = rb.sample(n=min(300, len(rb)), random_state=1)
    agree = []
    for _, row in smp.iterrows():
        ex, tout = plain_resim(m, row, GL.CHOSEN)
        r2 = (ex - row.entry) * row.side / (row.entry * GL.CHOSEN["sl_pct"] / 100.0)
        agree.append((abs(r2 - row.r) < 1e-6) and (tout == row.t_out))
    res["plain_resim_agreement"] = dict(trades=len(agree), same_exit_and_time=round(float(np.mean(agree)), 3)); print("RESIM", res["plain_resim_agreement"], flush=True)
    (out / "final-bot-2026-12-19.json").write_text(json.dumps(res, indent=1, default=str))
    pd.concat(lists, ignore_index=True)[["variant", "t_in", "t_out", "name", "side", "entry", "stop", "r", "w", "lot", "usd"]].round(5).to_csv(out / "final-bot-account-trades.csv", index=False)
    rb.round(5).to_csv(out / "final-bot-rebuild-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
