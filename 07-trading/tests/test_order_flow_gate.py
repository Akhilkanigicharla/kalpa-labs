"""A444: the trial uses only lower-timeframe trades inside the tick-data range."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import all_tf_firms as A  # noqa: E402
import order_flow as O  # noqa: E402
import order_flow_gate as G  # noqa: E402


def test_lower_trades_only_lower_timeframes_in_tick_range():
    of = pd.DataFrame(index=pd.to_datetime(["2021-06-01", "2022-06-01"]))
    t = G.lower_trades(of)
    assert len(t) > 0 and t.strategy.isin(A.LOWER).all()
    assert t.t_in.min() >= pd.Timestamp(O.START) and t.t_in.max() <= pd.Timestamp("2022-06-01")
