"""Every demo preset must pass the EA's own input check (CConfig.mqh), or the bot refuses to start.
28 Dec 2026: Demo_v28 asked for 15 trades a day, the EA accepted 1 to 10, and the demo stood still for three days (A596: the EA now accepts 1 to 15)."""
import re
from pathlib import Path

import pytest

EA = Path(__file__).resolve().parents[1] / "ea" / "phase5"
CONFIG = (EA / "EA_XAUUSD" / "Core" / "CConfig.mqh").read_text(encoding="utf-8", errors="replace")
RANGE = re.compile(r"Validate(?:Int|Double)\(\s*(inp_\w+),\s*(-?[\d.]+),\s*(-?[\d.]+),")
LIMITS = {n: (float(a), float(b)) for n, a, b in RANGE.findall(CONFIG)}
ZERO_IS_OFF = {"inp_EquityFloor", "inp_ProfitTarget", "inp_FirmDailyLossPct", "inp_FirmMaxLossPct"}
PRESETS = sorted((EA / "presets").glob("*.set"))


def values(text):
    return dict(ln.split("=", 1) for ln in text.splitlines() if ln.startswith("inp_") and "=" in ln)


def outside(text):
    bad = []
    for name, raw in values(text).items():
        if name in LIMITS and not (name in ZERO_IS_OFF and float(raw.split("||")[0]) == 0):
            lo, hi = LIMITS[name]
            if not lo <= float(raw.split("||")[0]) <= hi:
                bad.append(f"{name}={raw} (allowed {lo:g} to {hi:g})")
    return bad


def test_the_limits_are_read():
    assert LIMITS["inp_MaxDailyTrades"] == (1, 15) and len(LIMITS) > 20 and PRESETS


@pytest.mark.parametrize("preset", PRESETS, ids=lambda p: p.name)
def test_preset_starts(preset):
    assert outside(preset.read_text(encoding="utf-8", errors="replace")) == []


def test_the_28_december_mistake_is_caught():
    assert outside("inp_MaxDailyTrades=16") == ["inp_MaxDailyTrades=16 (allowed 1 to 15)"]
