"""A379: cross-asset quantitative scalping test: signals, fills and the pass rule behave as pre-registered."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import quant_scalp_x as Q  # noqa: E402


def _g(zs, zg, zu):
    return pd.DataFrame(dict(z_xagusd=zs, z_xauusd=zg, z_usd=zu), dtype=float)


def test_silver_and_dollar_lead_signals_point_the_right_way():
    assert list(Q.signals(_g([2.5, -2.5, 2.5], [0, 0, 1.5], [0, 0, 0]), "S1")) == [1, -1, 0]     # gold already moved: skip
    assert list(Q.signals(_g([0, 0], [0, 0], [2.5, -2.5]), "S2")) == [-1, 1]                      # strong dollar = sell gold
    assert list(Q.signals(_g([1.6, 1.6], [0, 0], [-1.6, 0]), "S3")) == [1, 0]                     # both must agree
    assert list(Q.signals(_g([0, 0], [2.1, -2.1], [0, 0]), "S4")) == [1, -1]


def _minutes(day="2020-01-06", n=24 * 60):
    gts = (np.datetime64(day) + np.arange(n) * Q.MIN).astype("datetime64[ns]")
    return gts, np.arange(n, dtype=float)                     # price rises $1 a minute


def test_one_position_at_a_time_and_entry_is_the_next_minute_open():
    gts, gopen = _minutes()
    bars = np.array(["2020-01-06T00:00", "2020-01-06T00:10", "2020-01-06T00:20"], dtype="datetime64[ns]")
    t = Q.trade(np.array([1, 1, -1]), bars, gts, gopen, 15)
    assert len(t) == 2                                        # the 00:10 signal arrives while the first trade is open
    assert t.t.iloc[0] == pd.Timestamp("2020-01-06 00:05") and t.gross.iloc[0] == 15.0
    assert t.gross.iloc[1] == -15.0


def test_no_entries_in_the_daily_break_hours():
    gts, gopen = _minutes()
    bars = np.array(["2020-01-06T12:00", "2020-01-06T19:55", "2020-01-06T20:55", "2020-01-06T21:55"], dtype="datetime64[ns]")
    assert len(Q.trade(np.ones(4, dtype=int), bars, gts, gopen, 15)) == 2      # 20:00 and 12:05 entries only
    assert len(Q.trade(np.ones(4, dtype=int), bars, gts, gopen, 60)) == 1      # hour 20 is also closed for 60-minute holds


def test_pass_rule_needs_profit_after_cost_not_just_a_win_rate():
    good = dict(trades=900, net=0.12, net_h1=0.05, net_h2=0.2, net_2x=0.01, sharpe=0.7, win_rate=0.30)
    assert Q.passes(good)
    assert not Q.passes({**good, "net": 0.09}) and not Q.passes({**good, "net_h1": -0.01}) and not Q.passes({**good, "sharpe": 0.4})
    assert not Q.passes(dict(trades=900, net=-0.3, net_h1=-0.2, net_h2=-0.4, net_2x=-0.7, sharpe=-1.0, win_rate=0.60))
    assert Q.passes_w(dict(trades=400, r_h1=0.05, r_h2=0.09, r_2x=0.01)) and not Q.passes_w(dict(trades=400, r_h1=0.043, r_h2=0.088, r_2x=0.035))
