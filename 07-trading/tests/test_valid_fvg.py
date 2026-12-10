"""A467: valid-FVG rule on a hand-made bullish case and its mirror."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import valid_fvg as V  # noqa: E402


def _bull():
    n = 30; o = np.full(n, 10.0); h = np.full(n, 10.5); l = np.full(n, 9.5); c = np.full(n, 10.0)
    k = 23; o[k - 1], h[k - 1], l[k - 1], c[k - 1] = 10.4, 13.0, 10.3, 12.9     # gap candle breaks the 20-bar high
    o[k], h[k], l[k], c[k] = 12.9, 14.0, 11.0, 13.8                              # gap = [10.5, 11.0]
    o[k + 1], h[k + 1], l[k + 1], c[k + 1] = 13.8, 16.0, 13.0, 15.5              # move high 16
    o[k + 2], h[k + 2], l[k + 2], c[k + 2] = 15.0, 15.2, 10.8, 11.2              # touch, closes inside the gap
    return o, h, l, c, k


def test_bull_and_mirror():
    o, h, l, c, k = _bull()
    q, stop, tgt = V.setup(o, h, l, c, k, 1)
    assert q == k + 2 and abs(stop - 10.2) < 1e-9 and tgt == 16.0
    q2, stop2, tgt2 = V.setup(-o, -l, -h, -c, k, -1)
    assert q2 == q and abs(stop2 + 10.2) < 1e-9 and tgt2 == -16.0


def test_close_through_the_gap_is_invalid():
    o, h, l, c, k = _bull(); c[k + 2] = 10.3
    assert V.setup(o, h, l, c, k, 1) is None
