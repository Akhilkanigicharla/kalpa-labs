"""T0046-T0048 reel OTE: sweep -> CHoCH detection, FVG confluence, 0.618 touch and the stop / target maths, on
hand-made bars (no look-ahead: pivots only from the bar after confirmation)."""
import sys
import types
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import reel_ote as O  # noqa: E402

T0 = pd.Timestamp("2020-01-06 01:00")


def bars(closes, wick=0.2, freq="15min"):
    c = np.array(closes, float); o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + wick; l = np.minimum(o, c) - wick
    return pd.DataFrame(dict(open=o, high=h, low=l, close=c), index=pd.date_range(T0, periods=len(c), freq=freq))


# down to a swing low (100), bounce to a swing high (106), down again, sweep under 100 and close back above it,
# then rally and close above 106 (CHoCH)
PATH = [110, 108, 106, 104, 102, 100, 101.5, 103, 104.5, 106, 105, 104, 103, 102, 101,
        100.5, 101, 102.5, 104, 105.5, 107, 108, 107.5, 107]


def swept(b):
    """Make bar 15 sweep the swing low at bar 5: low 99.0, close 100.5."""
    b = b.copy(); b.iloc[15, b.columns.get_loc("low")] = 99.0
    return b


def test_choch_after_sweep():
    b = swept(bars(PATH))
    ev = O.chochs(b)
    assert len(ev) == 1
    i, s, L, H = ev[0]
    assert s == 1 and L == 99.0 and b.close.iat[i] > 106.2 and b.close.iat[i - 1] <= 106.2
    assert H == b.high.iloc[15:i + 1].max()


def test_no_sweep_no_signal_and_cancel():
    assert O.chochs(bars(PATH)) == []                                   # never trades under the swing low
    assert O.chochs(swept(bars(PATH)), arm=3) == []                     # CHoCH 5 bars after the sweep: timed out
    b = swept(bars(PATH)); b.iloc[17, b.columns.get_loc("low")] = 98.0  # swept low broken: cancelled, and that bar
    assert [e[2] for e in O.chochs(b)] == [98.0]                         # is itself a deeper sweep, so L moves to 98


def test_bearish_mirror():
    b = swept(bars(PATH)); m = b.copy()
    m["open"], m["close"] = 200 - b.open, 200 - b.close; m["high"], m["low"] = 200 - b.low, 200 - b.high
    ev = O.chochs(m)
    assert len(ev) == 1 and ev[0][1] == -1 and ev[0][2] == 101.0


def test_fvg_filter():
    b = swept(bars(PATH)); i, s, L, H = O.chochs(b)[0]; lvl = H - O.ENT * (H - L)
    has = O._fvg_ok(b.high.values, b.low.values, 15, i, 1, lvl)
    assert len(O.chochs(b, fvg=True)) == int(has)
    assert O._fvg_ok(np.array([1.0, 5, 6, 9]), np.array([0.0, 2, 3, 8]), 0, 3, 1, 2.0)     # gap 1 -> 3 holds 2
    assert not O._fvg_ok(np.array([1.0, 5, 6, 9]), np.array([0.0, 2, 3, 8]), 0, 3, 1, 4.0)


def test_touch_uses_running_high():
    mh = np.array([108.0, 110.0, 109.0, 106.0]); ml = np.array([107.0, 108.0, 105.0, 103.0])
    j, H = O.touch(mh, ml, 100.0, 107.0, 1)                              # level from H 110: 110 - 0.618 * 10 = 103.82
    assert (j, H) == (3, 110.0)
    j, H = O.touch(200 - ml, 200 - mh, 100.0, 93.0, -1)
    assert (j, H) == (3, 90.0)


def test_signal_stop_target_match_the_reel():
    # the reel's own numbers: leg 46.600 -> 47.301, entry 0.618 = 46.868, stop 46.560 (pad 0.057), target 47.667 (1.52)
    L, H = 46.600, 47.301; leg = H - L
    assert round(H - O.ENT * leg, 3) == 46.868
    assert abs((L - O.PAD * leg) - 46.560) < 0.005 and abs((L + O.EXT * leg) - 47.667) < 0.02
    entry, stop, tgt = H - O.ENT * leg, L - O.PAD * leg, L + O.EXT * leg
    assert 2.4 < (tgt - entry) / (entry - stop) < 2.7                    # the reel's 2.6R


def test_signals_on_minutes():
    fake = types.ModuleType("new_families")
    fake.AGG = {"open": "first", "high": "max", "low": "min", "close": "last"}
    fake._sig = lambda ei, side, xi, stop_px=np.nan, tgt_px=np.nan: pd.DataFrame(dict(ei=ei, side=side, stop_px=stop_px, tgt_px=tgt_px, xi=xi))
    sys.modules["new_families"] = fake
    try:
        b = swept(bars(PATH))
        m = b.resample("1min").ffill()                                   # flat minutes inside each 15-min bar
        m = pd.concat([m, pd.DataFrame(dict(open=103.0, high=103.2, low=102.0, close=102.5),
                                       index=pd.date_range(m.index[-1] + pd.Timedelta(minutes=1), periods=3000, freq="1min"))])
        sig = O.signals(m)
        assert len(sig) == 1 and sig.side.iat[0] == 1
        i, _, L, _ = O.chochs(b)[0]
        assert m.index[sig.ei.iat[0]] > b.index[i] + pd.Timedelta(minutes=15)                # after the CHoCH bar closes
        assert sig.stop_px.iat[0] < L < sig.tgt_px.iat[0] and sig.xi.iat[0] > sig.ei.iat[0]
    finally:
        del sys.modules["new_families"]
