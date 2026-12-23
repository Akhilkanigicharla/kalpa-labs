"""A553: quick-win exits, the quick/runner split, macro timing and the forecast bench's scores and inputs."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import forecast_bench as FB  # noqa: E402
import quant_brain_parts as P  # noqa: E402


def minutes():
    idx = pd.date_range("2024-01-02 00:00", periods=60, freq="1min")
    c = np.r_[np.full(10, 2000.0), np.linspace(2000, 2006, 20), np.full(30, 2006.0)]
    return pd.DataFrame(dict(open=c, high=c + 0.1, low=c - 0.1, close=c), index=idx)


def test_quick_exit_long_and_short():
    m = minutes()
    t = pd.DataFrame(dict(t_in=[m.index[5], m.index[5], m.index[5]], t_out=[m.index[50], m.index[12], m.index[50]],
                          side=[1, 1, -1], entry=[2000.0, 2000.0, 2000.0], stop=[1997.0, 1997.0, 2003.0], r=[0.5, -1.0, -1.0], w=[1.0, 1.0, 1.0],
                          name=["A", "B", "C"]))
    hit, th = P.quick_exit(m, t)
    assert hit[0] and not hit[1] and not hit[2]           # B exits before +1R ($3) is reached; C is a short in a rally
    assert th[0] > m.index[5] and m.high.loc[th[0]] >= 2003.0 and (m.high.loc[m.index[6]:th[0]].iloc[:-1] < 2003.0).all()
    rows = P.split_rows(t, hit, th)
    assert len(rows) == 6 and np.isclose(rows.w.sum(), 3.0)
    q = rows[rows.name.str.endswith("(quick)")]
    assert q.r.tolist() == [1.0, -1.0, -1.0] and q.t_out.iloc[0] == th[0]


def test_quick_exit_never_uses_entry_minute():
    m = minutes(); m.loc[m.index[5], "high"] = 2100.0     # a spike in the entry minute itself must not count
    t = pd.DataFrame(dict(t_in=[m.index[5]], t_out=[m.index[8]], side=[1], entry=[2000.0], stop=[1997.0], r=[0.0], w=[1.0], name=["A"]))
    hit, _ = P.quick_exit(m, t)
    assert not hit[0]


def test_macro_is_lagged(tmp_path):
    d = pd.DataFrame(dict(date=pd.date_range("2024-01-01", periods=30, freq="B"), dxy=np.linspace(100, 110, 30), ry=np.linspace(1, 2, 30)))
    f = tmp_path / "m.csv"; d.to_csv(f, index=False)
    out = P.macro_daily(f)
    assert out.index[0] == pd.Timestamp("2024-01-02 23:00")       # a day's value is usable only from the end of the next day
    assert set(P.MACRO) <= set(out.columns)


def test_bench_score_and_features():
    rng = np.random.default_rng(0); n = 3000
    idx = pd.date_range("2025-06-01", periods=n, freq="1h")
    c = 2000 + np.cumsum(rng.normal(0, 1, n))
    h = pd.DataFrame(dict(open=c, high=c + 1, low=c - 1, close=c), index=idx)
    k = np.arange(600, n - 30, 4)
    perfect = FB.score("oracle", c, k, c[k + 4], 4)
    assert perfect["hit"] == 1.0 and perfect["mae_vs_random_walk"] == 0.0
    rw = FB.score("rw", c, k, c[k].astype(float), 4)
    assert rw["n"] == 0 or rw["mae_vs_random_walk"] == 1.0
    f = FB.features(h)
    cut = FB.features(h.iloc[:2000])                                  # no lookahead: same values when the future is cut
    assert np.allclose(f.iloc[:2000].fillna(0).values, cut.fillna(0).values)
