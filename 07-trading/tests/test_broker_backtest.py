"""A388: broker-data backtest helpers: worst drop, frozen settings, and the server-clock loader."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research" / "validation"))
import broker_backtest as B  # noqa: E402


def test_worst_drop_is_the_largest_peak_to_valley_fall():
    assert B.worst_drop(pd.Series([2.0, -1.0, -1.0, -1.0, 2.0, -1.0])) == 3.0
    assert B.worst_drop(pd.Series([1.0, 1.0])) == 0.0 and B.worst_drop(pd.Series([-1.0, -1.0])) == 2.0 and B.worst_drop(pd.Series([], dtype=float)) == 0.0


def test_settings_are_the_three_frozen_targets_and_the_holdout_ends_before_2009():
    assert B.TARGETS == (2.0, 1.0, 0.75) and B.PERIODS["2004-2008 (holdout)"] == ("2004-01-01", "2009-01-01")
    assert B.STRESS == dict(spread=0.40, cost=0.20)


def test_a_file_already_on_the_server_clock_is_not_shifted_again(tmp_path):
    t = pd.to_datetime(["2026-07-06 01:00", "2026-07-06 01:05", "2026-12-01 02:00"])          # summer and winter stamps
    p = tmp_path / "bars.parquet"
    pd.DataFrame(dict(time_srv=t, open=[1.0, 2, 3], high=[1.0, 2, 3], low=[1.0, 2, 3], close=[1.0, 2, 3])).to_parquet(p, index=False)
    m = B.L.load(str(p))
    assert list(m.index) == list(t) and list(m.columns) == ["open", "high", "low", "close"]
