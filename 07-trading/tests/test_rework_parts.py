"""A561: path inside a trade, whole-lot partial closes, break-even and add-on R."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import rework_parts as R  # noqa: E402


def _m(prices):
    idx = pd.date_range("2024-01-02 10:00", periods=len(prices), freq="1min"); p = np.asarray(prices, float)
    return pd.DataFrame(dict(open=p, high=p + 0.05, low=p - 0.05, close=p), index=idx)


def _t(m, side=1, entry=100.0, stop=99.0, r=2.0, n_out=None):
    return pd.DataFrame(dict(t_in=[m.index[0]], t_out=[m.index[n_out or -1]], entry=[entry], stop=[stop], side=[side], r=[r],
                             w=[1.0], name=["X"]))


def test_hit_then_back_to_entry():
    m = _m([100, 100.5, 101.1, 100.4, 99.9, 100.5]); t = _t(m)
    hit, th, back, tb = R.path_after(m, t, 1.0)
    assert hit[0] and th[0] == m.index[2] and back[0] and tb[0] == m.index[4]
    hit5, th5, _, _ = R.path_after(m, t, 0.5)
    assert th5[0] == m.index[1]


def test_no_lookahead_past_exit():
    m = _m([100, 100.2, 100.3, 101.5]); t = _t(m, n_out=2)                          # +1R only after the exit
    assert not R.path_after(m, t, 1.0)[0][0]


def test_part_share_whole_lots_only():
    assert np.allclose(R.part_share(np.array([0.01, 0.02, 0.03]), 0.5), [0.0, 0.5, 1 / 3])


def test_new_r_and_add():
    r = R.new_r(np.array([3.0, 3.0, -1.0]), np.array([True, True, False]), np.array([False, True, False]), np.array([1.0] * 3),
                k_r=1.0, share=0.5, be=True)
    assert np.allclose(r, [2.0, 0.5 - 0.1, -1.0])
    m = _m([100, 100.5, 101.1, 102]); t = _t(m, r=2.0)
    hit, th, back, tb = R.path_after(m, t, 1.0); a = R.add_rows(t, hit, th, back, tb)
    assert a.entry.iat[0] == 101.0 and a.stop.iat[0] == 100.0 and abs(a.r.iat[0] - 0.8) < 1e-9 and a.w.iat[0] == 0.5
