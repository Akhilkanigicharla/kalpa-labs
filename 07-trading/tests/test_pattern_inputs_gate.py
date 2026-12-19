"""A495: pattern-count inputs of the ML gate: counted only from bars closed at or before entry, split with/against the trade."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import pattern_inputs_gate as G  # noqa: E402

T = lambda s: np.datetime64(s, "ns")


def test_counts_use_the_six_hours_before_entry_and_flip_with_the_side():
    pt = {(1, "candle"): np.array([T("2024-01-02T10:00"), T("2024-01-02T12:00")]), (-1, "candle"): np.array([T("2024-01-02T11:00")]),
          (1, "chart"): np.array([], dtype="datetime64[ns]"), (-1, "chart"): np.array([T("2024-01-02T04:00"), T("2024-01-02T12:00:01")])}
    t = pd.to_datetime(["2024-01-02 12:00:00", "2024-01-02 12:00:00", "2024-01-02 09:59:00", "2024-01-02 16:00:00"])
    r = G.pattern_inputs(pt, t.values, np.array([1, -1, 1, 1]))
    assert list(r.columns) == G.PAT_F
    assert r.iloc[0].tolist() == [2.0, 1.0, 0.0, 0.0]                    # buy at 12:00: both buy candles count (closed at or before entry), the 12:00:01 chart does not
    assert r.iloc[1].tolist() == [1.0, 2.0, 0.0, 0.0]                    # the same moment as a sell: with and against swap
    assert r.iloc[2].tolist() == [0.0, 0.0, 0.0, 1.0]                    # 09:59: nothing closed yet except the 04:00 sell chart (inside 6 h)
    assert r.iloc[3].tolist() == [1.0, 1.0, 0.0, 1.0]                    # 16:00: 10:00 fell out (exactly 6 h old), 12:00:01 is in


def test_pattern_times_are_bar_close_times_and_cover_both_sides():
    r = np.random.default_rng(3); n = 1500; c = 1000 + np.cumsum(r.normal(0, 2.0, n)); o = np.r_[c[0], c[:-1]] + r.normal(0, 0.3, n)
    b = pd.DataFrame(dict(open=o, high=np.maximum(o, c) + np.abs(r.normal(0, 1, n)), low=np.minimum(o, c) - np.abs(r.normal(0, 1, n)), close=c),
                     index=pd.date_range("2024-01-01", periods=n, freq="1h"))
    pt = G.pattern_times(b); assert set(pt) == {(1, "candle"), (1, "chart"), (-1, "candle"), (-1, "chart")} and all(len(v) > 5 for v in pt.values())
    assert all((np.diff(v.astype("int64")) >= 0).all() for v in pt.values()) and pt[(1, "candle")].min() > b.index[30].to_datetime64()
    cut = G.pattern_times(b.iloc[:900]); end = b.index[899].to_datetime64() + np.timedelta64(1, "h")
    for k in pt:
        assert list(cut[k]) == [x for x in pt[k] if x <= end], k         # cutting the future changes no earlier time


def test_result_is_recorded_and_nothing_was_ported():
    import json
    root = Path(__file__).resolve().parents[1]; r = json.loads((root / "reports" / "pattern-inputs-gate-2026-12-18.json").read_text())
    assert not r["m1_pass"] and not r["m2_pass"] and r["trades_scored"] > 5000 and len(r["controls"]) == 5 and r["gain"] < 0.02
    assert "not ported until Akhil decides" in (root / "research" / "validation" / "pattern-inputs-gate-2026-12-18.md").read_text()
    assert "pat_with_candle" not in (root / "ea" / "phase5" / "EA_XAUUSD" / "Execution" / "CMlGate.mqh").read_text()
