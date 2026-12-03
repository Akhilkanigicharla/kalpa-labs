"""A297: pick rule + young-ETF gate refusal. No network."""
import pandas as pd

from research import momentum_etf_a297 as M


def _row(sym, cost, traded):
    return {"symbol": sym, "first_year_cost": cost, "traded_rs": traded}


def test_pick_is_cheapest_among_liquid():
    rows = [_row("A", 0.4, 1e6), _row("B", 0.5, 3e6), _row("C", 0.7, 9e6)]
    assert M.pick(rows)["symbol"] == "B"          # A is cheaper but too thin
    assert M.pick([_row("A", 0.4, 1e6)]) is None


def test_first_year_cost_adds_spread():
    assert abs(M.first_year_cost(0.30, 13.2) - 0.432) < 1e-9


def test_young_etf_is_rejected_without_logging_a_trial(tmp_path, monkeypatch):
    called = []
    monkeypatch.setattr(M.trials, "log_trial", lambda *a, **k: called.append(a))
    close = pd.Series(range(1, 501), dtype=float)
    out = M.run_gate("X", close, basket={}, hyp="H")
    assert all(v["verdict"] == "rejected" and "too young" in v["why"] for v in out.values())
    assert called == []
