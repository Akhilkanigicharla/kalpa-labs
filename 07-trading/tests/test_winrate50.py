"""A387: 50% win-rate grid in the live-matched simulator: registered grid, and winning often is not enough to pass."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research" / "validation"))
import winrate50 as W  # noqa: E402


def test_grid_is_56_runs():
    assert len(W.TFS) * 2 * len(W.TARGETS) == 56 and W.TFS[0] == "5min" and W.STRESS == dict(spread=0.40, cost=0.20)


def test_pass_needs_more_than_half_winners_and_profit_in_both_halves_and_under_stress():
    win54 = dict(win=0.541, r_h1=0.018, r_h2=0.15, r_stress=0.051)                 # fresh_v long 12h at 1R, as measured
    assert W.passes(win54)
    assert not W.passes(dict(win=0.404, r_h1=0.126, r_h2=0.204, r_stress=0.12))    # 2R: profitable but wins 40%
    assert not W.passes(dict(win=0.538, r_h1=-0.22, r_h2=-0.163, r_stress=-0.519)) # all timeframes at 0.5R: wins 54%, loses
    assert not W.passes({**win54, "r_stress": -0.01}) and not W.passes({**win54, "r_h1": 0.0})
