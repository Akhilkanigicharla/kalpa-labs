"""A516: update the existing ML brain so it bets more on better trades (22 Dec 2026, Akhil: "Update existing ml brain").

What changes: v1.8 keeps every trade it takes today (its own ML tree gate and brain stay as they are). On top, a new
sizing layer scores each trade at entry and sets its size between 0.5x and 1.5x of normal: meta-labelling used for bet
sizing rather than for skipping (Lopez de Prado 2018, Advances in Financial ML ch. 3 and 10; Joubert 2022,
"Meta-Labeling: Theory and Framework", J. Financial Data Science). The A514/A514b runs showed that skipping trades cut
v1.8's profit by two thirds, so this keeps the trade count and only moves size.

Inputs: the 21 A514 inputs (regime, volatility, session, news timing, strategy agreement, crowding, recent results).
Score: (a) weighted logistic, label "made money after double costs", each trade weighted by the size of its result;
(b) LightGBM predicting the result in R after double costs (clipped -3..+5). Size = 0.5 + the score's percentile within
that quarter's training scores (so 0.5x to 1.5x, about 1.0x on average). Refit every quarter from 2017 on all trades
closed before the quarter minus a 5-day embargo, through the latest data (Dec 2026). All of 2017 to Dec 2026 is out of
sample for these models. The account keeps its 0.30% x weight risk, 2% open-risk cap and $150 day stop.
Ships only if it beats v1.8 out of sample on both profit at double costs and max drawdown (Akhil's rule, 19 Dec).
Checks: 5 label shuffles on the best version, a reproducibility re-run, and research/verify_ml.py.
Usage (from 07-trading): python3 research/brain_sizing.py /tmp/oanda_m1.parquet [out_dir]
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
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import meta_brain as MB  # noqa: E402
import meta_brain_v2 as MB2  # noqa: E402
import new_families as N  # noqa: E402
import stack_hours_v17 as S  # noqa: E402

MAIN = "2017 to Dec 2026 (out of sample)"
PERIODS = {MAIN: ("2017-01-01", "2100-01-01"), "2017-2020": ("2017-01-01", "2021-01-01"), "2021-2024": ("2021-01-01", "2025-01-01"),
           "2025 to Dec 2026": ("2025-01-01", "2100-01-01"), "last 12 months": ("2025-12-11", "2100-01-01")}


def sizes(t, kind, setups, shuffle_labels=None, row_seed=None):
    mult = np.ones(len(t)); X = MB.design(t, setups); r = t.r_stress.values.copy()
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
        both, _ = MB2.score(kind, X[tr], rtr, np.vstack([X[tr], X[te]]))
        str_, ste = both[:len(tr)], both[len(tr):]
        mult[te] = 0.5 + np.searchsorted(np.sort(str_), ste, "right") / len(str_)
    return mult


def account(name, t):
    a = LA.account_fixed(t.sort_values("t_in").reset_index(drop=True)); d = a[a.skip == ""].copy(); out = {}
    for p, (x, y) in PERIODS.items():
        dd = d[(d.t_in >= x) & (d.t_in < y)]; b = LA.block(dd); b["max_dd_pct"] = LA.dd_pct(dd) if len(dd) else None
        days = len(pd.bdate_range(max(pd.Timestamp(x), dd.t_in.min()).normalize(), dd.t_in.max())) if len(dd) else 1
        b["trades_per_day"] = round(len(dd) / max(days, 1), 2); out[p] = b
        print("ACCOUNT", name, "|", p, {q: b.get(q) for q in ("trades", "trades_per_day", "win", "usd", "pf", "pf_stress", "usd_stress", "max_dd", "max_dd_pct")}, flush=True)
    out["years"] = {int(yy): round(float(g.usd.sum()), 0) for yy, g in d.groupby(d.t_in.dt.year)}
    print("YEARS", name, out["years"], flush=True)
    return out, d.assign(variant=name)


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    ngs, nge = L.gates(m, events_csv=S.events_file(m), extended=True, spike=False)
    print("DATA", m.index.min(), m.index.max(), flush=True)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18 = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))[MB.COLS]
    t = MB.extra_features(BF.features(m, v18), ngs, nge); setups = sorted(t.name.unique())
    base = t[t.t_in >= "2016-01-01"]
    res = {"periods": PERIODS, "embargo_days": 5, "size_range": [0.5, 1.5], "features": MB.NUM, "variants": {}}
    lists = []; mults = {}
    r, d = account("v1.8", base); res["variants"]["v1.8"] = r; lists.append(d)
    runs = {"v1.8 + sizing brain (weighted logistic)": "weighted logistic", "v1.8 + sizing brain (LightGBM return)": "LightGBM return"}
    for nm, kind in runs.items():
        mu = sizes(t, kind, setups); mults[nm] = mu
        tt = t.t_in.values >= np.datetime64(MB.FIRST_TEST)
        big = mu[tt] > 1.25; small = mu[tt] < 0.75; rs = t.r_stress.values[tt]
        res.setdefault("size_check", {})[nm] = dict(mean_size=round(float(mu[tt].mean()), 3), big_trades_r_stress=round(float(rs[big].mean()), 4),
                                                    small_trades_r_stress=round(float(rs[small].mean()), 4), corr_size_r=round(float(np.corrcoef(mu[tt], rs)[0, 1]), 4))
        print("SIZECHECK", nm, res["size_check"][nm], flush=True)
        r, d = account(nm, t.assign(w=t.w * mu)[t.t_in >= "2016-01-01"]); res["variants"][nm] = r; lists.append(d)
    best = max(runs, key=lambda n: res["variants"][n][MAIN].get("usd_stress", -1e9)); res["best"] = best
    b0 = res["variants"]["v1.8"][MAIN]; b1 = res["variants"][best][MAIN]
    res["verdict"] = dict(best=best, beats_profit=bool(b1["usd_stress"] > b0["usd_stress"]), beats_dd=bool(b1["max_dd"] < b0["max_dd"]),
                          ship=bool(b1["usd_stress"] > b0["usd_stress"] and b1["max_dd"] < b0["max_dd"]))
    print("VERDICT", res["verdict"], flush=True)
    null = []
    for sd in range(5):
        mu = sizes(t, runs[best], setups, shuffle_labels=sd)
        a = LA.account_fixed(t.assign(w=t.w * mu)[t.t_in >= "2016-01-01"].sort_values("t_in").reset_index(drop=True))
        null.append(round(float(LA.block(a[(a.skip == "") & (a.t_in >= "2017-01-01")]).get("usd_stress", 0)), 0))
    res["label_shuffle_usd_stress"] = dict(real=b1["usd_stress"], shuffled=null, share_shuffled_at_least_real=round(float(np.mean([x >= b1["usd_stress"] for x in null])), 2))
    print("SHUFFLE", res["label_shuffle_usd_stress"], flush=True)
    mu2 = sizes(t, runs[best], setups, row_seed=123)
    res["reproducible_size_share"] = round(float((np.abs(mu2 - mults[best]) < 1e-9).mean()), 4); print("REPRO", res["reproducible_size_share"], flush=True)
    (out / "brain-sizing-2026-12-22.json").write_text(json.dumps(res, indent=1, default=str))
    pd.concat(lists, ignore_index=True)[["variant", "t_in", "t_out", "name", "side", "entry", "stop", "r", "w", "lot", "usd"]].round(5).to_csv(out / "brain-sizing-account-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
