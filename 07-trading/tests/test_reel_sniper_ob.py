"""T0062-T0064 reel sniper with a 5M order block: the block is the last opposite bar before a bar that closes through
it; the block only counts from the 15M confirmation on; the stop and target levels cancel it first."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import reel_sniper_ob as B  # noqa: E402

T0 = np.datetime64("2020-01-06T01:00")
t = T0 + np.arange(5) * np.timedelta64(5, "m")
# bar 0 up, bar 1 down (10.4 -> 10.0, high 10.5, low 9.9), bar 2 closes at 10.7 above bar 1's high: block = bar 1
o = np.array([10.0, 10.4, 10.1, 10.7, 10.9]); c = np.array([10.4, 10.0, 10.7, 10.9, 11.0])
h = np.array([10.45, 10.5, 10.8, 11.0, 11.1]); l = np.array([9.95, 9.9, 10.05, 10.6, 10.8])


def test_buy_block_is_last_down_bar_closed_through():
    assert B.order_block(t, o, h, l, c, t[0], t[-1] + 5, 1, 9.0, 12.0) == (2, 10.5, 9.9)


def test_block_must_start_after_confirmation_bar():
    assert B.order_block(t, o, h, l, c, t[2], t[-1] + 5, 1, 9.0, 12.0) is None


def test_cancel_on_sweep_low_or_target():
    assert B.order_block(t, o, h, l, c, t[0], t[-1] + 5, 1, 9.92, 12.0) is None   # bar 0 trades under L first
    assert B.order_block(t, o, h, l, c, t[0], t[-1] + 5, 1, 9.0, 10.5) is None    # bar 1 reaches the target first


def test_sell_mirror():
    m = lambda x: 20.0 - x  # noqa: E731
    assert B.order_block(t, m(o), m(l), m(h), m(c), t[0], t[-1] + 5, -1, 11.0, 8.0) == (2, m(10.5), m(9.9))


def test_reel_numbers():
    # the reel's picture: entry at the block top, stop just under the block, target the 1H high, drawn as 1:4
    top, bottom, T = 102.0, 101.0, 106.5; stop = bottom - 0.10
    assert round((T - top) / (top - stop), 1) == 4.1
