"""A453: the Initial Balance is 16:30-17:30 server (9:30-10:30 New York) and the fade takes only the first touch."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import initial_balance as IB  # noqa: E402


def _day():
    i = pd.date_range("2020-01-02 16:30:00", "2020-01-02 18:59:00", freq="1min")
    px = np.full(len(i), 100.0); px[:60] = np.linspace(95, 105, 60)        # IB 95..105
    m = pd.DataFrame(dict(open=px, high=px, low=px, close=px), index=i)
    k = i.get_loc(pd.Timestamp("2020-01-02 17:40:00"))                     # first touch at the IB high, rejected
    m.iloc[k, m.columns.get_loc("open")] = 104.0; m.iloc[k, m.columns.get_loc("high")] = 106.0
    m.iloc[k + 4, m.columns.get_loc("close")] = 103.0
    return m


def test_ib_window_and_first_touch_fade():
    m = _day(); hi, lo, f = next(IB.days(m))
    assert (hi, lo) == (105.0, 95.0)
    s = IB.fade(m, np.full(len(m), len(m) - 1))
    assert len(s) == 1 and s.side.iat[0] == -1 and s.tgt_px.iat[0] == 100.0 and abs(s.stop_px.iat[0] - 106.1) < 1e-9
