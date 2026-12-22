"""A507: the trade simulator behind the best-bots ideas replay (stop before target, breakeven/trail, false-break exit,
no look-ahead in the Asian range)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import best_bots_ideas as B  # noqa: E402


def arrays(o, h, l, c):
    o, h, l, c = (np.asarray(x, float) for x in (o, h, l, c))
    return o, h, l, c, np.arange(len(o), dtype=np.int64)


def test_stop_checked_before_target_in_same_minute():
    o, h, l, c, mins = arrays([100, 100], [110, 110], [90, 90], [100, 100])
    ex, j = B._sim(o, h, l, c, mins, 0, 1, 100.2, 95.0, 105.0, 1, np.nan, np.nan, np.nan, 0.2)
    assert ex == 95.0 and j == 0


def test_breakeven_then_trail_locks_profit():
    # long from 100.2, risk 5: price runs to +2R (110.2) then falls back hard
    o = [100, 104, 108, 110, 109, 103]; h = [101, 106, 110.2, 110.2, 109, 103]; l = [99.9, 103.9, 107.9, 108.0, 102, 100]
    o, h, l, c, mins = arrays(o, h, l, o)
    ex, j = B._sim(o, h, l, c, mins, 0, 1, 100.2, 95.2, np.nan, 5, 1.0, 1.5, np.nan, 0.2)
    assert abs(ex - (100.2 + 0.5 * 5.0)) < 1e-9 and j == 4          # trail 1.5R under the +2R peak = +0.5R


def test_false_break_exit_on_m5_close_back_inside():
    n = 12; o = np.full(n, 101.0); h = o + 0.3; l = o - 0.3; c = o.copy()
    c[4] = 99.5                                                       # minute 4 closes an M5 bar back below the 100 level
    mins = np.arange(n, dtype=np.int64)
    ex, j = B._sim(o, h, l, c, mins, 0, 1, 101.2, 90.0, np.nan, n - 1, np.nan, np.nan, 100.0, 0.2)
    assert j == 5 and ex == o[5]


def test_asian_range_entry_after_range_and_one_per_day():
    idx = pd.date_range("2020-01-06", "2020-02-28 23:59", freq="1min"); idx = idx[idx.dayofweek < 5]
    rng = np.random.default_rng(0); p = 1500 + np.cumsum(rng.normal(0, 0.3, len(idx)))
    m = pd.DataFrame(dict(open=p, high=p + 0.2, low=p - 0.2, close=p), index=idx)
    k = B.Mkt(m, np.zeros(len(m), bool))
    t = B.range_breakout(k, "Asian range", 60, 600, 600, 780, 1320)
    assert len(t) > 0
    assert (t.t_in.dt.hour * 60 + t.t_in.dt.minute >= 600).all()     # never before the range has finished
    assert t.t_in.dt.normalize().is_unique                             # one trade a day
    assert ((t.entry - t.stop) * t.side > 0).all()
