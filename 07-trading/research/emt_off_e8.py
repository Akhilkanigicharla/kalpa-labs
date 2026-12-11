"""A482: should the demo bot (v1.4 on E8 rules, $10K) keep EMT 5m? Also: would more risk or full-weight small-chart trades help?

Rules (written before the run, 11 Dec 2026): same trade lists, weights and E8 Pro simulator as research/production_e8_v12.py
(143 monthly $10K starts 2012-2023, 3-year horizon, closed results, ungated because the ML preds file is not here).
Variants: A = current preset; B = EMT off; C = small-chart members at full weight (all trades at 0.30%); D = B + C;
B at 0.25% and 0.40% risk. Each at +$0, +$0.20 and +$0.40 extra cost per ounce. A variant is better only if it loses fewer
accounts AND pays at least as much at +$0.20 (the realistic cost), and is not worse at +$0.40.
Usage (from 07-trading): python3 research/emt_off_e8.py. Research only, not investment advice.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import production_e8_v12 as E  # noqa: E402

OUT = HERE.parent / "reports" / "emt-off-e8-2026-12-11.json"
KEYS = ("starts", "passed", "lost", "mean_paid", "challenge_fail")


def run(t: pd.DataFrame, risk: float, extra: float) -> dict:
    E.RISK = risk
    r = E.e8(t if extra == 0 else E.with_cost(t, extra))
    return {k: r[k] for k in KEYS}


def main() -> int:
    t, gated = E.v12()
    no = t[t.strategy != "EMT 5m"]
    V = {"A current": (t, 0.30), "B EMT off": (no, 0.30), "C small charts full weight": (t.assign(w=1.0), 0.30),
         "D EMT off + full weight": (no.assign(w=1.0), 0.30), "B EMT off, 0.25%": (no, 0.25), "B EMT off, 0.40%": (no, 0.40)}
    res = {name: {f"+{x:.2f}": run(tt, rk, x) for x in (0.0, 0.20, 0.40)} for name, (tt, rk) in V.items()}
    last2 = {n: dict(trades=int(len(y)), r_per_trade=round(float(y.r.mean()), 3), weighted_r=round(float((y.r * y.w).sum()), 1))
             for n, x in (("A current", t), ("B EMT off", no)) for y in [x[x.t_in >= x.t_in.max() - pd.Timedelta(days=730)]]}
    emt = t[t.strategy == "EMT 5m"]
    out = dict(gated=gated, emt=dict(trades=int(len(emt)), r_per_trade=round(float(emt.r.mean()), 3)), e8=res, last_2_years=last2)
    OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
