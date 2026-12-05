"""A249 tests: long/flat runner charges one buy and one sell per trade, never looks ahead, the rule
machine enters/exits/stops as stated, and the funnel runs end to end on synthetic data."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import a249_playlist as P  # noqa: E402
from src import costs, data  # noqa: E402


def _close(vals):
    return pd.Series(vals, index=pd.bdate_range("2020-01-01", periods=len(vals)), dtype=float)


def test_no_lookahead_and_costs_once_per_side():
    c = _close([100, 100, 110, 110, 110, 100])
    w = _close([0, 1, 1, 0, 0, 0])          # signal on day 1, out on day 3
    r, held, n = P.run_long_flat(c, w)
    assert list(held) == [0, 0, 1, 1, 0, 0]   # held from day 2: the +10% on day 2 is caught, signal day itself is not
    assert n == 1
    buy, sell = costs.delivery_side_rates()
    gross = held * c.pct_change().fillna(0)
    paid = float((gross - r).sum())
    assert paid == pytest.approx(buy + sell + costs.rate("dp_per_scrip_sell") / 100_000)


def test_rejects_delay_zero_and_free_trading():
    c = _close([1, 2, 3])
    with pytest.raises(ValueError):
        P.run_long_flat(c, c * 0, delay=0)
    with pytest.raises(ValueError):
        P.run_long_flat(c, c * 0, cost_mult=0)


def test_hold_exit_stop_and_max_days():
    c = _close([10, 9, 9.5, 11, 12, 8, 7])
    e = c < 9.6                               # true on days 1, 2 (and 5, 6)
    x = c > 10.5
    assert list(P.hold(e, x, c)) == [0, 1, 1, 0, 0, 1, 1]
    stop = c - 0.5                            # stop fixed at entry close - 0.5 = 8.5: day 5 (8) stops out
    assert list(P.hold(e & (c.index == c.index[1]), x * False, c, stop=stop)) == [0, 1, 1, 1, 1, 0, 0]
    assert list(P.hold(e, x * False, c, max_days=2)) == [0, 1, 1, 0, 0, 1, 1]


def test_indicators_use_past_only():
    df = data.synthetic_prices(400, seed=3)
    full = P.rsi(df["close"], 14)
    cut = P.rsi(df["close"].iloc[:300], 14)
    assert np.allclose(full.iloc[:300].dropna(), cut.dropna())
    a = P.adx(df, 14).dropna()
    assert ((a >= 0) & (a <= 100)).all()


def test_every_idea_runs_on_synthetic_data():
    frames = {e: data.synthetic_prices(1500, seed=i) for i, e in enumerate(P.ETFS)}
    for name in P.IDEAS:
        rep = P.run_idea(name, frames, random_draws=20)
        assert rep["stages"]["variants"] == 4 * len(P.IDEAS[name]["grid"])
        assert 0 <= rep["best_vs_random_pct"] <= 100
        assert "Verdict" in P.report_md(name, P.IDEAS[name], rep, "synthetic")


def test_hold_trail_take_profit_and_reentry():
    c = _close([100, 100, 105, 116, 110, 100, 100, 95, 85])
    e = _close([1, 0, 0, 0, 0, 1, 0, 0, 0]).astype(bool)
    # in at 100; take-profit 15% hits at 116; second entry at 100, 10% trail from peak 100 hits at 85
    assert list(P.hold_trail(e, c, trail=0.10, tp=0.15)) == [1, 1, 1, 0, 0, 1, 1, 1, 0]
