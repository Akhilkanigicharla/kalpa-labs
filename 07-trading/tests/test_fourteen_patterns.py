"""A494: the 14-pattern detector. Hand-built shapes are found, sells mirror buys exactly, nothing looks ahead."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import fourteen_patterns as F  # noqa: E402


def _bars(closes, wick=0.3):
    c = np.asarray(closes, float); o = np.r_[c[0], c[:-1]]
    return o, np.maximum(o, c) + wick, np.minimum(o, c) - wick, c


def _walk(n=3000, seed=3):
    r = np.random.default_rng(seed); c = 1000 + np.cumsum(r.normal(0, 2.0, n)); o = np.r_[c[0], c[:-1]] + r.normal(0, 0.3, n)
    return o, np.maximum(o, c) + np.abs(r.normal(0, 1.0, n)), np.minimum(o, c) - np.abs(r.normal(0, 1.0, n)), c


def test_candle_shapes_need_a_fall_first():
    base = list(np.linspace(1100, 1040, 45))                            # steady fall, 1.36 a bar
    o, h, l, c = _bars(base + [1039.5]); o[-1], c[-1], h[-1], l[-1] = 1039.0, 1039.5, 1039.6, 1034.0      # hammer: long lower wick
    got = [g for g in F.detect(o, h, l, c) if g[1] == len(c) - 1]; assert [g[0] for g in got] == ["hammer"] and abs(got[0][2] - (1034.0 - F.PAD)) < 1e-9
    o2, h2, l2, c2 = _bars(list(np.linspace(1000, 1060, 45)) + [1060.5]); o2[-1], c2[-1], h2[-1], l2[-1] = 1060.0, 1060.5, 1060.6, 1055.0
    assert not [g for g in F.detect(o2, h2, l2, c2) if g[0] == "hammer"]                               # same candle after a rise: not counted
    o, h, l, c = _bars(base + [1038.0, 1041.5]); o[-1] = 1037.9                                        # red bar, then a green body that covers it
    assert "engulf" in [g[0] for g in F.detect(o, h, l, c) if g[1] == len(c) - 1]
    o, h, l, c = _bars(base + [1036.0, 1035.8, 1039.5]); o[-2] = 1035.9                                # big red, tiny bar at its low end, green past the middle
    assert "star" in [g[0] for g in F.detect(o, h, l, c) if g[1] == len(c) - 1]


def test_double_bottom_triggers_only_on_the_close_above_the_middle_high():
    path = list(np.linspace(1100, 1060, 30)) + list(np.linspace(1058, 1040, 8)) + list(np.linspace(1042, 1056, 8)) + list(np.linspace(1054, 1040.4, 8)) + list(np.linspace(1042, 1054, 7))
    o, h, l, c = _bars(path); assert not [g for g in F.detect(o, h, l, c) if g[0] == "double"]         # no close above the high yet
    o, h, l, c = _bars(path + [1057.5, 1058.0]); got = [g for g in F.detect(o, h, l, c) if g[0] == "double"]
    assert len(got) == 1 and got[0][1] == len(path) and got[0][2] < 1040.4 and got[0][3] > 1065        # stop under the lows, target = height above the trigger
    o, h, l, c = _bars(path[:-7] + list(np.linspace(1039, 1030, 7)) + [1057.5])                         # lows broken first: cancelled
    assert not [g for g in F.detect(o, h, l, c) if g[0] == "double"]


def test_sells_are_the_exact_mirror_of_buys():
    o, h, l, c = _walk(); b = pd.DataFrame(dict(open=o, high=h, low=l, close=c)); f = pd.DataFrame(dict(open=2000 - o, high=2000 - l, low=2000 - h, close=2000 - c))
    A, B = F.all_signals(b), F.all_signals(f)
    for key, buy, sell in (("hammer", "620 Hammer", "627 Shooting star"), ("engulf", "621 Bullish engulfing", "628 Bearish engulfing"),
                           ("hs", "623 Inverse head and shoulders", "629 Head and shoulders"), ("flag", "625 Bull flag", "633 Bear flag"), ("star", "626 Morning star", "632 Evening star")):
        assert len(A[buy]) > 0, buy
        assert [(k, round(2000 - s, 6), None if np.isnan(t) else round(2000 - t, 6)) for k, _, s, t in A[buy]] == [(k, round(s, 6), None if np.isnan(t) else round(t, 6)) for k, _, s, t in B[sell]], key
    assert set(A) == set(F.BUY.values()) | set(F.SELL.values()) and len(A) == 14
    assert all(side == 1 and stop < c[k] for k, side, stop, _ in A["622 Double bottom"]) and all(side == -1 and stop > c[k] for k, side, stop, _ in A["630 Triple top"])


def test_nothing_looks_ahead():
    o, h, l, c = _walk(1500, 7); full = F.detect(o, h, l, c); assert len(full) > 50 and {g[0] for g in full} >= {"hammer", "engulf", "double", "flag"}
    for cut in (400, 777, 1200):
        part = F.detect(o[:cut], h[:cut], l[:cut], c[:cut])
        assert part == [g for g in full if g[1] < cut], cut                                             # cutting the future off changes no earlier signal
    for name, k, stop, tgt in full:
        assert stop < c[k] and (np.isnan(tgt) or tgt > c[k] + 0.25 * (c[k] - stop)), (name, k)


def test_signals_map_to_the_next_hour_open():
    idx = pd.date_range("2024-01-01", periods=6000, freq="1min"); m = pd.DataFrame(dict(open=1.0, high=1.0, low=1.0, close=1.0), index=idx)
    b = m.resample("1h").agg(dict(open="first", high="max", low="min", close="last"))
    s = F.to_sig(m, b, [(2, 1, 0.5, np.nan), (5, -1, 1.5, 0.7), (99, 1, 0.5, np.nan)])
    assert list(s.ei) == [180, 360] and list(s.side) == [1, -1] and s.xi.iat[0] == 180 + 1440 - 1 and s.tgt_r.iat[0] == 2.0 and np.isnan(s.tgt_r.iat[1]) and s.tgt_px.iat[1] == 0.7


def test_report_and_verdict_are_recorded():
    import json
    root = Path(__file__).resolve().parents[1]; r = json.loads((root / "reports" / "fourteen-patterns-2026-12-18.json").read_text())
    assert len(r) == 14 and [k for k, v in r.items() if v["passed"]] == ["625 Bull flag"]
    money = json.loads((root / "reports" / "fourteen-patterns-money-2026-12-18.json").read_text()); assert len(money) == 5 and not any(x["passed"] for x in money)
    doc = (root / "research" / "validation" / "fourteen-patterns-2026-12-18.md").read_text(); assert "**Nothing is added to the bot.**" in doc and "Trial count 633" in doc
