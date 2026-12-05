"""A411: the self-updating selector uses only trades closed before the month starts; sessions; the 200-day rule."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import brain_v6 as G  # noqa: E402


def _list(rs, start="2020-01-03", every="10D", name="A"):
    t = pd.date_range(start, periods=len(rs), freq=every)
    return pd.DataFrame(dict(strategy=name, t_in=t, t_out=t + pd.Timedelta("1D"), r=np.asarray(rs, float)))


def test_sessions_by_server_hour():
    assert G.session(pd.to_datetime(["2026-03-02 00:30", "2026-03-02 09:59", "2026-03-02 10:00", "2026-03-02 15:59", "2026-03-02 16:00", "2026-03-02 23:55"])).tolist() == \
        ["Asia", "Asia", "London", "London", "New York", "New York"]


def test_selector_needs_20_closed_trades_and_a_positive_average_before_the_month():
    a = _list([0.5] * 30 + [-1.0] * 40 + [0.5] * 10); take = G.select(a, a.strategy.values)
    assert not take[:20].any()                                   # fewer than 20 closed trades behind it
    assert take[25:30].all()                                     # 20+ closed, average above zero
    month = a.t_in.values.astype("datetime64[M]")
    for i in range(len(a)):                                      # every decision can be rebuilt from trades closed before the month began
        past = (a.t_out.values < month[i].astype("datetime64[ns]")) & (a.t_out.values >= (month[i] - np.timedelta64(G.LOOKBACK, "M")).astype("datetime64[ns]"))
        assert take[i] == (past.sum() >= G.MIN_TRADES and a.r.values[past].mean() > 0)
    assert not take[62:70].all() and G.LOOKBACK == 24 and G.MIN_TRADES == 20     # losses switch it off; it comes back only after they leave the window


def test_selector_does_not_change_when_later_results_change():
    a = _list(list(np.random.default_rng(0).normal(0.05, 1, 120))); b = a.copy(); b.loc[80:, "r"] = 5.0
    assert (G.select(a, a.strategy.values)[:80] == G.select(b, b.strategy.values)[:80]).all()


def test_two_keys_are_judged_separately():
    a = pd.concat([_list([0.5] * 40, name="good"), _list([-0.5] * 40, name="bad")]).sort_values("t_in").reset_index(drop=True); take = G.select(a, a.strategy.values)
    assert take[(a.strategy == "good").values][-10:].all() and not take[(a.strategy == "bad").values].any()


def test_sma200_rule_uses_days_that_have_closed():
    idx = pd.date_range("2025-01-01", periods=60 * 24 * 300, freq="1min"); c = np.linspace(100, 400, len(idx)); m = pd.DataFrame(dict(close=c), index=idx)
    u = pd.DataFrame(dict(t_in=[idx[60 * 24 * 100], idx[60 * 24 * 250], idx[60 * 24 * 250]], side=[1, 1, -1]))
    keep, ok = G.sma200_rule(m, u)
    assert ok.tolist() == [False, True, True] and keep.tolist() == [False, True, False]      # no 200 days yet; rising market: buy kept, sell dropped
