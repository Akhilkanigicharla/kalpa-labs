"""A389: debug audit: do the EA's own sizing and Friday rules let it take the trades the backtest took?

Reads the A388 trade list (broker data, 2R setting). Usage (from 07-trading): python3 research/debug_checks.py
Research only, not investment advice."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
CSV = HERE / "validation" / "broker-data-trades-12h-2004-2026.csv"
EQUITY, GAP_PCT, SPREAD = 10_000.0, 3.75, 0.20


def size_cap(risk_pct: float, equity: float = EQUITY) -> float:
    """Widest stop (USD at 0.01 lot) the EA's Lot() still accepts: 0.01 lot may risk up to 1.5 x the budget."""
    return 1.5 * equity * risk_pct / 100.0


def friday_closes(price: float, budget_pct: float, lot: float = 0.01, equity: float = EQUITY) -> bool:
    """WeekendRiskCut gap check for one position: gap % x price x lot x 100 oz against the weekend budget."""
    return GAP_PCT / 100.0 * price * lot * 100.0 > equity * budget_pct / 100.0


def crosses_weekend(a: pd.Timestamp, b: pd.Timestamp) -> bool:
    days = pd.date_range(a.normalize(), b.normalize(), freq="D")
    return any(a < d + pd.Timedelta("22h") < b for d in days if d.dayofweek == 4)


def table(csv=CSV) -> pd.DataFrame:
    t = pd.read_csv(csv, parse_dates=["opened_server", "closed_server"]); t = t[t.setting == "2.0R"].copy()
    t["stop_usd"] = (t.entry - t.stop).abs() + SPREAD; t["year"] = t.opened_server.dt.year
    t["weekend"] = [crosses_weekend(a, b) for a, b in zip(t.opened_server, t.closed_server)]
    g = t.groupby("year")
    return pd.DataFrame(dict(trades=g.size(), median_stop=g.stop_usd.median().round(1), widest_stop=g.stop_usd.max().round(1),
                             skipped_at_045=g.stop_usd.apply(lambda x: (x > size_cap(0.45)).mean()).round(2),
                             skipped_at_080=g.stop_usd.apply(lambda x: (x > size_cap(0.80)).mean()).round(2),
                             held_over_weekend=g.weekend.mean().round(2),
                             friday_closed_at_15=g.apply(lambda x: (x.weekend & x.entry.map(lambda p: friday_closes(p, 1.5))).mean()).round(2),
                             friday_closed_at_25=g.apply(lambda x: (x.weekend & x.entry.map(lambda p: friday_closes(p, 2.5))).mean()).round(2)))


if __name__ == "__main__":
    pd.set_option("display.width", 200); print(table().loc[2019:].to_string()); sys.exit(0)
