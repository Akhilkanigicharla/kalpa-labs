"""A562: costs, swap and Monte Carlo pieces of the final gold bot check."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import final_parts as F  # noqa: E402


def _d():
    t_in = pd.to_datetime(["2024-01-02 10:00", "2024-01-02 22:00", "2024-01-04 09:00"])
    return pd.DataFrame(dict(t_in=t_in, t_out=t_in + pd.to_timedelta([2, 26, 50], unit="h"), usd=[30.0, -20.0, 50.0], lot=[0.02, 0.01, 0.03]))


def test_money_costs_and_swap():
    d = _d()
    assert np.allclose(F.money(d, extra=0.0), d.usd)
    assert np.allclose(F.money(d), d.usd - 0.20 * d.lot * 100)                      # double costs = one extra $0.20
    assert np.allclose(F.money(d, extra=0.0, swap=50.0), d.usd - 50.0 * np.array([0, 2, 2]) * d.lot)
    ds = d.assign(side=[1, -1, 1])                                                   # broker swap differs by side
    assert np.allclose(F.money(ds, extra=0.0, swap_long=12.6, swap_short=4.6), d.usd - np.array([0, 2 * 4.6, 2 * 12.6]) * d.lot)


def test_stats_and_monte_carlo():
    d = _d(); s = F.stats(d, F.money(d))
    assert s["trades"] == 3 and s["max_dd"] >= 0 and 0 <= s["green_days"] <= 1
    days = pd.bdate_range("2020-01-01", periods=600)
    big = pd.DataFrame(dict(t_in=days, t_out=days + pd.Timedelta("2h"), usd=np.where(np.arange(600) % 3 == 0, -30.0, 25.0), lot=0.01))
    mc = F.monte_carlo(big, big.usd, sims=200)
    assert mc["year_profit_p5"] <= mc["year_profit_p50"] <= mc["year_profit_p95"] and 0 <= mc["chance_losing_year"] <= 1
