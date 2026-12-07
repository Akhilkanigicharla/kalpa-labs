"""A442: the ML gate and sizing used by research/integrated_brain.py."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import integrated_brain as I  # noqa: E402

T = pd.DataFrame(dict(strategy=["X 5min entry, H4 exit", "Donchian H4", "Williams", "X 15min entry, H4 exit"],
                      t_in=pd.to_datetime(["2020-01-02 10:00:30", "2020-01-02 11:00:00", "2020-01-02 12:00:00", "2020-01-02 13:00:00"]),
                      w=1.0))


def test_attach_matches_by_strategy_and_minute():
    s = pd.DataFrame(dict(strategy=["X 5min entry, H4 exit"], key=pd.to_datetime(["2020-01-02 10:00:00"]), p=[0.4], b=[0.5]))
    t = I.attach(T, s)
    assert t.p.notna().sum() == 1 and t.loc[t.strategy == "Williams", "p"].isna().all()


def test_gate_lower_drops_only_weak_lower_timeframe_trades():
    t = T.assign(p=[0.40, 0.40, None, 0.60], b=[0.5, 0.5, None, 0.5])
    lower = I.gate(t, "lower"); every = I.gate(t, "all")
    assert list(lower.strategy) == ["Donchian H4", "Williams", "X 15min entry, H4 exit"]
    assert list(every.strategy) == ["Williams", "X 15min entry, H4 exit"]


def test_size_is_capped_and_leaves_unscored_trades_alone():
    t = I.size(T.assign(p=[0.10, 0.90, None, 0.50], b=[0.5, 0.5, None, 0.5]))
    assert list(t.w.round(3)) == [0.5, 1.5, 1.0, 1.0]


def test_pass_rule_needs_both_halves():
    b0 = (dict(lost=4, mean_paid=100.0), (90.0, 110.0))
    assert I.judge(dict(lost=4, mean_paid=120.0), (95.0, 145.0), *b0)
    assert not I.judge(dict(lost=4, mean_paid=120.0), (80.0, 160.0), *b0)
    assert not I.judge(dict(lost=5, mean_paid=200.0), (150.0, 250.0), *b0)
