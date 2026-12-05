"""A409: brain v4 plumbing: the barrier answer, the published-only driver table, the fixed driver rule."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import brain_v4 as B  # noqa: E402


def test_first_barrier_up_down_neither_and_both_in_one_bar():
    c = np.array([100.0] * 8); a = np.full(8, 2.0)
    h = np.array([100, 101, 102.5, 100, 100, 100, 100, 100.0]); l = np.array([100, 99.5, 99, 100, 100, 100, 100, 100.0])
    assert B.first_barrier(h, l, c, a, 3)[0] == 1.0                                   # +2 reached at bar 2, -2 never
    h2 = np.array([100, 100.5, 100, 100, 100, 100, 100, 100.0]); l2 = np.array([100, 99, 97.5, 100, 100, 100, 100, 100.0])
    assert B.first_barrier(h2, l2, c, a, 3)[0] == 0.0
    flat = B.first_barrier(c, c, c, a, 3); assert np.isnan(flat).all()                # neither
    hb = np.array([100, 103, 100, 100, 100, 100, 100, 100.0]); lb = np.array([100, 97, 100, 100, 100, 100, 100, 100.0])
    assert np.isnan(B.first_barrier(hb, lb, c, a, 3)[0]) and np.isnan(B.first_barrier(h, l, c, a, 3)[-3:]).all()      # both in one bar; too near the end


def test_driver_table_holds_only_published_values(tmp_path):
    days = pd.bdate_range("2026-01-01", periods=60)
    for name, vals in (("DFII10", np.arange(60) * 0.01), ("DTWEXBGS", 100 + np.arange(60) * 0.1), ("VIXCLS", 20 + np.arange(60) * 0.0)):
        pd.DataFrame({"observation_date": days.strftime("%Y-%m-%d"), name: vals}).to_csv(tmp_path / f"{name}.csv", index=False)
    d = B.drivers(str(tmp_path)); day = days[40]
    assert abs(d.ry20[day] - 0.20) < 1e-9 and abs(d.ry5[day] - 0.05) < 1e-9 and abs(d.usd20[day] - 2.0) < 1e-9 and d.vix[day] == 20.0
    raw = pd.read_csv(tmp_path / "DFII10.csv"); raw.loc[40:, "DFII10"] = 9.9; raw.to_csv(tmp_path / "DFII10.csv", index=False)       # today's and later values change
    assert abs(B.drivers(str(tmp_path)).ry20[day] - 0.20) < 1e-9 and B.LAG == dict(DFII10=1, VIXCLS=1, DTWEXBGS=5)
    g = B.at_entry(d, [day + pd.Timedelta("9h"), days[0] - pd.Timedelta("5D")])
    assert abs(g.ry20[0] - 0.20) < 1e-9 and g.iloc[1].isna().all()


def test_fixed_rule_keeps_buys_with_a_tailwind_and_sells_with_a_headwind():
    u = pd.DataFrame(dict(side=[1, 1, 1, -1, -1, -1])); g = pd.DataFrame(dict(ry20=[-0.1, 0.1, 0.1, 0.1, -0.1, -0.1], usd20=[1.0, -1.0, 1.0, -1.0, 1.0, -1.0]))
    assert B.fixed_rule(u, g).tolist() == [True, True, False, True, True, False]


def test_halves_skill_needs_both_halves():
    t = pd.date_range("2020-01-01", periods=8, freq="30D"); u = pd.DataFrame(dict(t_in=t, r=[1, -1, 1, -1, 1, -1, 1, -1.0])); has = np.ones(8, bool)
    assert B.halves(u, np.array([1, 0, 1, 0, 1, 0, 1, 0], bool), has)["skill"] and not B.halves(u, np.array([1, 1, 1, 1, 1, 0, 1, 0], bool), has)["skill"]
    assert B.BARS == 12 and B.TOP == 0.90 and B.DRIVERS == ["ry20", "ry5", "usd20", "vix", "vix5"]
