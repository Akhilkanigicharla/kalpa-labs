"""A408: the forecasting brain's plumbing: broker clock, inputs that look back only, walk-forward that trains on the past only."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import forecast_brain as F  # noqa: E402


def _bars(n=3000, seed=4, start="2026-01-05", freq="15min"):
    rng = np.random.default_rng(seed); c = 2000 + np.cumsum(rng.normal(0, 1.0, n)); o = np.r_[c[0], c[:-1]]
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c) + 0.4, low=np.minimum(o, c) - 0.4, close=c, volume=rng.integers(50, 500, n).astype(float)),
                        index=pd.date_range(start, periods=n, freq=freq))


def test_broker_export_is_shifted_two_hours_to_server_time(tmp_path):
    t0 = int(pd.Timestamp("2026-11-02 10:00").timestamp())
    pd.DataFrame(dict(time=[t0, t0 + 300], open=[1.0, 2], high=[1.0, 2], low=[1.0, 2], close=[1.0, 2], volume=[5.0, 6])).to_parquet(tmp_path / "2026-11.parquet")
    d = F.load5(str(tmp_path))
    assert list(d.index) == [pd.Timestamp("2026-11-02 12:00"), pd.Timestamp("2026-11-02 12:05")] and list(d.columns) == ["open", "high", "low", "close", "volume"]


def test_inputs_use_only_the_bar_and_earlier_bars():
    b = _bars(); ev = np.array([b.index[1000], b.index[2500]], dtype="datetime64[ns]"); ht = np.array([b.index[10]], dtype="datetime64[ns]"); hs = np.array([1])
    a = F.inputs(b, "15min", ev, ht, hs); b2 = b.copy(); b2.iloc[2001:, :4] *= 1.3; b2.iloc[2001:, 4] *= 9
    z = F.inputs(b2, "15min", ev, ht, hs)
    assert list(a.columns) == F.FEATURES and len(F.FEATURES) == 22 and np.allclose(a.values[:2001], z.values[:2001], equal_nan=True)
    assert not np.isnan(a.values[200:]).any()
    end = b.index[999] + pd.Timedelta("15min")                     # this bar closes exactly at the first event
    assert a.ev_since.iloc[999] == 0.0 and a.ev_next.iloc[999] == 1440.0 and a.ev_since.iloc[10] == 1440.0      # both capped at one day
    assert a.ev_next.iloc[2497] == 30.0 and a.ev_since.iloc[1001] == 30.0
    assert a.hour.iloc[999] == end.hour and a.h4_state.iloc[5] == 0.0 and a.h4_state.iloc[50] == 1.0


def test_walk_forward_scores_only_years_with_five_years_behind_and_learns_a_real_pattern():
    n = 24 * 365 * 3; idx = pd.date_range("2012-01-01", periods=n, freq="1h"); rng = np.random.default_rng(0)
    up = rng.random(n) > 0.5; c = np.empty(n); c[:4] = 100.0
    for i in range(4, n):
        c[i] = c[i - 4] + (1.0 if up[i - 4] else -1.0)             # the move 4 bars ahead is decided by `up` now
    X = pd.DataFrame(np.c_[up.astype(float), rng.random((n, len(F.FEATURES) - 1))], columns=F.FEATURES, index=idx); end = (idx + pd.Timedelta("1h")).values
    p = F.walk_forward(X, c, end); yr = pd.DatetimeIndex(end).year.values
    assert np.isnan(p[yr < F.FIRST_YEAR]).all() and not np.isnan(p[yr == 2014][:-5]).any()
    good = (p[yr == 2014] > 0.5) == up[yr == 2014]; assert good.mean() > 0.99
    ps = F.walk_forward(X, c, end, shuffle=True); assert abs(((ps[yr == 2014] > 0.5) == up[yr == 2014]).mean() - 0.5) < 0.1
    acc = F.accuracy(p, c, end); assert acc["all"]["model"] > 0.99 and acc["most_confident_10pct"]["n"] > 0


def test_rule_takes_only_the_most_confident_forecasts_seen_so_far():
    b = _bars(4000); p = np.full(len(b), np.nan); rng = np.random.default_rng(1); p[500:] = 0.5 + rng.normal(0, 0.02, len(b) - 500)
    sig = F.rule(b, b, p, "15min")
    assert 100 < len(sig) < 0.2 * 3500 and set(sig.side) <= {1, -1} and (sig.ei.values >= 2500).all() and (sig.stop_dist > 0).all()      # needs 2,000 earlier forecasts
    assert F.TOP == 0.90 and F.HORIZON == 4 and F.TRAIN_YEARS == 5 and F.TFS == ("5min", "15min", "1h")
