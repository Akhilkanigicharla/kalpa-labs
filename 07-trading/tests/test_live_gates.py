"""A384: gate-aware simulator: a gate cancels a resting limit, a limit through the market is rejected, live data adds up."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research" / "validation"))
import live_gates as L  # noqa: E402

FAR = np.array([10 ** 12], np.int64)


def _market(dip_at=300, dip=99.0, n=600):
    mt = np.arange(n, dtype=np.int64) * 60
    p = np.full(n, 100.0); p[dip_at:dip_at + 5] = dip; p[dip_at + 5:] = 103.0
    return mt, p.copy(), p + 0.01, p - 0.01, p.copy()


def _one(gs, ge, level=99.5, t0=600, market=None, spread=0.0, cs=None):
    mt, mo, mh, ml, mc = market or _market()
    a = lambda x: np.array([x], dtype=float)
    return L._sim(mt, mo, mh, ml, mc, np.array([t0], np.int64), a(level), a(98.0), a(102.5), True, gs, ge, gs if cs is None else cs, 3600, 20 * 3600, 48 * 3600, 1e12, spread)


def test_buy_limit_fills_on_the_dip_and_reaches_target_when_no_gate_closes():
    zi, fi, xi, en, xp, placed, cancelled = _one(FAR, FAR + 1)
    assert (len(zi), fi[0], en[0], xp[0], placed, cancelled) == (1, 300, 99.0, 103.0, 1, 0)      # gaps fill at the open, entry and exit


def test_a_gate_closing_before_the_dip_cancels_the_resting_order():
    gs = np.array([200 * 60], np.int64); ge = gs + 15 * 60
    zi, fi, xi, en, xp, placed, cancelled = _one(gs, ge)
    assert (len(zi), placed, cancelled) == (0, 1, 1)


def test_keep_rule_lets_the_order_rest_through_a_soft_gate():
    gs = np.array([200 * 60], np.int64); ge = gs + 15 * 60
    zi, fi, xi, en, xp, placed, cancelled = _one(gs, ge, cs=FAR)      # only a far-off weekend would cancel it
    assert (len(zi), fi[0], cancelled) == (1, 300, 0)


def test_setup_during_a_shut_gate_waits_for_it_to_open_or_is_dropped():
    gs = np.array([5 * 60], np.int64)
    assert len(_one(gs, gs + 30 * 60)[0]) == 1                    # gate opens 25 min after the bar close: still the last closed bar
    assert _one(gs, gs + 120 * 60)[5] == 0                        # gate opens after the next bar has closed: never placed


def test_limit_already_through_the_market_is_rejected_and_spread_delays_a_buy_fill():
    assert _one(FAR, FAR + 1, level=100.5)[5] == 0                # buy limit above the market: MT5 rejects it
    assert len(_one(FAR, FAR + 1, level=99.0, spread=0.2)[0]) == 0 and len(_one(FAR, FAR + 1, level=99.0)[0]) == 1   # bid 98.99, ask 99.19


def test_extra_news_dates_for_december_2026_and_the_live_trades_add_up():
    e = L.extra_events(pd.Timestamp("2026-12-01"), pd.Timestamp("2026-12-31"))
    assert list(e) == [pd.Timestamp("2026-12-01 15:00"), pd.Timestamp("2026-12-02 13:15"), pd.Timestamp("2026-12-03 15:00")]
    assert len(L.LIVE) == 9 and round(sum(x[-1] for x in L.LIVE), 2) == -22.19
    assert all(round((x[6] - x[2]) * (1 if x[0] in ("m0", "m1", "m4") else -1), 2) == x[7] for x in L.LIVE)   # 0.01 lot: USD = price move
