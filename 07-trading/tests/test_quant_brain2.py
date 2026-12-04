"""A382: quant brain v2: new inputs use the past only, and a pass needs 60% wins plus profit."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import quant_brain2 as Q  # noqa: E402


def _days(x):
    return (np.datetime64("2020-01-01") + (np.asarray(x) * 24).astype("timedelta64[h]")).astype("datetime64[ns]")


def test_hot_strategy_input_counts_only_trades_that_had_already_ended():
    t = _days(np.arange(10.0)); end = _days(np.arange(10.0) + 0.5); ok = np.ones(10, bool)
    r = np.array([1, 1, -1, 1, -1, -1, 1, 1, 1, -1.0])
    h = Q.hot(t, ok, r, end)
    assert np.isnan(h[:5]).all()                                   # fewer than 5 finished trades: no reading
    assert h[6] == np.mean(r[:6] > 0) and h[9] == np.mean(r[:9] > 0)
    r2 = r.copy(); r2[7:] = -r2[7:]                                # change the future: earlier readings must not move
    assert np.array_equal(Q.hot(t, ok, r2, end)[:8], h[:8], equal_nan=True)
    late = end.copy(); late[5] = _days([20.0])[0]                  # a trade still open is not counted
    assert Q.hot(t, ok, r, late)[7] == np.mean(np.delete(r[:7], 5) > 0)


def test_setup_shape_inputs_look_back_only():
    n = 200; rng = np.random.default_rng(0); c = 100 + np.cumsum(rng.normal(0, 1, n)); o = np.r_[c[0], c[:-1]]
    d = pd.DataFrame(dict(open=o, high=np.maximum(o, c) + 0.3, low=np.minimum(o, c) - 0.3, close=c))
    zk = np.array([120, 130, 160]); top = c[zk] - 0.5; stop = c[zk] - 2.0
    a = Q.micro(d, zk, top, stop)
    d2 = d.copy(); d2.iloc[161:] = d2.iloc[161:] * 1.5             # change everything after the last setup
    b = Q.micro(d2, zk, top, stop)
    assert all(np.allclose(a[k], b[k], equal_nan=True) for k in Q.MICRO)
    assert list(a["m_zones50"]) == [0.0, 1.0, 2.0] and a["m_since"][1] == 10.0


def test_pass_needs_sixty_percent_and_profit():
    base = dict(r_h1=-0.3, r_h2=-0.2)
    good = dict(trades=500, win=0.61, r_h1=0.06, r_h2=0.08, r_2x=0.02)
    assert Q.passes(good, base) and not Q.passes({**good, "win": 0.59}, base) and not Q.passes({**good, "r_h2": -0.01}, base)
    assert Q.PICKS == {"B10": 0.90, "B5": 0.95, "B2": 0.98, "B1": 0.99} and len(Q.TFS) * 4 == 40
