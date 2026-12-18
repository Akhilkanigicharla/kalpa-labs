"""T0056-T0058: E8 attempt rules and trade walking of research/reel_vwap_drift.py on tiny synthetic data."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import reel_vwap_drift as V  # noqa: E402


def test_attempt_pass_fail_daily():
    usd_r = 1.0  # 1% risk = $100 per R
    assert V.attempt([[2.0]] * 4, usd_r) == ("pass", 4)          # +$800 = 8%
    assert V.attempt([[-1.0, -1.0, -1.0]], usd_r) == ("fail", 1)  # -$300 in a day > 2.5%
    assert V.attempt([[0.1]], usd_r) == ("open", 1)


def _day(prices, side_sig_at=5):
    idx = pd.date_range("2024-03-05 09:30", periods=len(prices), freq="min", tz=V.TZ)
    m = pd.DataFrame(dict(open=prices, high=prices, low=prices, close=prices), index=idx)
    m["day"] = m.index.normalize(); m["sm"] = m.index.hour * 60 + m.index.minute - 570
    return m


def test_long_hits_target_and_stop_is_checked_first():
    p = np.full(390, 2000.0); p[62:] = 2000 * (1 + V.TP_L) + 0.5
    m = _day(p)
    b = pd.DataFrame(dict(day=[m.day.iloc[0]], sig=[1], close_sm=[61]))
    t = V.trades(m, b)
    assert len(t) == 1 and t.R.iloc[0] > 0.4
    p2 = np.full(390, 2000.0); p2[62:] = 2000 * (1 - V.STOP) - 1
    t2 = V.trades(_day(p2), b)
    assert t2.R.iloc[0] < -1.0  # stop plus spread


def test_no_entry_before_1030_or_after_1530():
    m = _day(np.full(390, 2000.0))
    b = pd.DataFrame(dict(day=[m.day.iloc[0]] * 2, sig=[1, -1], close_sm=[30, 370]))
    assert V.trades(m, b).empty
