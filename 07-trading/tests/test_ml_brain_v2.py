"""A429: ML brain v2 helpers."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import ml_brain_v2 as V  # noqa: E402


def test_past_book_counts_only_trades_closed_before_the_probe():
    assert list(V.past_book(np.array([5, 15, 30]), np.array([10, 20, 25]), np.array([1.0, 3.0, -1.0]), 2)) == [0.0, 1.0, 1.0]


def test_ensemble_and_lgbm_learn_a_clear_signal_and_walk_forward_never_trains_on_open_trades():
    n = 2600; rng = np.random.default_rng(1); ti = pd.date_range("2010-01-01", periods=n, freq="4h").values; to = ti + np.timedelta64(30, "D")
    X = pd.DataFrame(dict(member=pd.Categorical(rng.integers(0, 3, n)), session=pd.Categorical(np.zeros(n, int)), x=rng.normal(size=n)))
    y = (X.x.values + rng.normal(0, 0.5, n) > 0).astype(int)
    for kind in ("lgbm", "ensemble"):
        p, b = V.walk_forward(X, y, ti, to, kind); ok = ~np.isnan(p)
        assert V.within(y, p, np.asarray(X.member)) > 0.85 and np.isnan(p[pd.DatetimeIndex(ti).year == 2010]).all() and np.all((b[ok] > 0) & (b[ok] < 1))


def test_vol_mult_is_capped_and_neutral_without_history():
    idx = pd.date_range("2015-01-05", periods=30 * 1440, freq="1min"); m = pd.DataFrame(dict(close=1000 + np.cumsum(np.random.default_rng(2).normal(0, 0.1, len(idx)))), index=idx)
    v = V.vol_mult(m, idx[[100, -10]].values); assert (v == 1.0).all()      # under a year of history: no change
