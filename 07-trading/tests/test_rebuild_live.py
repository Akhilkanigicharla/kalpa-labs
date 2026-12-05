"""A386: selection in the live-matched simulator keeps to its registered grid and pass rule."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research" / "validation"))
import rebuild_live as R  # noqa: E402

GOOD = dict(trades=634, r_h1=0.14, r_h2=0.12, r_stress=0.085)      # fresh_v long 12h as measured


def test_grid_is_28_streams_plus_8_slow_reruns():
    assert len(R.TFS) * 2 * 2 == 28 and len(R.SLOW) * 2 * 2 == 8 and R.STRESS == dict(spread=0.40, cost=0.20)


def test_pass_needs_both_halves_the_stress_cost_and_enough_trades():
    assert R.passes(GOOD)
    assert not R.passes({**GOOD, "trades": 299}) and not R.passes({**GOOD, "r_h1": 0.049})
    assert not R.passes({**GOOD, "r_h2": -0.01}) and not R.passes({**GOOD, "r_stress": 0.0})
    assert not R.passes(dict(trades=6394, r_h1=-0.03, r_h2=-0.02, r_stress=-0.06))      # fresh_v long 1h, the busiest live stream
