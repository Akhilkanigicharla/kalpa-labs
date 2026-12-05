"""A390: the week re-test list is internally consistent and uses the debugged presets' limits."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research" / "validation"))
import week_retest as W  # noqa: E402


def test_settings_match_the_a389_presets():
    assert W.MAX_STOP == 120.0 and W.TF == "12h" and W.IST == pd.Timedelta("3h30min")


def test_saved_list_adds_up():
    t = pd.read_csv(W.CSV)
    assert set(t.setting) == {"2R", "1R"} and (t.stop_usd - (t.entry - t.stop)).abs().max() < 0.011
    rr = t.setting.str.rstrip("R").astype(float)
    assert ((t.target - (t.entry + rr * (t.entry - t.stop))).abs() < 0.035).all()     # prices are rounded to cents after the sum
    tr = t[t.status == "TRADE"]
    assert len(tr) == 2 and (tr.stop_usd <= W.MAX_STOP).all()
    assert ((tr.usd_at_001_lot - (tr.exit - tr.entry_fill)).abs() < 0.011).all()        # 0.01 lot: USD = price move
    closed = tr[tr.result == "target"]
    assert len(closed) == 1 and abs(closed.exit.iloc[0] - closed.target.iloc[0]) < 0.011
