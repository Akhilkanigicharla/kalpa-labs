"""T0056-T0058 reel sniper entry: 1H sweep, 15M sweep confirmation, 5M fair value gap and the limit fill, on
hand-made bars (each step only looks at bars that have closed before it)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import reel_sniper as R  # noqa: E402

T0 = np.datetime64("2020-01-06T01:00")


def times(n, step):
    return T0 + np.arange(n) * np.timedelta64(step, "m")


def test_sweep_needs_close_back_inside():
    o = np.array([10.0, 10.0, 10.0]); h = np.array([11.0, 10.8, 10.9]); l = np.array([9.0, 8.5, 8.0]); c = np.array([10.0, 9.5, 8.2])
    ev = R.sweeps(times(3, 60), o, h, l, c)
    assert ev == [(1, 1, 8.5, 11.0)]                         # bar 2 goes lower but closes below bar 1's low: no sweep


def test_sweep_mirror_and_both_sides():
    o = np.zeros(2); h = np.array([11.0, 11.5]); l = np.array([9.0, 8.5]); c = np.array([10.0, 10.0])
    assert sorted(R.sweeps(times(2, 60), o, h, l, c)) == [(1, -1, 11.5, 9.0), (1, 1, 8.5, 11.0)]


def test_confirm_15m_and_cancel():
    t = times(4, 15); h = np.array([10.0, 9.9, 9.8, 10.2]); l = np.array([9.5, 9.4, 9.2, 9.1]); c = np.array([9.8, 9.45, 9.3, 9.5])
    assert R.confirm(t, h, l, c, t[0], t[-1] + 60, 1, 9.0, 12.0) == 3     # bar 3 dips under bar 2's low, closes above it
    assert R.confirm(t, h, l, c, t[0], t[-1] + 60, 1, 9.3, 12.0) is None  # bar 2 already broke the 1H sweep low
    assert R.confirm(t, h, l, c, t[0], t[-1] + 60, 1, 9.0, 9.95) is None  # target reached first: nothing left to take
    assert R.confirm(t, h, l, c, t[0], t[2], 1, 9.0, 12.0) is None        # outside the window


def test_gap_buy_and_sell():
    t = times(5, 5); h = np.array([10.0, 10.1, 10.6, 11.2, 11.3]); l = np.array([9.8, 9.9, 10.3, 10.9, 11.0])
    assert R.gap(t, h, l, t[0], t[-1] + 5, 1, 9.0, 12.0) == (2, 10.3, 10.0)   # high bar 0 (10.0) < low bar 2 (10.3)
    assert R.gap(t, h, l, t[1], t[-1] + 5, 1, 9.0, 12.0) == (3, 10.9, 10.1)   # gap must start inside the window
    assert R.gap(t, h, l, t[0], t[-1] + 5, 1, 10.05, 12.0) is None            # bar 0 trades under the sweep low first: cancelled
    m = lambda x: 20.0 - x  # noqa: E731
    assert R.gap(t, m(l), m(h), t[0], t[-1] + 5, -1, 11.0, 8.0) == (2, m(10.3), m(10.0))


def test_fill_stop_counts_first():
    mh = np.array([10.8, 10.6, 10.5]); ml = np.array([10.5, 10.25, 10.1])
    assert R.fill(None, mh, ml, 0, 3, 1, 10.3, 9.0, 12.0) == 1
    assert R.fill(None, mh, ml, 0, 3, 1, 10.3, 10.3, 12.0) is None             # minute 1 also trades under the stop side
    assert R.fill(None, mh, ml, 0, 3, 1, 10.0, 9.0, 10.7) is None              # target reached before any touch


def test_reel_numbers():
    # the reel's picture: buy at the gap top, stop just under the 1H sweep, target the previous 1H high, drawn as 1:4
    L, T, entry = 100.0, 110.0, 102.0; stop = L - R.PAD
    assert round((T - entry) / (entry - stop), 1) == 3.8
