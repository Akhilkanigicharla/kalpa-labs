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


def test_ea_order_makes_nothing_on_a_random_walk_and_ignores_zones_while_an_order_is_pending():
    """A376: EA order = one pending limit per strategy; zones that appear while it waits are ignored."""
    import ea_order as EO
    for setup in ("fresh_v", "qm"):
        d = EO.oriented(_random_walk_h1(11), "long")
        z = EO.zones(d, setup)
        assert len(np.unique(z[0])) == len(z[0])                      # at most one zone per bar, as the EA takes
        t = EO.run(d, z, "1h", "long", 0.0)
        assert len(t) > 150 and abs(t.r.mean()) < 0.15, setup
    n = 60
    h = np.full(n, 101.0); lo = np.full(n, 100.5); c = np.full(n, 100.8); o = np.full(n, 100.8)
    lo[8] = 99.0                                                      # only bar 8 trades down to 99.5
    zk = np.array([2, 5], dtype=np.int64)                             # zone A known at bar 2 (never fills), zone B at bar 5
    top = np.array([90.0, 99.5]); stop = np.array([89.0, 98.0])
    eb, *_ = EO._sim_ea(h, lo, c, o, zk, top, stop, 20, 48, 2.0)
    assert len(eb) == 0                                               # B is ignored: A's order was still pending at bar 5
    eb, *_ = T._simulate(h, lo, c, o, zk, top, stop, 20, 48, 2.0, 0)
    assert list(eb) == [8]                                            # the old order trades B with hindsight that A never filled
