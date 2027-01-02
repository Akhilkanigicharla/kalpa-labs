"""A646: the new inputs of the 14 rows, checked by hand on small data."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "research"), str(ROOT / "research" / "validation")]
import fourteen_inputs as I


def test_formulas_never_use_a_later_bar():
    r = np.random.default_rng(1); c = pd.Series(1500 + np.cumsum(r.normal(0, 2, 200))); o = c.shift().fillna(1500.0); h, l = np.maximum(o, c) + 1, np.minimum(o, c) - 1; v = pd.Series(r.uniform(50, 150, 200)); a = I.factors(o, h, l, c, v)
    c2 = c.copy(); c2[150:] += 99; b = I.factors(o, h, l, c2, v); assert len(a.columns) > 90; pd.testing.assert_frame_equal(a[:150], b[:150])


def test_a_straight_rise_has_a_perfect_line_and_points_up():
    c = pd.Series(np.arange(100.0, 200.0)); a = I.factors(c - .5, c + .2, c - .7, c, pd.Series(np.ones(100))).iloc[-1]; assert abs(a.rsqr20 - 1) < 1e-9 and abs(a.s_beta20 * 199 - 1) < 1e-9 and abs(a.s_resi20) < 1e-9 and a.s_sumd20 == 1


def test_real_flow_counts_only_minutes_before_the_entry(tmp_path):
    t = pd.date_range("2022-03-01", periods=3000, freq="1min"); d = pd.DataFrame(dict(close=2000.0, vol=1.0, buy=1.0, n=1.0), index=t); d.loc[t[2000]:, "buy"] = 0.0; d.to_parquet(tmp_path / "paxg.parquet")
    f, _ = I.real_flow(tmp_path, [t[2000]], np.array([1])); assert f.rf_60[0] == 1.0                    # the sellers come with the entry minute and must not be seen
    f, _ = I.real_flow(tmp_path, [t[2000]], np.array([-1])); assert f.rf_60[0] == -1.0


def test_first_half_risk_finds_the_side_that_was_right():
    o = np.array([100, 101, 103, 106, 106.0]); g = SimpleNamespace(h=o, l=o, last=4); hit, way = I.first_half_risk(g, np.zeros(5), np.array([0]), np.array([100.0]), np.array([10.0])); assert hit[0] == 3 and way[0] == 1


def test_day_before_is_the_last_day_greeks_may_know():
    i = pd.bdate_range("2022-01-03", periods=60); m = pd.DataFrame(dict(close=np.linspace(1800, 1860, 60)), index=i + pd.Timedelta("12h")); e = pd.DataFrame(dict(gvz=16.0, us2=1.0), index=i); e.loc[i[50]:, "gvz"] = 99.0
    g = I.greeks(m, e, [i[50] + pd.Timedelta("9h")], np.array([1]), np.array([1850.0]), np.array([15.0])); assert abs(g.g_iv[0] - .16) < 1e-9 and g.g_delta[0] > 0
