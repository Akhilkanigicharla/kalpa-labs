"""A426: the ML layer sees nothing from after the entry minute, trains only on closed trades, and uses p as specified."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import ml_meta as M  # noqa: E402


def _m1(days=400, seed=1):
    rng = np.random.default_rng(seed); idx = pd.date_range("2015-01-05", periods=days * 1440, freq="1min")
    idx = idx[idx.weekday < 5]; c = 1200 + np.cumsum(rng.normal(0, 0.15, len(idx)))
    return pd.DataFrame(dict(open=c, high=c + 0.1, low=c - 0.1, close=c), index=idx)


def _trades(m, n=60, seed=2):
    rng = np.random.default_rng(seed); ti = np.sort(rng.choice(m.index[200 * 1440:-3000], n, replace=False))
    t = pd.DataFrame(dict(strategy=rng.choice(M.MEMBERS, n), t_in=ti, side=rng.choice(["buy", "sell"], n)))
    t["t_out"] = t.t_in + pd.to_timedelta(rng.integers(30, 3000, n), "min"); t["entry"] = m.close.reindex(t.t_in).values; t["stop"] = t.entry - 5.0
    t["r"] = rng.choice([2.0, -1.0], n); t["w"] = 1.0; return t.sort_values("t_in").reset_index(drop=True)


def test_features_do_not_change_when_the_future_changes():
    m = _m1(); t = _trades(m); news = np.array(["2015-06-01T15:30", "2015-09-01T15:30", "2016-01-08T15:30"], dtype="datetime64[s]")
    a = M.features(m, t, news)
    for k in (5, 30, 55):                                                      # wreck every price from this trade's entry minute on
        m2 = m.copy(); m2.loc[m2.index >= t.t_in[k], ["open", "high", "low", "close"]] *= 1.7
        b = M.features(m2, t, news)
        pd.testing.assert_series_equal(a.iloc[k], b.iloc[k], check_names=False)
    assert set(a.columns) == set(M.FEATS_A) and a.side.isin([1.0, -1.0]).all()


def test_past_mean_uses_only_trades_closed_before_entry():
    ti = np.array([10, 20, 30, 40]); to = np.array([35, 25, 45, 50]); r = np.array([1.0, 2.0, 3.0, 4.0]); g = np.zeros(4)
    assert list(M.past_mean(ti, to, r, g)) == [0.0, 0.0, 2.0, 1.5]           # trade 3 sees only trade 2 (closed at 25); trade 4 sees 1 and 2


def test_walk_forward_trains_only_on_exits_before_the_year():
    n = 3000; rng = np.random.default_rng(3); ti = pd.date_range("2010-01-01", periods=n, freq="6h").values
    to = ti + np.timedelta64(400, "D")                                         # every trade closes 400 days later
    X = pd.DataFrame(dict(member=pd.Categorical(np.zeros(n, int)), session=pd.Categorical(np.zeros(n, int)), x=rng.normal(size=n)))
    y = (X.x.values > 0).astype(int)
    p, b = M.walk_forward(X, y, ti, to)
    yr = pd.DatetimeIndex(ti).year
    first = int(yr[~np.isnan(p)].min()); closed = int((to < np.datetime64(f"{first}-01-01")).sum())
    assert closed >= M.MIN_TRAIN and int((to < np.datetime64(f"{first - 1}-01-01")).sum()) < M.MIN_TRAIN
    assert M.auc(y[~np.isnan(p)], p[~np.isnan(p)]) > 0.9 and np.isnan(p[yr < first]).all()
    q, _ = M.walk_forward(X, y, ti, to, shuffle_seed=11); assert 0.4 < M.auc(y[~np.isnan(q)], q[~np.isnan(q)]) < 0.6


def test_shuffle_keeps_each_member_year_win_count():
    y = np.array([1, 0, 0, 1, 1, 0, 0, 0]); mem = np.array([0, 0, 0, 0, 1, 1, 1, 1]); yr = np.array([1, 1, 2, 2, 1, 1, 1, 1])
    s = M.shuffle_within(y, mem, yr, 5)
    for g in ((0, 1), (0, 2), (1, 1)):
        ix = (mem == g[0]) & (yr == g[1]); assert s[ix].sum() == y[ix].sum()


def test_filter_and_resize():
    t = pd.DataFrame(dict(w=[1.0, 0.5, 0.25, 1.0], r=[1, 2, 3, 4])); p = np.array([0.3, 0.1, 0.5, np.nan]); b = np.array([0.2, 0.2, 0.1, 0.2])
    assert list(M.use(t, p, b, "filter").r) == [1, 3]
    assert np.allclose(M.use(t, p, b, "resize").w, [1.0 * 1.5, 0.5 * 0.5, 0.25 * 2.0])


def test_chronos_features_are_side_signed():
    q = np.array([[90.0, 102.0, 110.0, 100.0]]); f1 = M.chronos_feats(q, np.array([1.0]), np.array([10.0])); f2 = M.chronos_feats(q, np.array([-1.0]), np.array([10.0]))
    assert f1.c2_med_atr[0] == 0.2 == -f2.c2_med_atr[0] and f1.c2_band_atr[0] == 2.0 and f1.c2_pos[0] == 0.1
