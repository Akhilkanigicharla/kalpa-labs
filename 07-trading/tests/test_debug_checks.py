"""A389: the two EA rules that kept the live bot from taking backtested trades, as arithmetic."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import debug_checks as D  # noqa: E402


def test_sizing_cap_and_friday_gap_rule():
    assert D.size_cap(0.45) == 67.5 and D.size_cap(0.80) == 120.0
    assert not D.friday_closes(3739.0, 1.5) and D.friday_closes(4433.0, 1.5)       # $140 against $150; $166 against $150
    assert not D.friday_closes(5500.0, 2.5)                                        # $206 against $250


def test_weekend_crossing_uses_friday_22_server_time():
    ts = pd.Timestamp
    assert D.crosses_weekend(ts("2026-12-03 10:00"), ts("2026-12-07 09:00"))
    assert not D.crosses_weekend(ts("2026-11-30 10:00"), ts("2026-12-04 21:00"))


def test_2026_setups_were_mostly_too_wide_for_the_old_demo_risk_setting():
    t = D.table()
    assert t.loc[2026, "skipped_at_045"] >= 0.5 and t.loc[2026, "skipped_at_080"] <= 0.1
    assert t.loc[2019:2024, "skipped_at_045"].max() == 0.0                         # the old setting was fine while gold was cheaper
    assert t.loc[2026, "friday_closed_at_15"] > 0.3 and t.loc[2026, "friday_closed_at_25"] == 0.0
