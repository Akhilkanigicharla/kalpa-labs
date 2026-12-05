"""A416: RSI(2) and the published pullback rules as coded; the two-part pass rule."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import new_families as N  # noqa: E402
import win70 as W  # noqa: E402


def test_rsi2_is_wilders_with_length_two():
    c = pd.Series([10.0, 11, 12, 11, 9, 9.5, 12, 11.5, 11.8, 10.9]); r = W.rsi2(c); d = c.diff().values
    up, dn = max(d[1], 0), max(-d[1], 0); want = [np.nan, np.nan]                 # seeded with the first change, then average = (previous + current) / 2
    for x in d[2:]:
        up = 0.5 * max(x, 0) + 0.5 * up; dn = 0.5 * max(-x, 0) + 0.5 * dn; want.append(100.0 if dn == 0 else 100 - 100 / (1 + up / dn))
    assert np.allclose(r.values[2:], want[2:], atol=1e-6) and r.iloc[2] > 99 and r.iloc[4] < 20 and 0 <= r.iloc[-1] <= 100


def _m(n=60 * 24 * 12, seed=7):
    rng = np.random.default_rng(seed); c = 2000 + np.cumsum(rng.normal(0.002, 0.5, n)); o = np.r_[c[0], c[:-1]]
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c) + 0.2, low=np.minimum(o, c) - 0.2, close=c), index=pd.date_range("2026-03-02", periods=n, freq="1min"))


def test_published_rules_entry_exit_and_cap():
    m = _m(); s = W.signals(m, "15min"); b = m.resample("15min").agg(N.AGG).dropna(); c = b.close; r = W.rsi2(c); s5 = c.rolling(5).mean(); s200 = c.rolling(200).mean()
    assert len(s) > 20 and set(s.side) == {1, -1} and (s.stop_dist > 0).all() and s.tgt_px.isna().all()
    for _, row in s.head(40).iterrows():
        bar = m.index[int(row.ei)] - pd.Timedelta("15min"); k = b.index.get_loc(bar)
        assert (c.iloc[k] > s200.iloc[k] and r.iloc[k] < 10) if row.side == 1 else (c.iloc[k] < s200.iloc[k] and r.iloc[k] > 90)
        if int(row.xi) < len(m):
            xbar = m.index[int(row.xi)] - pd.Timedelta("15min"); kx = b.index.get_loc(xbar); assert 0 < kx - k <= W.MAX_BARS
            first = next((q for q in range(k + 1, kx + 1) if (c.iloc[q] > s5.iloc[q] if row.side == 1 else c.iloc[q] < s5.iloc[q])), None)
            assert first == kx or (first is None and kx - k == W.MAX_BARS)


def test_filtered_version_takes_its_side_from_the_h4_trend():
    m = _m(); t0 = np.array([m.index[0]], dtype="datetime64[ns]")
    assert set(W.signals(m, "15min", t0, np.array([1])).side) == {1} and set(W.signals(m, "15min", t0, np.array([-1])).side) == {-1} and len(W.signals(m, "15min", t0, np.array([0]))) == 0


def test_pass_needs_70_percent_wins_and_profit():
    good = dict(trades=500, win=0.71, r=0.02, r_h1=0.01, r_h2=0.02, r_recent=0.03, r_stress=0.005)
    assert W.passes(good) and not W.passes(dict(good, win=0.699)) and not W.passes(dict(good, r_stress=-0.001)) and W.WIN_BAR == 0.70 and W.K_STOP == 3.0 and W.MAX_BARS == 48
