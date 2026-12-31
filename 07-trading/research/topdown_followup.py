"""A552b follow-up (23 Dec 2026), chosen AFTER the first A552 run's tables (so it is held to a stricter rule).

The first run's split of v1.9's out-of-sample trades showed two top-down pieces with a clear gap:
  - trades against the 4H EMA50 averaged -0.074 R after double costs (2,088 trades) vs +0.108 R with it;
  - trades with less than 1 H1 ATR of room to the next untaken liquidity averaged -0.054 R (2,378) vs +0.108 R.
Because these were picked after looking, they are tested only as walk-forward switches: each quarter, the filter is
turned on for the next quarter only if, on earlier v1.9 trades (closed before the quarter minus a 5-day embargo), the
trades it would drop numbered at least 100 and averaged below 0 R after double costs.
  e1 v1.9 + 4H EMA50 switch; e2 v1.9 + liquidity-room switch; e3 both.
Stricter win rule (fixed before this run): more profit at double costs than v1.9 over 2017 to Dec 2026, worst drop not
bigger, better in ALL 3 blocks, and at most 2 of 20 random skips of the same size reach its profit.
Usage (from 07-trading): python3 research/topdown_followup.py /tmp/oanda_m1.parquet [out_dir]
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
import green_days as GD  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import meta_brain as MB  # noqa: E402
import new_families as N  # noqa: E402
import quant_ml_final as QF  # noqa: E402
import stack_hours_v17 as S  # noqa: E402
import topdown_brain as TB  # noqa: E402
import topdown_features as TF  # noqa: E402

BASE = "a  v1.9 (on the demo now)"


def wf_switch(t, base_keep, bad, min_n=100):
    """keep[]: drop 'bad' trades in a quarter only if earlier kept bad trades (>= min_n) averaged < 0 R after double costs."""
    keep = np.ones(len(t), bool); r = t.r_stress.values; log = {}
    for qs, tr, te in QF.quarters(t):
        tr = tr[base_keep[tr] & bad[tr]]
        on = bool(len(tr) >= min_n and r[tr].mean() < 0)
        log[str(qs.date())] = dict(on=on, n=int(len(tr)), avg_r=round(float(r[tr].mean()), 4) if len(tr) else None)
        if on:
            keep[te] = ~bad[te]
    return keep, log


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    ngs, nge = L.gates(m, events_csv=S.events_file(m), extended=True, spike=False)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18 = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))[MB.COLS]
    t = TF.topdown_features(m, MB.extra_features(BF.features(m, v18), ngs, nge))
    oos = t.t_in.values >= np.datetime64(MB.FIRST_TEST); t16 = t.t_in.values >= np.datetime64("2016-01-01")
    k1 = np.where(oos, QF.q1_wild(t), True)
    bad_ema = t.td_h4_ema.values < 0; bad_room = t.td_liq_room.values < 1.0
    ke1, log1 = wf_switch(t, k1, bad_ema); ke2, log2 = wf_switch(t, k1, bad_room); ke3, log3 = wf_switch(t, k1, bad_ema | bad_room)
    ke1, ke2, ke3 = (np.where(oos, k, True) for k in (ke1, ke2, ke3))
    lists = {BASE: t[k1 & t16], "e1 v1.9 + 4H EMA50 switch (walk-forward)": t[k1 & ke1 & t16],
             "e2 v1.9 + liquidity-room switch (walk-forward)": t[k1 & ke2 & t16],
             "e3 v1.9 + both switches (walk-forward)": t[k1 & ke3 & t16]}
    res = {"periods": BS.PERIODS, "switch_log": {"e1": log1, "e2": log2, "e3": log3}, "variants": {}}
    # does each split hold in every block? (v1.9's own out-of-sample trades)
    split = {}
    for nm, bad in (("against 4H EMA50", bad_ema), ("liquidity room < 1 H1 ATR", bad_room)):
        split[nm] = {}
        for p in TB.BLOCKS:
            x, y = BS.PERIODS[p]; sel = k1 & oos & (t.t_in.values >= np.datetime64(x)) & (t.t_in.values < np.datetime64(y))
            split[nm][p] = dict(bad_trades=int((sel & bad).sum()), bad_avg_r=round(float(t.r_stress.values[sel & bad].mean()), 4),
                                rest_avg_r=round(float(t.r_stress.values[sel & ~bad].mean()), 4))
    res["split_by_block"] = split; print("SPLIT", json.dumps(split), flush=True)
    frames = []
    for nm, sel in lists.items():
        r, d = BS.account(nm, sel)
        for p, (x, y) in BS.PERIODS.items():
            r[p].update(GD.daily(d[(d.t_in >= x) & (d.t_in < y)]))
        res["variants"][nm] = r; frames.append(d)
    base = lists[BASE]; ob = np.flatnonzero(base.t_in.values >= np.datetime64(MB.FIRST_TEST)); rng = np.random.default_rng(23); b0 = res["variants"][BASE]
    rule = {}
    for nm in [n for n in lists if n != BASE]:
        v = res["variants"][nm]; nskip = len(base) - len(lists[nm]); real = v[BS.MAIN]["usd_stress"]; rs = []
        for _ in range(20):
            k = np.ones(len(base), bool)
            if nskip > 0:
                k[rng.choice(ob, nskip, replace=False)] = False
            rs.append(TB.oos_usd(base[k]))
        blocks = sum(1 for p in TB.BLOCKS if v[p].get("usd_stress", -1e9) > b0[p].get("usd_stress", -1e9))
        rule[nm] = dict(more_profit=bool(real > b0[BS.MAIN]["usd_stress"]), drop_not_bigger=bool(v[BS.MAIN]["max_dd"] <= b0[BS.MAIN]["max_dd"]),
                        blocks_better=blocks, skipped=int(nskip), random_skips=rs, random_at_least_real=int(sum(x >= real for x in rs)))
        rule[nm]["wins"] = bool(rule[nm]["more_profit"] and rule[nm]["drop_not_bigger"] and blocks == 3 and rule[nm]["random_at_least_real"] <= 2)
        print("RULE", nm, rule[nm], flush=True)
    res["win_rule"] = rule; res["verdict"] = dict(winners=[n for n in rule if rule[n]["wins"]], keep_v19=not any(rule[n]["wins"] for n in rule))
    print("VERDICT", res["verdict"], flush=True)
    (out / "topdown-followup-2026-12-23.json").write_text(json.dumps(res, indent=1, default=str))
    pd.concat(frames, ignore_index=True)[["variant", "t_in", "t_out", "name", "side", "entry", "stop", "r", "w", "lot", "usd"]].to_csv(
        out / "topdown-followup-account-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
