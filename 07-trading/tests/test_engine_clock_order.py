"""b7 engine check (4 Dec 2026): on data with no edge, a simulator must not make money.
The clock-order simulator (first zone touched gets the trade, as the live EA's limit orders do) must average
about 0R; the old order (earliest-known zone wins, other touched zones dropped afterwards) shows the fake edge."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))
import engine_check as E  # noqa: E402
import tf_ladder as T  # noqa: E402


def _random_walk_h1(seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    p = 1500.0 + np.cumsum(rng.normal(0.0, 0.35, 1_200_000))          # one step a minute, no drift
    s = pd.Series(p, index=pd.date_range("2015-01-01", periods=len(p), freq="1min"))
    x = s.resample("1h").agg(["first", "max", "min", "last"])
    x.columns = ["open", "high", "low", "close"]
    return x


def test_clock_order_makes_nothing_on_a_random_walk():
    for side in ("long", "short"):
        d = E.oriented(_random_walk_h1(7), side)
        z = T.zones_for(d)
        clock = E.run(d, z, "1h", side, True, 0.0)
        old = E.run(d, z, "1h", side, False, 0.0)
        assert len(clock) > 800
        assert abs(clock.r.mean()) < 0.12, f"{side}: clock-order engine shows an edge on a random walk"
        assert old.r.mean() > clock.r.mean() + 0.10, f"{side}: the old order no longer shows its known bias"
