"""A396: the 60% win-rate setting of the scalping brain: choice rule, production rule, preset and the week's trade list."""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import brain_win60 as W  # noqa: E402

PRESETS = ROOT / "ea" / "phase5" / "presets"


def _kv(name):
    return dict(l.split("=", 1) for l in (PRESETS / name).read_text().splitlines() if "=" in l and not l.startswith(";"))


def test_choice_is_the_largest_target_at_60_percent_or_more():
    assert W.choose({0.7: 0.545, 0.6: 0.577, 0.5: 0.614}) == 0.5
    assert W.choose({0.7: 0.61, 0.6: 0.63, 0.5: 0.66}) == 0.7
    assert W.choose({0.7: 0.5, 0.6: 0.55, 0.5: 0.599}) is None and W.TARGETS == (0.7, 0.6, 0.5)


def test_production_rule_needs_both_halves_and_the_last_two_years_above_zero():
    good = dict(r_h1=0.02, r_h2=0.01, last2y=dict(usd=5.0))
    assert W.production(good)
    for bad in (dict(good, r_h1=-0.01), dict(good, r_h2=0.0), dict(good, last2y=dict(usd=-1.0)), dict(good, r_h1=None)):
        assert not W.production(bad)


def test_win60_preset_is_the_brain_preset_with_only_the_target_changed():
    base, win = _kv("Demo_Brain_10K.set"), _kv("Demo_Brain_10K_win60.set")
    assert win["inp_MixTargetR"] == "0.5" and base["inp_MixTargetR"] == "1.0"
    assert {k: v for k, v in win.items() if k != "inp_MixTargetR"} == {k: v for k, v in base.items() if k != "inp_MixTargetR"}
    head = (PRESETS / "Demo_Brain_10K_win60.set").read_text().splitlines()[0]
    assert "NOT production grade" in head and "DEMO account only" in head


def test_week_list_adds_up_and_every_trade_has_the_half_r_target():
    w = pd.read_csv(W.WEEK_CSV)
    assert len(w) == 131 and int((w.r > 0).sum()) == 81 and abs(w.usd_001.sum() + 60.17) < 0.01
    assert w.t_in.min() >= "2026-11-30" and w.t_in.max() < "2026-12-05" and (w.t_out >= w.t_in).all()
    buy = w.side == "buy"; risk = (w.entry - w.stop).where(buy, w.stop - w.entry); gain = (w.target - w.entry).where(buy, w.entry - w.target)
    assert (risk > 0).all() and (gain > 0).all()
    assert ((gain / risk).sub(0.5).abs() < 0.02).all()                           # target distance = half the stop distance (sells are mirrored in 1/price, so not exact)
    pnl = (w.exit - w.entry).where(buy, w.entry - w.exit)
    assert (pnl - w.usd_001).abs().max() < 0.011 and ((w.r > 0) == (w.usd_001 > 0)).all()
