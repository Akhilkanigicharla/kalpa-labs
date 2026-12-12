"""A485: the trend-reset rule's signal, trade building (no look-ahead, one open trade), membership and the verdict."""
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import trend_reset as T  # noqa: E402


def _px():
    idx = pd.bdate_range("2011-01-03", periods=520)
    up = np.r_[np.linspace(100, 300, 300), np.full(80, 300.0), np.linspace(300, 360, 140)]      # rise, flat (the reset), rise again
    down = np.linspace(300, 80, 520)
    return pd.DataFrame(dict(UP=up, DOWN=down), index=idx)


def test_signal_needs_trend_and_a_reset_after_strength():
    px = _px(); s = T.reset_signal(px, 0.03, 0.15)
    assert not s["DOWN"].any()                                           # falling stock: never
    first = s["UP"].idxmax(); k = px.index.get_loc(first)
    assert s["UP"].any() and 300 + 45 <= k <= 300 + 80                   # only once the 63-day change has come back to about zero
    assert not T.reset_signal(px, 0.03, 0.60)["UP"].any()                # "after being higher" is required
    assert not s.iloc[:263].any().any()                                  # needs 200 + 63 days of history


def test_trades_enter_next_close_exit_63_days_one_open_and_respect_membership():
    px = _px(); sig = T.reset_signal(px, 0.03, 0.15); mem = pd.DataFrame(True, index=px.index, columns=px.columns); bench = pd.Series(100.0, index=px.index)
    t = T.trades(px, sig, mem, bench); assert len(t) >= 1 and (t.stock == "UP").all()
    k = px.index.get_loc(sig["UP"].idxmax()); r = t.iloc[0]
    assert r.t_in == px.index[k + 1] and r.t_out == px.index[k + 1 + 63] and r.days == 63
    assert abs(r.ret - (px.UP.iloc[k + 1 + 63] / px.UP.iloc[k + 1] - 1)) < 1e-12 and r.bench == 0
    assert all(t.t_in.iloc[i + 1] > t.t_out.iloc[i] for i in range(len(t) - 1))                   # one open trade per stock
    assert T.trades(px, sig, mem.assign(UP=False), bench).empty                                    # not in the index: no trade
    cut = px.copy(); cut.loc[cut.index[k + 20]:, "UP"] = np.nan                                    # prices stop while held: last price
    t2 = T.trades(cut, sig, mem, bench); assert t2.iloc[0].t_out == px.index[k + 19]
    fut = px.copy(); fut.iloc[k + 2:, 0] *= 3                                                      # later prices cannot move the entry day
    assert T.trades(fut, sig, mem, bench).iloc[0].t_in == r.t_in


def test_membership_uses_the_list_in_force_that_month():
    px = _px(); mem = {date(2011, 1, 31): {"UP"}, date(2011, 2, 28): {"UP", "DOWN"}, date(2011, 3, 31): {"DOWN", "GONE"}}
    m = T.membership(px, mem)
    assert m.loc["2011-01-10", "UP"] and not m.loc["2011-01-10", "DOWN"] and m.loc["2011-02-10", "DOWN"] and not m.loc["2011-03-10", "UP"]
    assert m.loc["2012-06-01", "DOWN"] and not m.loc["2012-06-01", "UP"]                           # after the last file: latest list
    me = T.month_ends(px); assert me.iloc[:, 0].sum() == len(set(zip(px.index.year, px.index.month)))


def test_verdict_needs_all_four():
    d = pd.to_datetime; n = 300
    t = pd.DataFrame(dict(stock="X", t_in=d(["2014-01-01"] * 150 + ["2025-06-01"] * 150), t_out=d("2026-01-01"), ret=0.05, bench=0.02, days=63))
    base = t.assign(ret=0.03); j = T.judge(t, base, d("2024-12-01")); assert j["passed"] and j["all"]["n"] == n and j["all"]["avg_excess"] == 0.027
    assert not T.judge(t.iloc[:199], base, d("2013-12-01"))["passed"]                              # under 200 trades
    assert not T.judge(t, base.assign(ret=0.08), d("2024-12-01"))["passed"]                        # plain trend does better
    assert not T.judge(t.assign(ret=0.025), base.assign(ret=0.0), d("2024-12-01"))["checks"]["stress"]   # dies at double cost
    assert T.stats(t.iloc[:0], 0.003)["n"] == 0
