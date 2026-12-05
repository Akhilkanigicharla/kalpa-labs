"""A414: brain v7 plumbing: the H4 trend's end, the small-chart entry with a big-chart exit, risk weights in the E8 replay."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import brain_v7 as B  # noqa: E402
import e8_account as E  # noqa: E402
import new_families as N  # noqa: E402


def test_trend_end_points_at_the_first_bar_with_another_state():
    assert B.trend_end(None, np.array([0, 1, 1, 1, 0, -1, -1, 1])).tolist() == [1, 4, 4, 4, 5, 7, 7, 8]


def _m(n=60 * 24 * 8, seed=3):
    rng = np.random.default_rng(seed); c = 2000 + np.cumsum(rng.normal(0, 0.4, n)); o = np.r_[c[0], c[:-1]]
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c) + 0.2, low=np.minimum(o, c) - 0.2, close=c), index=pd.date_range("2026-03-02", periods=n, freq="1min"))


def test_entry_exit_has_no_target_and_ends_when_the_h4_trend_ends():
    m = _m(); times = np.array([m.index[0], m.index[60 * 24 * 3], m.index[60 * 24 * 6]], dtype="datetime64[ns]"); state = np.array([1, 0, -1])
    s = B.entry_exit(m, "15min", times, state); cut = int(np.searchsorted(m.index.values, times[1])); late = int(np.searchsorted(m.index.values, times[2]))
    longs = s[s.side == 1]; shorts = s[s.side == -1]
    assert len(longs) > 3 and (longs.ei < cut).all() and (longs.xi == cut).all()          # every buy is closed at the minute the uptrend ends
    assert len(shorts) > 0 and (shorts.ei >= late).all() and (shorts.xi == len(m)).all()  # the downtrend never ends in the data: dropped by the simulator
    assert s.tgt_px.isna().all() and s.tgt_r.isna().all() and (s.stop_dist > 0).all() and not ((s.ei >= cut) & (s.ei < late)).any()
    t = N.trades(m, np.zeros(len(m), bool), s, 0.20); assert (t.side == "buy").all() and (t.t_out <= m.index[cut]).all()


def test_e8_replay_sizes_a_trade_by_its_weight():
    assert E.lots(10_000, 4.8, 0.50) == 10 and E.lots(10_000, 4.8, 0.50 * 0.25) == 2
    t_in = (10 + np.arange(40, dtype="int64")) * 86400; d = np.full(40, 4.8); u = np.full(40, -4.8)
    full = E.replay(t_in, t_in + 3600, d, u, 10 * 86400, 0.30, 365); quarter = E.replay(t_in, t_in + 3600, d, u, 10 * 86400, 0.30, 365, 0, np.full(40, 0.25))
    assert full["balance"] < quarter["balance"] < 10_000 and quarter["trades"] == 40


def test_weighted_summary_and_more_money_rule():
    t = pd.DataFrame(dict(t_in=pd.to_datetime(["2020-01-02", "2020-06-01", "2021-01-05", "2021-06-01"]), r=[2.0, -1.0, 4.0, -1.0], w=[1.0, 1.0, 0.25, 0.5]))
    s = B.wsummary(t); assert s["total_r"] == 1.5 and s["years"] == 2 and s["years_up"] == 2 and s["worst_drop_r"] == 1.0
    assert B.more_money(dict(r_a_year=10.8), dict(r_a_year=17.0), dict(passed=179), dict(passed=179)) and not B.more_money(dict(r_a_year=10.8), dict(r_a_year=17.0), dict(passed=179), dict(passed=112))
    assert list(B.WEIGHTS.values()) == [1.0, 1.0, 0.5, 0.25] and B.X_WEIGHT == 0.25


def test_committed_v7_list_holds_the_five_members_with_their_weights():
    t = pd.read_csv(B.CSV); g = t.groupby("strategy").agg(n=("r", "size"), w=("w", "first"), r=("r", "mean"))
    assert len(t) == 6441 and g.loc["X 15min entry, H4 exit"].tolist()[:2] == [2289, 0.25] and abs(g.loc["X 15min entry, H4 exit", "r"] - 0.112) < 0.002
    assert g.loc["Donchian H4", "w"] == 1.0 and g.loc["Donchian H1 (H4 trend, Asia/London)", "w"] == 0.5 and g.loc["Donchian M30 (H4 trend, Asia/London)", "w"] == 0.25
    x = t[t.strategy == "X 15min entry, H4 exit"]; assert (x.r > 0).mean() < 0.15 and x.r.max() > 50
