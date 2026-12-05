"""A400: the fresh_v long 12h trade list (A388) replayed on E8 Pro $10K challenges at three risk sizes.

Rules: research/validation/e8-pass-12h-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/e8_12h.py
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import e8_account as E  # noqa: E402

TRADES = HERE / "validation" / "broker-data-trades-12h-2004-2026.csv"
OUT = HERE.parent / "reports" / "e8-pass-12h-2026-12-05.json"
CSV = HERE / "validation" / "e8-pass-12h-challenges-2005-2025.csv"
SETTINGS, RISKS, FIRST, LAST, NO_LIMIT, IDLE = ("2.0R", "1.0R"), (0.30, 0.50, 1.00), "2005-01-01", "2025-06-30", 36500, 60


def run(t: pd.DataFrame, risk: float, max_days: float, idle: float = 0) -> pd.DataFrame:
    sec = lambda s: s.values.astype("datetime64[s]").astype("int64")
    t_in, t_out = sec(t.opened_server), sec(t.closed_server); dist = (t.entry - t.stop).abs().values; usd = t.usd_per_001_lot.values
    return pd.DataFrame([dict(start=str(s.date()), **E.replay(t_in, t_out, dist, usd, int(s.timestamp()), risk, max_days, idle))
                         for s in E.starts(pd.DatetimeIndex(t.opened_server), FIRST, LAST)])


def main():
    a = pd.read_csv(TRADES, parse_dates=["opened_server", "closed_server"]); res = {}; rows = []
    for setting in SETTINGS:
        t = a[a.setting == setting].sort_values("opened_server").reset_index(drop=True)
        for risk in RISKS:
            name = f"{setting} target, {risk:.2f}% risk"; year = run(t, risk, E.MAX_DAYS); free = run(t, risk, NO_LIMIT)
            idle = run(t, risk, NO_LIMIT, IDLE); ti = E.tally(idle); ti["idle"] = int((idle.outcome == "idle").sum())      # added after the run: E8's 60-day rule
            res[name] = dict(trades_in_list=int(len(t)), twelve_months=E.tally(year), no_limit=E.tally(free), gate=E.gate(E.tally(free)), with_60_day_rule=ti)
            rows.append(idle.assign(run=name)); print(name, "60-day rule:", ti, flush=True)
    pd.concat(rows, ignore_index=True)[["run", "start", "outcome", "days", "balance", "trades"]].to_csv(CSV, index=False)
    OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
