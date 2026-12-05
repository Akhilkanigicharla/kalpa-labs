"""A403: brain v3: inputs look back only, the skill rule, and the committed trade list."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import brain_v3 as V  # noqa: E402


def _m(n=60 * 24 * 60, seed=2):
    rng = np.random.default_rng(seed); c = 2000 + np.cumsum(rng.normal(0, 0.5, n)); o = np.r_[c[0], c[:-1]]
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c) + 0.3, low=np.minimum(o, c) - 0.3, close=c), index=pd.date_range("2026-01-05", periods=n, freq="1min"))


def _u(m, at):
    t = m.index[at]
    return pd.DataFrame(dict(strategy=[0, 1, 0, 1], t_in=t, t_out=t + pd.Timedelta("6h"), side=[1, -1, 1, 1], entry=m.close.values[at],
                             stop=m.close.values[at] - np.array([5, -5, 5, 5.0]), usd_001=[1.0, -1.0, 2.0, 1.0], r=[0.2, -1.0, 0.4, 0.2]))


def test_inputs_use_only_bars_and_trades_before_the_entry():
    m = _m(); at = np.array([40_000, 52_000, 64_000, 76_000]); u = _u(m, at)
    a = V.inputs(m, u); m2 = m.copy(); m2.iloc[76_001:] *= 1.5; u2 = u.copy(); u2.loc[3, "r"] = 9.0
    b = V.inputs(m2, u2)
    assert list(a.columns) == V.FEATURES and len(V.FEATURES) == 13 and np.allclose(a.values, b.values, equal_nan=True)
    assert np.isnan(a.prev_r[0]) and np.isnan(a.prev_r[1]) and a.prev_r[2] == 0.2 and a.prev_r[3] == -1.0 and a.loss5[3] == 1.0
    assert a.hour[0] == u.t_in[0].hour and a.stop_atr[0] > 0 and not a.iloc[3, :11].isna().any()


def test_skill_needs_both_halves_and_the_control():
    t = pd.date_range("2020-01-01", periods=8, freq="30D"); u = pd.DataFrame(dict(t_in=t, r=[1, -1, 1, -1, 1, -1, 1, -1.0]))
    scored = np.ones(8, bool); keep = np.array([1, 0, 1, 0, 1, 0, 1, 0], bool)
    assert V.skill(u, scored, keep, ~keep)["skill"]
    assert not V.skill(u, scored, keep, keep)["skill"]                        # no better than the control
    assert not V.skill(u, scored, np.array([1, 0, 1, 0, 1, 1, 1, 1], bool), ~keep)["skill"]      # second half not better
    assert V.SKIP == 0.30 and V.EDGE == 0.03 and V.MIN_TRAIN == 300


def test_committed_list_holds_both_strategies_and_the_brains_marks():
    t = pd.read_csv(V.CSV, parse_dates=["t_in", "t_out"])
    assert len(t) == 1351 and set(t.strategy) == {"fresh_v long 12h", "Donchian H4"} and set(t.brain) == {"no model yet", "take", "skip"}
    assert (t.brain != "no model yet").sum() == 1050 and (t.brain == "take").sum() == 772 and t.t_in.is_monotonic_increasing
    sc = t[t.brain != "no model yet"]; assert abs(sc.r.mean() - 0.157) < 0.002 and abs(sc.r[sc.brain == "take"].mean() - 0.159) < 0.002
    assert abs(t.r.mean() - 0.143) < 0.002 and (t.t_out >= t.t_in).all()
