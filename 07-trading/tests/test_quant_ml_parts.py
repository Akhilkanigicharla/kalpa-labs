"""A564: look-ahead and sizing checks for research/quant_ml_parts.py and research/of_features.py."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import quant_ml_parts as P  # noqa: E402
from of_features import of_features  # noqa: E402


def _minutes(n=60 * 24 * 12, seed=1):
    rng = np.random.default_rng(seed); idx = pd.date_range("2024-01-01", periods=n, freq="1min")
    c = 2000 + np.cumsum(rng.normal(0, 0.3, n)); o = np.r_[c[0], c[:-1]]
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c) + 0.1, low=np.minimum(o, c) - 0.1, close=c), index=idx)


def _trades(m, k=40):
    ti = m.index[np.linspace(60 * 24 * 4, len(m) - 100, k).astype(int)]
    return pd.DataFrame(dict(t_in=ti, side=np.where(np.arange(k) % 2, 1, -1), entry=m.close.reindex(ti).values))


def test_no_lookahead_features():
    m = _minutes(); t = _trades(m); a = P.mtf_ema(m, of_features(m, t))
    cut = t.t_in.iloc[20]; m2 = m.copy(); m2.loc[m2.index >= cut, ["open", "high", "low", "close"]] *= 1.5   # change the future
    b = P.mtf_ema(m2, of_features(m2, t)); cols = [c for c in a.columns if c.startswith(("of_", "fvg_", "ema"))]
    early = t.t_in < cut
    pd.testing.assert_frame_equal(a.loc[early, cols].reset_index(drop=True), b.loc[early, cols].reset_index(drop=True))


def test_folds_purged():
    ti = pd.date_range("2015-01-01", "2018-12-31", freq="6h").values; to = ti + np.timedelta64(3, "D")
    for qs, tr, te in P.folds(ti, to):
        assert (to[tr] < np.datetime64(qs - pd.Timedelta(days=5))).all() and (ti[te] >= np.datetime64(qs)).all()


def test_kelly_and_vol():
    k = P.kelly_mult(np.array([0.2, 0.5, 0.9]), 2.0, 0.2)
    assert k[0] == 0 and 0 < k[1] <= 1.5 and k[2] == 1.5
    v = P.vol_mult(np.array([0.5, 1.0, 4.0, np.nan]), 1.0)
    assert list(v) == [1.5, 1.0, 0.5, 1.0]


def test_hmm_filter_uses_past_only():
    x = np.r_[np.zeros(50), np.ones(50) * 3]; st = np.array([0.5, 0.5]); tr = np.array([[0.95, 0.05], [0.05, 0.95]])
    a = P.hmm_filter(x, st, tr, np.array([0.0, 0.0]), np.array([0.5, 3.0])); b = P.hmm_filter(x[:50], st, tr, np.array([0.0, 0.0]), np.array([0.5, 3.0]))
    assert np.allclose(a[:50], b)


def test_levels_no_lookahead():
    m = _minutes(); t = _trades(m); a = P.levels(m, t)
    cut = t.t_in.iloc[20]; m2 = m.copy(); m2.loc[m2.index >= cut, ["open", "high", "low", "close"]] *= 1.5
    b = P.levels(m2, t); early = t.t_in < cut
    cols = ["asia_pos", "asia_break", "lon_orb", "round10_ahead", "round50_ahead"]
    pd.testing.assert_frame_equal(a.loc[early, cols].reset_index(drop=True), b.loc[early, cols].reset_index(drop=True))


def test_memory_uses_closed_trades_only():
    import quant_ml_mistakes as QM
    ti = pd.date_range("2020-01-01", periods=40, freq="1D"); t = pd.DataFrame(dict(t_in=ti, t_out=ti + pd.Timedelta(hours=36), name="A",
                                                                                    side=1, r_stress=np.r_[np.ones(20), -np.ones(20)]))
    a = QM.memory(t); t2 = t.copy(); t2.loc[30:, "r_stress"] = 50.0; b = QM.memory(t2)
    assert np.allclose(a.mem_setup_r20.values[:31], b.mem_setup_r20.values[:31], equal_nan=True)   # trade 30 can't see itself or later
    assert np.isnan(a.mem_setup_r20.values[0]) and a.mem_setup_r20.values[10] == 1.0
    mk = QM.mistakes(t.assign(t_in=t.t_in + pd.DateOffset(years=0)).assign(t_in=pd.date_range("2018-01-01", periods=40, freq="1D")))
    assert {"lens", "value", "r_sum"} <= set(mk.columns)


def test_mistake_rules_learn_from_past_only():
    import quant_ml_mistakes as QM
    ti = pd.date_range("2014-01-01", "2018-12-31", freq="8h"); n = len(ti); side = np.where(np.arange(n) % 2, 1, -1)
    r = np.where(side < 0, -0.5, 0.5); r[ti >= "2018-01-01"] = 0.5                        # sells lose until 2018
    t = pd.DataFrame(dict(t_in=ti, t_out=ti + pd.Timedelta(hours=4), name="A", side=side, r_stress=r))
    sk, hf, used = QM.mistake_rules_wf(t, P.folds(t.t_in.values, t.t_out.values))
    assert "side: sell" in used["2017-01-01"] and sk[(t.t_in >= "2017-01-01").values & (side < 0)].max() == 0.0
    assert sk[(t.t_in < "2017-01-01").values].min() == 1.0 and set(hf) <= {0.5, 1.0}


def test_tail_size_mult():
    m = P.tail_size_mult(np.array([0.1, 0.4, 0.8, np.nan]), 0.2, 0.75)
    assert list(m) == [0.5, 1.0, 1.25, 1.0]
