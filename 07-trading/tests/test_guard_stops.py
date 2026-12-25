"""Focused unit tests for LiveGuard stop validation and open-order daily lock."""
import math
from datetime import datetime

from src import risk
from src.livetrade import broker as brk
from src.livetrade.guard import IST, GuardConfig, LiveGuard

MON_10 = datetime(2026, 11, 9, 10, 0, tzinfo=IST)


def test_guard_rejects_nonfinite_zero_and_negative_stops(tmp_path):
    fb = brk.FakeBroker(prices={"NIFTYBEES": 100.0}, slippage_bps=0)
    g = LiveGuard(fb, risk.RiskBook(pot=5_000.0), GuardConfig(capital=5_000.0, kill_file=tmp_path / "KILL"), clock=lambda: MON_10)
    for bad in (None, math.nan, math.inf, -math.inf, 0.0, -5.0, 100.0, 101.0):
        assert "no_stop" in g.submit(brk.OrderRequest("NIFTYBEES", "buy", 1, stop_price=bad)).reasons


def test_guard_open_order_locks_day_but_rejected_does_not(tmp_path):
    class StubBroker(brk.FakeBroker):
        def __init__(self, status):
            super().__init__(prices={"NIFTYBEES": 100.0}, slippage_bps=0)
            self._status = status

        def place_order(self, req):
            return brk.OrderResult("o1", self._status, 0, 0.0, 0.0, self._status)

    gp = LiveGuard(StubBroker("open"), risk.RiskBook(pot=5_000.0), GuardConfig(capital=5_000.0, kill_file=tmp_path / "KILL"), clock=lambda: MON_10)
    assert gp.submit(brk.OrderRequest("NIFTYBEES", "buy", 1, stop_price=95.0)).result.status == "open"
    assert "one_trade_per_day" in gp.submit(brk.OrderRequest("NIFTYBEES", "buy", 1, stop_price=95.0)).reasons
    gr = LiveGuard(StubBroker("rejected"), risk.RiskBook(pot=5_000.0), GuardConfig(capital=5_000.0, kill_file=tmp_path / "KILL"), clock=lambda: MON_10)
    assert gr.submit(brk.OrderRequest("NIFTYBEES", "buy", 1, stop_price=95.0)).result.status == "rejected"
    assert "one_trade_per_day" not in gr.check(brk.OrderRequest("NIFTYBEES", "buy", 1, stop_price=95.0))
