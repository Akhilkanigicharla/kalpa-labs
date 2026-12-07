"""A444: does order flow help the ML judge the lower-timeframe trades (where the A442 gate works)? Trial 595.

Rules: research/validation/order-flow-gate-2026-12-07.md section 0 (committed before results, 2e4ad23).
Needs /tmp/of_m1.parquet (A436 cache) and the stitched M1 file.
Usage (from 07-trading): python3 research/order_flow_gate.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import all_tf_firms as A  # noqa: E402
import order_flow as O  # noqa: E402

OUT = HERE.parent / "reports" / "order-flow-gate-2026-12-07.json"


def lower_trades(of: pd.DataFrame) -> pd.DataFrame:
    t = pd.read_csv(A.V / "all-timeframes-brain-trades-2009-2026.csv", parse_dates=["t_in", "t_out"])
    t = t[t.strategy.isin(A.LOWER) & (t.t_in >= O.START) & (t.t_in <= of.index.max())]
    return t.sort_values("t_in").reset_index(drop=True)


def main(m1):
    import live_gates as L
    import ml_brain_v2 as V2
    import ml_meta as M
    of = pd.read_parquet(O.CACHE); t = lower_trades(of)
    F = M.features(L.load(m1), t, M.news_server()); X0 = F[M.FEATS_A].copy(); X1 = pd.concat([X0, O.at_entry(of, t.t_in.values, F.side.values)], axis=1)
    for X in (X0, X1):
        for c in M.CATS:
            X[c] = X[c].astype("category")
    y = (t.r.values > 0).astype(int); ti, to = t.t_in.values, t.t_out.values; mem = t.strategy.values; M.MIN_TRAIN = 250
    p0, _ = V2.walk_forward(X0, y, ti, to, "ensemble"); p1, _ = V2.walk_forward(X1, y, ti, to, "ensemble")
    a0, a1 = V2.within(y, p0, mem), V2.within(y, p1, mem); print("auc", a0, a1, flush=True)
    ctrl = [V2.within(y, V2.walk_forward(X1, y, ti, to, "ensemble", 1000 * s)[0], mem) for s in range(1, 6)]
    res = dict(trades=int(len(t)), first_test_year=int(pd.DatetimeIndex(ti[~np.isnan(p1)]).year.min()), auc_without=a0, auc_with=a1,
               gain=round(a1 - a0, 4), controls=ctrl, passed=bool(a1 - a0 >= 0.02 and a1 > max(ctrl)))
    OUT.write_text(json.dumps(res, indent=1, default=float)); print(res); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
