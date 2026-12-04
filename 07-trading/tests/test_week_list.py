"""A383: the week list shows real prices, the right exit reason and minute-level times for buys and sells."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research" / "validation"))
import week_list as W  # noqa: E402


def _m1(price_at):
    idx = pd.date_range("2026-12-02 08:00", "2026-12-02 15:59", freq="1min")
    p = np.array([price_at(t) for t in idx], dtype=float)
    return pd.DataFrame(dict(open=p, high=p + 0.05, low=p - 0.05, close=p), index=idx)


def _d():
    return pd.DataFrame(dict(close=[1.0, 1.0]), index=pd.to_datetime(["2026-12-02 15:00", "2026-12-02 16:00"]))


def test_buy_trade_times_prices_and_result():
    def px(t):                                   # falls to 100 at 10:17, reaches 104 at 12:31
        if t < pd.Timestamp("2026-12-02 10:17"): return 101.0
        if t < pd.Timestamp("2026-12-02 12:31"): return 100.0
        return 104.0
    t = pd.DataFrame(dict(t_in=[pd.Timestamp("2026-12-02 10:00")], t_out=[pd.Timestamp("2026-12-02 12:00")], entry=[100.0], stop=[98.0], exit=[104.0], r=[1.8]))
    x = W.describe(t, _d(), _m1(px), "1h", "long", 2.0, "fresh_v long 1h").iloc[0]
    assert (x.side, x.result, x.entry, x.stop, x.target, x.exit) == ("buy", "target", 100.0, 98.0, 104.0, 104.0)
    assert x.entry_server == pd.Timestamp("2026-12-02 10:17") and x.exit_server == pd.Timestamp("2026-12-02 12:31")
    assert x.usd_per_001_lot == 3.6 and x.entry_ist == x.entry_server - pd.Timedelta("2h") + W.IST      # server = UTC+2 in December


def test_sell_trade_is_shown_in_real_prices_with_a_stop_above():
    def px(t):                                   # rises to 100 at 09:05, back up to 102 at 11:40
        if t < pd.Timestamp("2026-12-02 09:05"): return 99.0
        if t < pd.Timestamp("2026-12-02 11:40"): return 100.0
        return 102.0
    t = pd.DataFrame(dict(t_in=[pd.Timestamp("2026-12-02 09:00")], t_out=[pd.Timestamp("2026-12-02 11:00")], entry=[1 / 100.0], stop=[1 / 102.0], exit=[1 / 102.0], r=[-1.0]))
    x = W.describe(t, _d(), _m1(px), "1h", "short", 2.0, "fresh_v short 1h").iloc[0]
    assert (x.side, x.result, x.entry, x.stop) == ("sell", "stop", 100.0, 102.0) and x.target < 100.0
    assert x.entry_server == pd.Timestamp("2026-12-02 09:05") and x.exit_server == pd.Timestamp("2026-12-02 11:40")
    assert x.usd_per_001_lot == -2.4


def test_frozen_stream_lists_match_the_live_weights():
    import rebuild as R
    limit = {k for k in R.LIVE_W if not k.startswith("EA+MSNR")}
    assert {f"{s} {sd} {tf}" for s, sd, tf in W.OLD_MIX} == limit and W.REBUILT == [("fresh_v", "long", "12h")]
