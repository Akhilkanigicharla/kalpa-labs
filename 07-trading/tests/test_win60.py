"""A391: 60% win-rate targets: pass rule, the win60 preset, and the two-year log adds up."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research" / "validation"))
import win60 as W  # noqa: E402

V = {"all": dict(win=0.611, r=0.045), "2004-2008 (holdout)": dict(r=0.14), "2009-2017": dict(r=0.013), "2018-2026": dict(r=0.041), "stress": {"all": 0.015}}


def test_pass_rule_needs_sixty_percent_and_profit_everywhere():
    assert W.passes(V) and W.NEW == (0.7, 0.6)
    assert not W.passes({**V, "all": dict(win=0.599, r=0.055)})                    # 0.75R: 59.9% is not 60%
    assert not W.passes({**V, "2009-2017": dict(r=-0.001)}) and not W.passes({**V, "stress": {"all": -0.016}})


def test_win60_preset_differs_from_the_base_only_by_the_target():
    presets = Path(__file__).resolve().parents[1] / "ea" / "phase5" / "presets"
    kv = lambda name: dict(l.split("=", 1) for l in (presets / name).read_text().splitlines() if "=" in l and not l.startswith(";"))
    base, win = kv("Demo_Rebuild_10K.set"), kv("Demo_Rebuild_10K_win60.set")
    assert win.pop("inp_MixTargetR") == "0.7" and win == base and win["inp_MixMaxLot"] == "0.01"


def test_two_year_log_adds_up_and_shows_the_dollar_gap():
    z = pd.read_csv(W.CSV); t = z[(z.status == "TRADE") & (z.result != "open at data end")]
    assert ((t.usd_at_001_lot - (t.exit - t.entry_fill)).abs() < 0.011).all() and (t.stop_usd <= 120).all()
    usd = t.groupby("setting").usd_at_001_lot.sum(); win = t.groupby("setting").r.apply(lambda x: (x > 0).mean())
    assert win["0.7R"] > 0.60 > win["2R"] and usd["2R"] > 0 > usd["0.7R"]         # more winners, fewer dollars
