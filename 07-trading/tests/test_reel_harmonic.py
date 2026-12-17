"""T0045 harmonic patterns as an agree filter: ratio classifier, zigzag and the event time (no look-ahead) on hand-made
H1 bars."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import reel_harmonic as H  # noqa: E402

T0 = pd.Timestamp("2020-01-06 00:00")
# Gartley: XA 10, AB 0.618 XA, BC 0.618 AB, AD 0.786 XA (CD / BC = 1.44)
GARTLEY = (100.0, 110.0, 103.82, 107.64, 102.14)


def path_bars(points, legs=6, tail=5, atr=1.0):
    """H1 bars walking straight between the points (6 bars a leg), each bar 0.1 wide, then a tail away from the last."""
    pts = list(points) + [points[-1] + np.sign(points[-2] - points[-1]) * 2.0]
    c = np.concatenate([np.linspace(a, z, legs + 1)[:-1] for a, z in zip(pts[:-2], pts[1:-1])] + [np.linspace(pts[-2], pts[-1], tail + 1)])
    c = np.r_[np.full(4, pts[0] + np.sign(pts[1] - pts[0]) * 0.5), c]                   # flat lead-in so X is a pivot
    b = pd.DataFrame(dict(open=c, high=c + 0.05, low=c - 0.05, close=c), index=pd.date_range(T0, periods=len(c), freq="1h"))
    b["atr"] = atr
    return b


def test_classify_ratios():
    assert H.classify(*GARTLEY) == "Gartley"
    assert H.classify(*[200 - p for p in GARTLEY]) == "Gartley"                        # bearish mirror
    assert H.classify(100, 110, 105.5, 108.5, 101.0) == "Bat"                           # b .45, c .667, d1 2.5, d2 .9
    assert H.classify(100, 110, 104.0, 107.0, 93.8) is None                             # AD 1.62 XA but CD / BC 4.4
    assert H.classify(100, 110, 103.82, 107.64, 104.0) is None                          # D too shallow (AD .6 XA)
    assert H.classify(100, 110, 103.82, 109.9, 102.14) is None                          # C retraces .98 of AB


def test_butterfly_and_crab():
    assert H.classify(100, 110, 102.14, 107.0, 97.0) == "Butterfly"                     # b .786, c .618, d1 2.06, d2 1.3
    assert H.classify(100, 110, 104.0, 109.1, 93.82) == "Crab"                          # b .6, c .85, d1 3.0, d2 1.618


def test_zigzag_alternates_and_keeps_extremes():
    b = path_bars(GARTLEY)
    z = H.zigzag(b.high.values, b.low.values)
    kinds = [k for _, k in z]
    assert all(x != y for x, y in zip(kinds, kinds[1:]))
    lows = [round(b.low.values[j] + 0.05, 2) for j, k in z if k == -1]
    assert 102.14 in lows and 103.82 in lows


def test_event_at_confirmed_d_only():
    b = path_bars(GARTLEY)
    ev = H.harmonic_events(b)
    assert len(ev["Gartley"]) == 1 and len(ev["any harmonic"]) == 1 and ev["Gartley"].s.iloc[0] == 1
    jd = 4 + 4 * 6                                                                       # D: lead-in + four legs
    assert ev["Gartley"].t.iloc[0] == b.index[jd + H.K] + pd.Timedelta(hours=1)          # close of bar D + 3, not before
    bear = path_bars([200 - p for p in GARTLEY])
    assert list(H.harmonic_events(bear)["any harmonic"].s) == [-1]


def test_small_or_wide_patterns_are_skipped():
    assert len(H.harmonic_events(path_bars(GARTLEY, atr=6.0))["any harmonic"]) == 0     # XA 10 < 2 ATR
    assert len(H.harmonic_events(path_bars(GARTLEY, legs=40))["any harmonic"]) == 0     # X to D 160 bars > 120


def test_run_judges_on_the_24h_window():
    b = path_bars(GARTLEY); ev_t = H.harmonic_events(b)["Gartley"].t.iloc[0]
    t = pd.DataFrame(dict(t_in=[ev_t + pd.Timedelta(hours=2), ev_t + pd.Timedelta(hours=30), ev_t - pd.Timedelta(hours=1)],
                          side=["buy"] * 3, entry=[100.0] * 3, stop=[99.0] * 3, r=[1.0, -1.0, 0.5]))
    t["s"] = 1; t["setup"] = "x"
    res = H.run(b, t)
    assert res["Gartley"]["B1 within 24h"]["kept"]["trades"] == 1                       # only the trade 2 h after
    assert res["judged"] == res["any harmonic"]["verdict"] == "not enough trades"
