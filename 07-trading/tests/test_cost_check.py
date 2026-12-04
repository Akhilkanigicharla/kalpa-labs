"""A361: cost helpers of research/validation/cost_check.py (no market data needed)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research" / "validation"))
import cost_check as C  # noqa: E402


def test_split_keeps_model_at_one_dollar():
    assert C.split(1.00) == (0.40, 0.30)          # today's model: $0.40 + 2 x $0.30 = $1.00 round trip
    s, x = C.split(2.00)
    assert s + 2 * x == pytest.approx(2.00)


def test_all_in_adds_commission_and_slippage():
    assert C.all_in(0.46) == pytest.approx(0.52)                 # $0.46 spread + $6/lot over 100 oz
    assert C.all_in(0.80, slip_per_side=0.10) == pytest.approx(1.06)
    assert C.all_in(0.30, commission_per_lot_rt=0) == pytest.approx(0.30)


@pytest.mark.parametrize("bad", [dict(spread=-0.1), dict(spread=0.3, slip_per_side=-1), dict(spread=0.3, oz_per_lot=0)])
def test_all_in_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        C.all_in(**bad)


def test_split_rejects_negative():
    with pytest.raises(ValueError):
        C.split(-0.01)


def test_verdict_needs_profit_and_floor_clear():
    assert C.verdict(dict(net=5093, low_eq=9316)) == "OK"
    assert C.verdict(dict(net=-723, low_eq=9277)) == "FAIL"
    assert C.verdict(dict(net=100, low_eq=9300)) == "FAIL"       # touching the floor is a stop
