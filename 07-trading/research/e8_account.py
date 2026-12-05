"""A399: a trade list replayed on an E8 Pro $10K challenge account, from the first trading day of every month.

Rules: research/validation/production-e8-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/e8_account.py <all-trades csv from research/brain_win67.py>
Research only, not investment advice."""
from __future__ import annotations

import heapq
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "reports" / "production-e8-2026-12-05.json"
CSV = HERE / "validation" / "production-e8-challenges-2013-2026.csv"
SIZE, RISK_PCT, SPREAD, MAX_LOTS = 10_000.0, 0.30, 0.20, 10           # 10 x 0.01 = the EA's lot cap (inp_MixMaxLot default 0.10)
EA_DAY_LOSS, EA_DAY_PROFIT_PCT = 150.0, 2.0                    # preset: inp_DailyLossLimit, inp_DailyProfitCapPct
FIRM_DAY_LOSS_PCT, FLOOR, TARGET, MAX_DAYS = 2.5, 9_200.0, 10_800.0, 365
FIRST, LAST = "2013-01-01", "2026-06-30"


def lots(balance: float, dist: float, risk_pct: float = RISK_PCT) -> int:
    """Number of 0.01 lots the EA sends (CMixEngine::Lot): budget / (stop + spread) rounded down, capped at MAX_LOTS;
    one 0.01 lot when that is zero and it risks no more than 1.5 x the budget; else 0 (skipped)."""
    budget = balance * risk_pct / 100.0; eff = dist + SPREAD
    n = int(math.floor(budget / eff + 1e-9))
    return min(n, MAX_LOTS) if n > 0 else (1 if eff <= 1.5 * budget else 0)


def replay(t_in, t_out, dist, usd_001, start, risk_pct: float = RISK_PCT, max_days: float = MAX_DAYS, idle_days: float = 0, weight=None, cushion: bool = False) -> dict:
    """One challenge. Times are int64 seconds; trades sorted by t_in. Closed results only (floating loss is not modelled)."""
    bal = SIZE; day = -1; day_open = bal; day_closed = 0.0; open_ = []; taken = 0; end = start + int(max_days * 86400); last_close = start
    i = int(np.searchsorted(t_in, start)); n = len(t_in)

    def settle(until):
        nonlocal bal, day, day_open, day_closed, last_close
        while open_ and open_[0][0] <= until:
            when, pnl = heapq.heappop(open_)
            if idle_days and when - last_close > idle_days * 86400:      # E8: at least one closed trade every 60 days
                return "idle", last_close + int(idle_days * 86400)
            last_close = when
            if when // 86400 != day:
                day = when // 86400; day_open = bal; day_closed = 0.0
            bal += pnl; day_closed += pnl
            if bal <= FLOOR or day_closed <= -FIRM_DAY_LOSS_PCT / 100.0 * day_open:
                return "fail", when
            if bal >= TARGET:
                return "pass", when
        return None

    while True:
        nxt = t_in[i] if i < n else end + 1
        hit = settle(min(nxt, end))
        if hit:
            return dict(outcome=hit[0], days=round((hit[1] - start) / 86400, 1), balance=round(bal, 2), trades=taken)
        if nxt > end:
            return dict(outcome="open", days=float(max_days), balance=round(bal, 2), trades=taken)
        if nxt // 86400 != day:
            day = nxt // 86400; day_open = bal; day_closed = 0.0
        if -EA_DAY_LOSS < day_closed < EA_DAY_PROFIT_PCT / 100.0 * day_open:
            r_ = risk_pct if weight is None else risk_pct * weight[i]                          # A414: a strategy may trade at a fraction of the risk
            if cushion:                                                                        # A421: risk shrinks with the room left above the loss limit
                r_ *= min(1.0, max(0.0, (bal - FLOOR) / (SIZE - FLOOR)))
            k = lots(bal, dist[i], r_)
            if k:
                heapq.heappush(open_, (int(t_out[i]), k * float(usd_001[i]))); taken += 1
        i += 1


def starts(t_in_idx: pd.DatetimeIndex, first: str = FIRST, last: str = LAST) -> list:
    """First trade day of every month from first to last."""
    d = pd.Series(t_in_idx.normalize().unique()); d = d[(d >= first) & (d <= last)]
    return list(d.groupby(d.dt.to_period("M")).min())


def tally(rows: pd.DataFrame) -> dict:
    c = rows.outcome.value_counts()
    return dict(starts=int(len(rows)), passed=int(c.get("pass", 0)), failed=int(c.get("fail", 0)), still_open=int(c.get("open", 0)),
                median_days_to_fail=float(rows.days[rows.outcome == "fail"].median()) if c.get("fail", 0) else None,
                median_days_to_pass=float(rows.days[rows.outcome == "pass"].median()) if c.get("pass", 0) else None,
                median_trades=float(rows.trades.median()))


def gate(t: dict) -> bool:
    """The replay part of the real-order gate: at least half pass, fewer than a quarter fail."""
    return t["passed"] >= 0.5 * t["starts"] and t["failed"] < 0.25 * t["starts"]


def main(path):
    t = pd.read_csv(path, parse_dates=["t_in", "t_out"]).sort_values("t_in").reset_index(drop=True)
    sec = lambda s: (s.values.astype("datetime64[s]").astype("int64"))
    t_in, t_out = sec(t.t_in), sec(t.t_out); dist = (t.entry - t.stop).abs().values; usd = t.usd_001.values
    rows = pd.DataFrame([dict(start=str(s.date()), **replay(t_in, t_out, dist, usd, int(s.timestamp()))) for s in starts(pd.DatetimeIndex(t.t_in))])
    rows.to_csv(CSV, index=False); half = len(rows) // 2
    res = dict(trades_in_list=int(len(t)), all=tally(rows), first_half=tally(rows.iloc[:half]), second_half=tally(rows.iloc[half:]))
    res["replay_gate"] = gate(res["all"])
    print(json.dumps(res, indent=1)); OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
