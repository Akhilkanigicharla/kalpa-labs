"""A378: the re-test of Akhil's own bots keeps to its pre-registered plan (13 runs, one pass rule)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import own_bots_retest as O  # noqa: E402

GOOD = dict(trades=400, first_half_avg_r=0.06, second_half_avg_r=0.07, avg_r_2x_cost=0.01,
            profit_usd=900.0, random_avg_profit_usd=-100.0)


def test_thirteen_runs_with_unique_labels_on_the_bots_own_timeframes():
    labels = [O.label(*r) for r in O.RUNS]
    assert len(labels) == 13 and len(set(labels)) == 13
    assert {tf for _, tf, _ in O.RUNS} == {"5min", "15min", "1h"}
    assert all(name in O.D.STRATEGIES for name, _, _ in O.RUNS)


def test_pass_rule_needs_every_condition():
    assert O.passes(GOOD)
    for k, bad in (("trades", 299), ("first_half_avg_r", 0.04), ("second_half_avg_r", -0.2),
                   ("avg_r_2x_cost", 0.0), ("profit_usd", -200.0), ("random_avg_profit_usd", None)):
        assert not O.passes({**GOOD, k: bad}), k


def test_wakawaka_is_never_part_of_the_runs():
    assert not any("waka" in name for name, _, _ in O.RUNS)
