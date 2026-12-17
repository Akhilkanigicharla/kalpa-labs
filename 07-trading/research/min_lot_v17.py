"""A499: the $10K min-lot skip, replayed (18 Dec 2026).

On $10K at 0.30% risk x weight, a setup whose stop is wide needs less than 0.01 lot, the smallest MT5 allows. The EA
then takes 0.01 lot only if that risks at most 1.5x the trade's budget (Lot(), A44x); otherwise it skips. On 17 Dec a
Williams buy needed $46 at 0.01 lot against a $29 budget and was skipped. Akhil asked to make it take trades.

Options replayed on the v1.7 setup (lower trend setups 2 per setup, any hour), 2016 to today, everything else equal
($150 day loss stop, 2% open-risk cap, 0.10 lot cap, ML lists as research/stack_hours_v17):
  1.5x budget (now) | 2x | 3x | always take 0.01 lot (the 2% open-risk cap and the day stop still apply)
Usage (from 07-trading): python3 research/min_lot_v17.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import all_tf_v16 as A  # noqa: E402
import live_gates as L  # noqa: E402
import new_families as N  # noqa: E402
import quick_exits_v15 as Q  # noqa: E402
import stack_hours_v17 as S  # noqa: E402

FACTORS = {"1.5x budget (now)": 1.5, "2x budget": 2.0, "3x budget": 3.0, "always 0.01 lot": 1e9}


def make_lots(factor):
    def lots(risk_px: float, budget: float) -> float:
        lot = np.floor(budget / ((risk_px + Q.SPREAD) * 100.0) * 100.0) / 100.0
        lot = min(lot, 0.10)
        return lot if lot >= 0.01 else (0.01 if (risk_px + Q.SPREAD) <= factor * budget else 0.0)
    return lots


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    base = Q.v15_entries(m); upper = base[~base.name.isin(Q.LOWER)]
    low = S.lower_list(m, closed, S.lower_signals(m), 2, 23); low = low[low.t_in.dt.year >= Q.FIRST]
    t = pd.concat([upper, low[upper.columns.intersection(low.columns)]], ignore_index=True).sort_values("t_in").reset_index(drop=True)
    res = {}
    for name, f in FACTORS.items():
        A.lots = make_lots(f)
        a = A.account(t, None, False, False); r = A.score(a)
        taken = a[a.skip == ""]
        r["min_lot_trades"] = int((taken.lot == 0.01).sum())
        r["years"] = {int(y): round(float(g.usd.sum()), 0) for y, g in a.groupby(a.t_in.dt.year)}
        r["last_12m"] = round(float(a[a.t_in >= a.t_in.max() - pd.Timedelta(days=365)].usd.sum()), 0)
        res[name] = r
        print("ROW", name, [r[k] for k in ("trades", "per_day", "days_with_trade", "win", "usd", "max_dd", "worst_day")], "SKIPS", r["skipped"],
              "MINLOT_TAKEN", r["min_lot_trades"], "LAST12M", r["last_12m"], flush=True)
        print("YEARS", name, r["years"])
    (out / "min-lot-v17-2026-12-18.json").write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
