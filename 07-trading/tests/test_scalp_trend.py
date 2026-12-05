"""A406: the H4 trend state, the with-trend filter and the more-money rule."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import new_families as N  # noqa: E402
import scalp_trend as S  # noqa: E402


def _m(path):
    c = np.repeat(np.asarray(path, float), 240); o = np.r_[c[0], c[:-1]]                       # one value per H4 bar
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c) + 0.1, low=np.minimum(o, c) - 0.1, close=c), index=pd.date_range("2026-01-05", periods=len(c), freq="1min"))


def test_h4_state_turns_on_at_a_breakout_and_off_at_the_exit():
    path = [100.0] * 21 + [103, 104, 105] + [108.0] * 10 + [104.0] + [104.0] * 3 + [90.0, 89.0]   # up-break, exit under the 10-bar low, later down-break
    times, st = S.h4_state(_m(path))
    assert st[:21].tolist() == [0] * 21 and st[21:34].tolist() == [1] * 13 and st[34:38].tolist() == [0] * 4 and st[-2:].tolist() == [-1, -1]
    assert pd.Timestamp(times[21]) == pd.Timestamp("2026-01-05") + pd.Timedelta("4h") * 22     # known at the bar's close


def test_with_trend_keeps_only_signals_on_the_h4_side_known_at_entry():
    m = _m([100.0] * 30); times = np.array([m.index[240 * 10], m.index[240 * 20]], dtype="datetime64[ns]"); state = np.array([1, -1])
    sig = N._sig(np.array([240 * 5, 240 * 10, 240 * 12, 240 * 12 + 1, 240 * 25, 10 ** 9]), np.array([1, 1, -1, 1, -1, 1]), np.array([7000] * 6), stop_dist=5.0)
    kept = S.with_trend(m, sig, times, state)
    assert kept.ei.tolist() == [240 * 10, 240 * 12 + 1, 240 * 25]                               # before any H4 trade: none; then buys only; then sells only


def test_more_money_needs_more_r_a_year_and_no_fewer_e8_passes():
    b = dict(total_r=193.8, years=18); g = dict(total_r=264.6, years=18)
    assert S.more_money(b, g, dict(passed=179), dict(passed=179)) and not S.more_money(b, g, dict(passed=179), dict(passed=128))
    assert not S.more_money(b, dict(total_r=150.0, years=18), dict(passed=179), dict(passed=186))
    assert S.TFS == ("1h", "30min", "15min", "5min") and S.E8_RISKS == (0.50, 0.25)


def test_committed_enlarged_list_has_the_h1_trades_and_a_deeper_worst_drop():
    t = pd.read_csv(ROOT / "research" / "validation" / "scalp-trend-enlarged-trades-2009-2026.csv", parse_dates=["t_in"])
    assert len(t) == 2846 and set(t.strategy) == {"fresh_v long 12h", "Donchian H4", "Donchian 1h with H4 trend"} and (t.strategy == "Donchian 1h with H4 trend").sum() == 1495
    eq = t.r.cumsum(); assert abs(t.r.mean() - 0.093) < 0.002 and 55 < (eq.cummax() - eq).max() < 65
