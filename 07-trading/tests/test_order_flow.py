"""A436: tick -> minute order-flow proxies and entry features use only data before the entry minute."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import order_flow as O  # noqa: E402


def test_server_time_is_new_york_plus_seven_in_winter_and_summer():
    s = O.to_server(pd.Series(pd.to_datetime(["2024-01-10 14:30", "2024-07-10 13:30"])))
    assert list(s.dt.strftime("%H:%M")) == ["16:30", "16:30"]          # 09:30 New York both times -> 16:30 server


def test_minute_bars_delta_imbalance_and_count():
    t = pd.DataFrame(dict(timestamp=pd.to_datetime(["2024-01-10 14:30:01", "2024-01-10 14:30:20", "2024-01-10 14:30:40", "2024-01-10 14:31:05"]),
                          bid_price=[100.0, 100.1, 100.0, 100.2], ask_price=[100.2, 100.3, 100.2, 100.4], bid_volume=[3.0, 1.0, 1.0, 2.0], ask_volume=[1.0, 1.0, 3.0, 2.0]))
    b = O.minute_bars(t)
    assert list(b.n) == [3, 1] and list(b.delta) == [0.0, 1.0] and abs(b.imb.iat[0] - (0.5 + 0 - 0.5) / 3) < 1e-12 and abs(b.spread.iat[0] - 0.2) < 1e-9


def test_entry_features_ignore_the_entry_minute_and_after():
    idx = pd.date_range("2024-01-01", periods=60 * 24 * 30, freq="1min"); rng = np.random.default_rng(1)
    of = pd.DataFrame(dict(n=rng.integers(1, 9, len(idx)), delta=rng.integers(-3, 4, len(idx)).astype(float), imb=rng.uniform(-1, 1, len(idx)), spread=0.2), index=idx)
    t_in = np.array([idx[30000], idx[35000]]).astype("datetime64[ns]"); a = O.at_entry(of, t_in, np.array([1.0, -1.0]))
    of2 = of.copy(); of2.loc[of2.index >= idx[30000], ["delta", "imb"]] *= -5; b = O.at_entry(of2, t_in[:1], np.array([1.0]))
    assert np.allclose(a.iloc[0, :3].values, b.iloc[0, :3].values)
    lo = 30000 - 60; assert abs(a.of_delta60.iat[0] - of.delta.values[lo:30000].sum() / of.n.values[lo:30000].sum()) < 1e-12
