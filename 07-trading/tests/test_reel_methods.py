"""A437: time-at-price profile and the CRT setup detector."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import reel_methods as R  # noqa: E402


def test_profile_poc_and_value_area():
    closes = np.array([100.2] * 5 + [101.5] * 20 + [102.1] * 10 + [103.9] * 5 + [99.4] * 2)
    poc, val, vah = R.profile(closes)
    assert poc == 101.5 and val == 101.0 and vah == 103.0            # 20 + 10 = 35 of 42 minutes = 83% >= 70%


def _m(path_by_minute):
    idx = pd.date_range("2024-03-04 01:00", periods=len(path_by_minute), freq="1min")
    p = np.array(path_by_minute, float); return pd.DataFrame(dict(open=p, high=p + 0.05, low=p - 0.05, close=p), index=idx)


def test_crt_bullish_sweep_close_inside_then_mss():
    c1 = list(np.linspace(100, 104, 15))                              # C1: low 99.95, high 104.05
    c2 = [103, 101, 99, 98.5, 99.5, 100.5, 101, 101.5, 101.2, 101, 100.8, 100.6, 100.5, 100.4, 100.3]   # sweeps below, closes 100.3 inside
    c3 = [100.5, 101.0, 101.7, 102.0] + [102.0] * 11                  # 101.7 closes above the swing high since the sweep (101.55)
    m = _m(c1 + c2 + c3 + [102.0] * 30); s = R.crt(m)
    assert len(s) == 1 and s.side[0] == 1 and s.ei[0] == 30 + 3 and abs(s.stop_px[0] - (98.45 - 0.2)) < 1e-9 and abs(s.tgt_px[0] - 104.05) < 1e-9


def test_day_cut_is_2345_or_the_last_minute():
    m = _m([100.0] * 30); assert (R.day_cut(m) == 29).all()
