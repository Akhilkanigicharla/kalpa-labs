"""A363 tests: book-idea strategies use closed bars only, enter at the next bar's open, check the stop before the
target, and the size overlay never raises risk."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import book_ideas as B  # noqa: E402


@pytest.fixture(scope="module")
def h1():
    rng = np.random.default_rng(3)
    idx = pd.date_range("2023-01-02", periods=24 * 900, freq="h")
    idx = idx[idx.dayofweek < 5]
    c = 1800 * np.exp(np.cumsum(rng.normal(0.00005, 0.003, len(idx))))
    o = np.r_[c[0], c[:-1]] * (1 + rng.normal(0, 0.0005, len(idx)))
    hi = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.0015, len(idx))))
    lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.0015, len(idx))))
    return pd.DataFrame(dict(open=o, high=hi, low=lo, close=c), index=idx)


KEYS = ["B1", "B2", "B3", "B4", "B5"]


def _arr(x):
    return [np.asarray(v, float) for v in x]


def test_stop_before_target_same_bar():
    o, h, l, c = _arr(([100, 100, 100], [100, 106, 100], [100, 97, 100], [100, 100, 100]))
    t = B.simulate(o, h, l, c, 1, 1, 98.0, 0.0, target=105.0)
    assert t["r"] == pytest.approx(-1.0) and t["exit_i"] == 1


def test_gap_through_stop_fills_at_open_and_time_exit_at_open():
    o, h, l, c = _arr(([100, 100, 95, 99], [100, 101, 96, 100], [100, 99.5, 94, 98], [100, 100, 95, 99]))
    t = B.simulate(o, h, l, c, 1, 1, 98.0, 0.0)
    assert t["exit_i"] == 2 and t["r"] == pytest.approx(-2.5)          # filled at the gap open 95, not at 98
    o2, h2, l2, c2 = _arr(([100, 100, 101, 103], [100, 101, 102, 104], [100, 99.5, 100, 102], [100, 101, 102, 103]))
    t = B.simulate(o2, h2, l2, c2, 1, 1, 98.0, 0.0, exit_i=3)
    assert t["exit_i"] == 3 and t["r"] == pytest.approx(1.5)


def test_trail_takes_effect_from_its_bar_only():
    o, h, l, c = _arr(([100, 100, 104, 104], [100, 105, 105, 105], [100, 99, 102.5, 102], [100, 104, 104, 104]))
    t = B.simulate(o, h, l, c, 1, 1, 98.0, 0.0, trail=(np.array([2]), np.array([103.0])))
    assert t["exit_i"] == 2 and t["r"] == pytest.approx(1.5)            # stop 103 hit on bar 2, not on bar 1


@pytest.mark.parametrize("key", KEYS)
def test_no_look_ahead_truncation(h1, key):
    full = B.build(key, h1, "utc", 0.4)
    cut = int(len(h1) * 0.85)
    part = B.build(key, h1.iloc[:cut], "utc", 0.4)
    done = full[full.entry_i.values + full.hold.values < cut - 30]
    assert len(done) > 0
    m = done.merge(part, on=["t_in", "side"], how="left", suffixes=("", "_p"))
    assert m.r_p.notna().all()
    assert np.allclose(m.r.values, m.r_p.values)


@pytest.mark.parametrize("key", KEYS)
def test_entry_bar_hlc_does_not_create_the_signal(h1, key):
    full = B.build(key, h1, "utc", 0.4)
    assert len(full) > 0
    ei = int(full.entry_i.iloc[0]); x = h1.copy()
    x.iloc[ei, x.columns.get_loc("close")] *= 1.02                      # change only what is unknown at the open
    x.iloc[ei, x.columns.get_loc("high")] = max(x.high.iloc[ei], x.close.iloc[ei])
    y = B.build(key, x, "utc", 0.4)
    assert ((y.entry_i == ei) & (y.side == full.side.iloc[0])).any()


def test_vol_mult_bounded_and_causal(h1):
    t_in = pd.Series(h1.index[::50])
    mid = h1.index[len(h1) // 2]
    m = B.vol_mult(h1, "utc", t_in, mid, 0.25, 21)
    assert (m <= 1.0).all() and (m >= 0.25).all() and (m < 1).any()
    cut = int(len(h1) * 0.8)
    m2 = B.vol_mult(h1.iloc[:cut], "utc", t_in[t_in < h1.index[cut - 1]], mid, 0.25, 21)
    assert np.allclose(m[: len(m2)], m2)


def test_mstr_keeps_engine_state_and_scales_weight():
    s = B.MStr("MSNR fresh_v long 1h"); s.m = 0.5
    w = B.MWeights({"MSNR fresh_v long 1h": 1.0})
    assert {s: 1}["MSNR fresh_v long 1h"] == 1 and w.get(s, 1.0) == 0.5 and w.get("MSNR fresh_v long 1h", 1.0) == 1.0


def test_ny_time():
    i = pd.DatetimeIndex(["2025-07-01 12:00", "2025-01-15 13:00"])
    assert list(B.ny_time(i, "utc").hour) == [8, 8]
    assert list(B.ny_time(pd.DatetimeIndex(["2020-03-02 15:00"]), "broker").hour) == [8]


def test_streak_math():
    assert B.p_at_least(4, 7, 0.5) == pytest.approx(0.5)
    assert B.longest_run(np.array([1, 1, 0, 1, 1, 1, 0], bool)) == 3
