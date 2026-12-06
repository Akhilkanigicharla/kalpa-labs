"""A433: Williams and Unger signals use only the open and the previous day; bailout exit is the first profitable open."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import world_cup as W  # noqa: E402


def _m(days):
    """days: list of per-day minute paths (open..); each day 60 minutes from 01:00."""
    rows = []
    for k, path in enumerate(days):
        t0 = pd.Timestamp("2020-01-06") + pd.Timedelta(days=k) + pd.Timedelta("01:00:00")
        for i, p in enumerate(path):
            rows.append((t0 + pd.Timedelta(minutes=i), p, p + 0.05, p - 0.05, p))
    return pd.DataFrame(rows, columns=["t", "open", "high", "low", "close"]).set_index("t")


def test_first_cross_side_and_tie():
    h = np.array([1.0, 2.0, 5.0]); l = np.array([0.5, 0.4, 0.3])
    assert W.first_cross(h, l, 0, 3, 4.0, 0.2) == (2, 1) and W.first_cross(h, l, 0, 3, 9.0, 0.45) == (1, -1) and W.first_cross(h, l, 0, 3, 4.0, 0.3)[1] == 0


def test_williams_trigger_entry_and_bailout():
    d0 = list(np.linspace(100, 110, 60))                          # previous day: range about 10.1
    d1 = [111.0] * 10 + [117.0] * 50                               # open 111; trigger 111 + 0.5 x 10.1 = 116.05 -> crossed at minute 10
    d2 = [116.5] * 60; d3 = [118.0] * 60                           # day 2 opens below the entry (117.2), day 3 above -> bailout at day 3's open
    m = _m([d0, d1, d2, d3]); s = W.williams(m)
    assert len(s) == 1 and s.side[0] == 1 and s.ei[0] == 60 + 11 and s.xi[0] == 180 and abs(s.stop_dist[0] - 0.5 * (110.05 - 99.95)) < 1e-9


def test_unger_exits_at_2345_or_the_last_minute_and_needs_yesterdays_extreme():
    m = _m([list(np.linspace(100, 105, 60)), [104.0] * 20 + [106.0] * 40]); s = W.unger(m)
    assert len(s) == 1 and s.side[0] == 1 and s.ei[0] == 60 + 21 and s.xi[0] == len(m) - 1
