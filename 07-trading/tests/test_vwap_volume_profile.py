"""A445/A446: POC and session VWAP band helpers."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import volume_profile as VP  # noqa: E402
import vwap_wave as VW  # noqa: E402


def test_poc_is_the_heaviest_half_dollar_bin():
    c = np.array([100.1, 100.2, 100.3, 101.7, 101.8]); assert VP.poc(c, np.ones(5)) == 100.25
    assert VP.poc(c, np.array([1, 1, 1, 5, 5])) == 101.75


def test_session_vwap_resets_each_day_and_bands_are_symmetric():
    i = pd.to_datetime(["2020-01-02 01:00:00", "2020-01-02 01:01:00", "2020-01-03 01:00:00"])
    m = pd.DataFrame(dict(open=[10.0, 12, 50], high=[10.0, 12, 50], low=[10.0, 12, 50], close=[10.0, 12, 50]), index=i)
    b = VW.bands(m, np.ones(3))
    assert list(b.vwap.round(6)) == [10.0, 11.0, 50.0]
    assert abs((b.up - b.vwap).iloc[1] - 2.0) < 1e-9 and abs((b.vwap - b.dn).iloc[1] - 2.0) < 1e-9
