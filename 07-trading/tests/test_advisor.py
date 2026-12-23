"""A556 shadow advisory desk: trade pairing, +1R check and scoring (no lightgbm needed)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import advisor as A  # noqa: E402

LOG = """[INFO]     2026.12.22 13:05:01 [MIX         ] Pullback M15 BUY market lot=0.02 sl=4170.50 tp=4180.00 ok=1 rc=10009
[INFO]     2026.12.22 14:05:00 [MIX         ] Donchian M30 ML p=0.300 base=0.350 -> skip
[INFO]     2026.12.22 15:40:00 [MIX         ] Pullback M15 closed pnl=-20.00 R=-1.00
[INFO]     2026.12.21 15:40:00 [MIX         ] Old closed pnl=50.00 R=2.00
"""


def _bars(start, n, freq, step):
    idx = pd.date_range(start, periods=n, freq=freq); c = 4000 + np.cumsum(np.full(n, step))
    return pd.DataFrame(dict(open=c, high=c + 1, low=c - 1, close=c), index=idx)


def test_pairs_opens_and_closes_in_utc():
    t, skips = A.trades_from_log(LOG)
    assert len(t) == 1 and t.setup[0] == "Pullback M15" and t.side[0] == 1
    assert t.t_in[0] == pd.Timestamp("2026-12-22 11:05:01")                       # server UTC+2 -> UTC
    assert abs(t.dist[0] - 10.0) < 1e-9                                             # $20 / 1R / (0.02 lot x 100 oz)
    assert skips["ml_skip"] == 1


def test_reached_1r_and_scores():
    t = pd.Series(dict(t_in=pd.Timestamp("2026-12-22 11:05"), t_out=pd.Timestamp("2026-12-22 13:40"), side=1, dist=3.0))
    up = _bars("2026-12-22 11:00", 40, "5min", 0.5)
    sell = t.copy(); sell["side"] = -1
    assert A.reached_1r(t, up) is True and A.reached_1r(sell, up) is False
    assert A.score("skip", -1.0, None) == 1.0 and A.score("size down", 2.0, None) == -1.0
    assert A.score("quick profit", -1.0, True) == 2.0 and A.score("quick profit", -1.0, False) == 0.0 and A.score("take", 3, True) == 0


def test_run_uses_closed_hours_only():
    h = _bars("2026-09-01", 2600, "1h", 0.1)
    m5 = _bars("2026-12-22 10:00", 60, "5min", -0.5)
    res = A.run(LOG, h, m5)
    row = res["rows"][0]
    assert row["advice"]["top-down"]["action"] == "take"                            # rising market, buy trade
    assert res["desk"]["n"] == 1 and "R&D advisory desk" in A.markdown(res)
