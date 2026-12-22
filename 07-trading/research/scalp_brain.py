"""A520: quick trades on every strategy, closed at +$2 or +$3, with the ML brain picking entries (22 Dec 2026, Akhil:
"ml brain to use all the strategy and take more trades in [lower] time frame if profit goes 2 or 3 close it").

Candidates: every entry of v1.8's setups (M5, M15, M30, H1, H4, H12) and the other bots' entry rules (Asian range,
London range, prior-day break, intraday momentum, Asia drift). Each entry is re-run minute by minute from the same entry
price and stop, but closed at a target of +$2 or +$3 of gold price (= $2 or $3 per 0.01 lot after the 0.20 spread
already paid at entry), at its stop, or at its own original exit, whichever comes first. Stop is checked before target
inside a minute. Double costs take another 0.20 off every trade.
Brain: the A518 ensemble (|R|-weighted logistic + LightGBM on 3 labels x 3 seeds + LightGBM return model, refitted
monthly on trades closed before the month minus 5 days), skipping a trade only when all three agree it loses.
Account: fixed $10K, 0.30% risk x setup weight at the stop, 2% open-risk cap, $150 day stop, at most 4 new trades an
hour and 3 open per side. Out of sample 2017 to Dec 2026 against v1.9.
Usage (from 07-trading): python3 research/scalp_brain.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import best_bots_ideas as BB  # noqa: E402
import brain_findings as BF  # noqa: E402
import brain_sizing as BS  # noqa: E402
import green_days as GD  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import meta_brain as MB  # noqa: E402
import new_families as N  # noqa: E402
import quant_ml_final as QF  # noqa: E402
import stack_hours_v17 as S  # noqa: E402

MAIN = BS.MAIN
TARGETS = (2.0, 3.0)


def rescalp(k, t, tp_usd):
    """Same entry and stop; exit at +tp_usd, the stop or the original exit."""
    ix_in = k.idx.get_indexer(pd.DatetimeIndex(t.t_in)); ix_out = k.idx.get_indexer(pd.DatetimeIndex(t.t_out))
    rows = []
    for j in range(len(t)):
        i, x = int(ix_in[j]), int(ix_out[j])
        if i < 0 or x <= i:
            continue
        s = int(t.side.iat[j]); en = float(t.entry.iat[j]); st = float(t.stop.iat[j])
        res = BB.sim(k, i, s, en, st, en + s * tp_usd, x)
        if not res:
            continue
        ex, jj, risk = res
        rows.append(dict(t_in=k.idx[i], t_out=k.idx[jj], side=s, entry=en, stop=st, r=(ex - en) * s / risk, name=t.name.iat[j], w=t.w.iat[j], setup=t.setup.iat[j]))
    print("RESCALP", tp_usd, "entries", len(t), "kept", len(rows), "not found", int((ix_in < 0).sum()), flush=True)
    return pd.DataFrame(rows)


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    ngs, nge = L.gates(m, events_csv=S.events_file(m), extended=True, spike=False)
    print("DATA", m.index.min(), m.index.max(), flush=True)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18 = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))[MB.COLS]
    k = BB.Mkt(m, closed)
    ideas = [x.assign(w=MB.NEW_W, setup=-2)[MB.COLS] for x in MB.idea_lists(k).values() if len(x)]
    allc = pd.concat([v18] + ideas, ignore_index=True); allc = allc[allc.t_in >= v18.t_in.min()].sort_values("t_in").reset_index(drop=True)
    base = QF.mtf_features(m, MB.extra_features(BF.features(m, v18), ngs, nge))
    oos_b = base.t_in.values >= np.datetime64(MB.FIRST_TEST)
    v19 = base[np.where(oos_b, QF.q1_wild(base), True) & (base.t_in.values >= np.datetime64("2016-01-01"))]
    lists = {"v1.9 (now on the demo)": v19}; res = {"periods": BS.PERIODS, "targets": TARGETS, "variants": {}, "raw": {}}
    cols = MB.NUM + QF.MTF
    for tp in TARGETS:
        sc = rescalp(k, allc, tp)
        t = QF.mtf_features(m, MB.extra_features(BF.features(m, sc), ngs, nge))
        oo = t[t.t_in >= MB.FIRST_TEST]
        res["raw"][f"${tp:.0f}"] = dict(trades=int(len(oo)), hit_target=round(float((oo.r * (oo.entry - oo.stop).abs() >= tp - 1e-6).mean()), 4),
                                        win_after_double_costs=round(float((oo.r_stress > 0).mean()), 4), avg_r_stress=round(float(oo.r_stress.mean()), 4),
                                        avg_usd_per_0p01_lot_double_costs=round(float((oo.r * (oo.entry - oo.stop).abs() - BB.STRESS).mean()), 3))
        print("RAW", tp, res["raw"][f"${tp:.0f}"], flush=True)
        ke = np.where(t.t_in.values >= np.datetime64(MB.FIRST_TEST), GD.ensemble_keep(t, cols), True)
        t16 = t.t_in.values >= np.datetime64("2016-01-01")
        lists[f"All strategies, close at +${tp:.0f}"] = MB.caps(t[t16])
        lists[f"All strategies, close at +${tp:.0f}, ML brain"] = MB.caps(t[t16 & ke])
    frames = []
    for nm, sel in lists.items():
        r, d = BS.account(nm, sel)
        for p, (x, y) in BS.PERIODS.items():
            r[p].update(GD.daily(d[(d.t_in >= x) & (d.t_in < y)]))
        print("DAILY", nm, {p: {q: r[p].get(q) for q in ("green_share", "worst_day")} for p in BS.PERIODS}, flush=True)
        res["variants"][nm] = r; frames.append(d)
    b0 = res["variants"]["v1.9 (now on the demo)"][MAIN]
    res["verdict"] = {n: dict(more_profit=bool(v[MAIN]["usd_stress"] > b0["usd_stress"]), smaller_drop=bool(v[MAIN]["max_dd"] < b0["max_dd"]),
                              more_trades=bool(v[MAIN]["trades"] > b0["trades"])) for n, v in res["variants"].items() if n != "v1.9 (now on the demo)"}
    print("VERDICT", res["verdict"], flush=True)
    (out / "scalp-brain-2026-12-22.json").write_text(json.dumps(res, indent=1, default=str))
    pd.concat(frames, ignore_index=True)[["variant", "t_in", "t_out", "name", "side", "entry", "stop", "r", "w", "lot", "usd"]].round(5).to_csv(out / "scalp-brain-account-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
