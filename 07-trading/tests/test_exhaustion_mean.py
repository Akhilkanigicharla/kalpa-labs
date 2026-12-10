"""A460: EMT exhaustion-candle rule."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import exhaustion_mean as E  # noqa: E402


def test_short_setup_needs_stretch_new_high_and_upper_wick():
    f = pd.DataFrame(dict(open=[100.0, 100], high=[106.0, 106], low=[99.5, 99.5], close=[101.0, 105.5], mins=[120, 120],
                          vwap=[90.0, 90], atr=[2.0, 2], ups=[7, 7], dns=[1, 1], hh=[106.0, 106], ll=[95.0, 95]))
    assert list(E.setups(f)) == [-1, 0]          # second bar: no upper wick
    f.loc[0, "vwap"] = 99.0; assert E.setups(f)[0] == 0   # not stretched from VWAP
