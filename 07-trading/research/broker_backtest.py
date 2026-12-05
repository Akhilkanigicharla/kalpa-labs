"""A388: the selected bot on the broker's own bars (MetaQuotes-Demo 5-minute, 2004-2026), frozen settings.

Rules: research/validation/broker-data-backtest-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/broker_backtest.py /tmp/mq_5m_all.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import live_gates as L  # noqa: E402

OUT = HERE.parent / "reports" / "broker-data-backtest-2026-12-05.json"
CSV = HERE / "validation" / "broker-data-trades-12h-2004-2026.csv"
TARGETS = (2.0, 1.0, 0.75)
PERIODS = {"2004-2008 (holdout)": ("2004-01-01", "2009-01-01"), "2009-2017": ("2009-01-01", "2018-01-01"), "2018-2026": ("2018-01-01", "2027-01-01"),
           "2009-2026": ("2009-01-01", "2027-01-01"), "all": ("2004-01-01", "2027-01-01")}
STRESS = dict(spread=0.40, cost=0.20)


def worst_drop(r: pd.Series) -> float:
    """Largest peak-to-valley fall of the running total, in R."""
    c = np.r_[0.0, np.cumsum(r.values)]
    return round(float((np.maximum.accumulate(c) - c).max()), 1) if len(r) else 0.0


def block(t: pd.DataFrame) -> dict:
    return dict(trades=int(len(t)), win=round(float((t.r > 0).mean()), 3) if len(t) else None, r=round(float(t.r.mean()), 3) if len(t) else None,
                total_r=round(float(t.r.sum()), 1), worst_drop_r=worst_drop(t.r))


def main(path):
    m = L.load(path); gs, ge = L.gates(m, extended=True); res = dict(data_from=str(m.index[0]), data_to=str(m.index[-1]), bars=int(len(m))); rows = []
    for rr in TARGETS:
        t = L.run(m, gs, ge, "fresh_v", "long", "12h", rr=rr, spread=L.SPREAD, cost=0.0).sort_values("t_in").reset_index(drop=True)
        s = L.run(m, gs, ge, "fresh_v", "long", "12h", rr=rr, **STRESS)
        v = {k: block(t[(t.t_in >= a) & (t.t_in < b)]) for k, (a, b) in PERIODS.items()}
        v["stress"] = {k: (round(float(s.r[(s.t_in >= a) & (s.t_in < b)].mean()), 3) if ((s.t_in >= a) & (s.t_in < b)).any() else None) for k, (a, b) in PERIODS.items()}
        g = t.groupby(t.t_in.dt.year).r
        v["by_year"] = {int(y): [int(n), round(float(w), 2), round(float(x), 1)] for y, n, w, x in zip(g.size().index, g.size(), g.apply(lambda z: (z > 0).mean()), g.sum())}
        v["years_positive"] = f"{sum(1 for x in v['by_year'].values() if x[2] > 0)} of {len(v['by_year'])}"
        res[f"{rr}R"] = v
        print(rr, {k: v[k] for k in PERIODS}, "| stress", v["stress"], "| years +", v["years_positive"], flush=True)
        x = t.copy(); x.insert(0, "setting", f"{rr}R"); x["r"] = x.r.round(2); rows.append(x[["setting", "side", "t_in", "entry", "stop", "target", "t_out", "exit", "r", "usd_001"]].set_axis(
            ["setting", "side", "opened_server", "entry", "stop", "target", "closed_server", "exit", "r", "usd_per_001_lot"], axis=1))
    pd.concat(rows).to_csv(CSV, index=False); OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
