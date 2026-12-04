"""A377: noise-area momentum rules on index CFDs: fills at the next minute's open, flat at the close, no look-ahead."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import index_noise as N  # noqa: E402


def _flat_day(px=100.0):
    return np.full(N.N_MIN, px), np.full(N.N_MIN, px)


def test_breakout_fills_at_next_open_and_is_closed_at_the_last_bar():
    o, c = _flat_day()
    c[29:] = 102.0; o[30:] = 101.5                      # the 10:00 check closes above the upper line
    c[-1] = 103.0
    up, lo = np.full(N.N_MIN, 101.0), np.full(N.N_MIN, 99.0)
    t = N.day_trades(o, c, up, lo, N.checks(30), 0.0, 0.0)
    assert len(t) == 1
    side, em, en, xm, ex, r = t[0]
    assert (side, em, en, xm, ex) == (1, 30, 101.5, N.N_MIN - 1, 103.0)
    assert abs(r - (103.0 / 101.5 - 1)) < 1e-12


def test_long_is_closed_back_inside_and_reversed_below_the_lower_line_and_cost_is_charged():
    o, c = _flat_day()
    c[29:59] = 102.0; o[30:60] = 102.0                  # long at 10:00
    c[59:] = 98.0; o[60:] = 98.0                        # 10:30 check below the lower line: close and go short
    up, lo = np.full(N.N_MIN, 101.0), np.full(N.N_MIN, 99.0)
    t = N.day_trades(o, c, up, lo, N.checks(30), 0.5, 2e-4)
    assert [x[0] for x in t] == [1, -1] and t[0][3] == 60 and t[1][1] == 60
    assert abs(t[0][5] - ((98.0 / 102.0 - 1) - 0.5 / 102.0)) < 1e-12     # 0.5 points beats 2 bp of 102


def test_nothing_happens_between_checks_and_inside_the_noise_area():
    o, c = _flat_day()
    c[10:20] = 105.0                                    # a spike that is over before the first check
    up, lo = np.full(N.N_MIN, 101.0), np.full(N.N_MIN, 99.0)
    assert N.day_trades(o, c, up, lo, N.checks(30), 0.0, 0.0) == []


def test_noise_area_uses_only_earlier_sessions():
    rng = np.random.default_rng(0)
    days = pd.bdate_range("2020-01-01", periods=30)
    C = 100 + np.cumsum(rng.normal(0, 0.05, (30, N.N_MIN)), axis=1); O = np.c_[np.full(30, 100.0), C[:, :-1]]
    a = N.run(days, O, C, "spxusd")
    C2, O2 = C.copy(), O.copy()
    C2[-1] += 5.0; O2[-1, 1:] += 5.0                    # change only the last session
    b = N.run(days, O2, C2, "spxusd")
    last = days[-1]
    pd.testing.assert_frame_equal(a[a.day < last].reset_index(drop=True), b[b.day < last].reset_index(drop=True))
