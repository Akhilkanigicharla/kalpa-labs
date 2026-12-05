"""A398: the 67% win-rate push: break-even maths, choice rule, preset and the week's trade list."""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import brain_win67 as V  # noqa: E402

PRESETS = ROOT / "ea" / "phase5" / "presets"


def _kv(name):
    return dict(l.split("=", 1) for l in (PRESETS / name).read_text().splitlines() if "=" in l and not l.startswith(";"))


def test_breakeven_win_rate_rises_as_the_target_gets_nearer():
    assert [round(V.breakeven(t), 3) for t in (1.0, 0.5, 0.4, 0.3, 0.25)] == [0.5, 0.667, 0.714, 0.769, 0.8]
    assert V.RUNS == {"target 0.4R, top 30%": (0.4, 0.70), "target 0.3R, top 30%": (0.3, 0.70), "target 0.25R, top 30%": (0.25, 0.70), "target 0.5R, top 10%": (0.5, 0.90)}
    mix = (ROOT / "ea" / "phase5" / "EA_XAUUSD" / "Execution" / "CMixEngine.mqh").read_text()
    assert "double rr_t = MathMax(0.25, MathMin(5.0, inp_MixTargetR));" in mix                    # the EA accepts targets down to 0.25R


def test_choice_is_the_best_average_r_among_runs_at_67_percent_or_more():
    res = {"a": dict(win=0.657, r=-0.071), "b": dict(win=0.707, r=-0.072), "c": dict(win=0.734, r=-0.074), "d": dict(win=0.618, r=-0.059)}
    assert V.choose(res) == "b"
    assert V.choose({"a": dict(win=0.669, r=0.5)}) is None


def test_win67_preset_is_the_brain_preset_with_only_the_target_changed():
    base, win = _kv("Demo_Brain_10K.set"), _kv("Demo_Brain_10K_win67.set")
    assert win["inp_MixTargetR"] == "0.3"
    assert {k: v for k, v in win.items() if k != "inp_MixTargetR"} == {k: v for k, v in base.items() if k != "inp_MixTargetR"}
    head = (PRESETS / "Demo_Brain_10K_win67.set").read_text().splitlines()
    assert "NOT production grade" in head[0] and "DEMO account only" in head[0] and "76.9%" in head[3]


def test_week_list_adds_up_and_every_trade_has_the_0_3r_target():
    w = pd.read_csv(V.WEEK_CSV)
    assert len(w) == 139 and int((w.r > 0).sum()) == 98 and abs(w.usd_001.sum() + 90.59) < 0.01
    assert w.t_in.min() >= "2026-11-30" and w.t_in.max() < "2026-12-05" and (w.t_out >= w.t_in).all()
    buy = w.side == "buy"; risk = (w.entry - w.stop).where(buy, w.stop - w.entry); gain = (w.target - w.entry).where(buy, w.entry - w.target)
    assert (risk > 0).all() and ((gain / risk).sub(0.3).abs() < 0.02).all()
    pnl = (w.exit - w.entry).where(buy, w.entry - w.exit)
    assert (pnl - w.usd_001).abs().max() < 0.011 and ((w.r > 0) == (w.usd_001 > 0)).all()
