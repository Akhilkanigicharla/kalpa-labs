"""A506: the gold bot's presets checked against the reel's "20 trading mistakes quants never make" (19 Dec 2026).

Akhil's rule: checklists he shares as screenshots become Kalpa standards. Each row below names the mistake it guards.
The values come from the preset file, else from the EA's own `input` default (so a preset that leaves a value out is
judged on what the EA would really use). Every preset that the deploy workflow can load, and every prop-firm preset,
is checked. Research only, not investment advice.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

EA = Path(__file__).resolve().parents[1] / "ea" / "phase5"
DEPLOY = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "gold-bot-deploy.yml"
INPUT = re.compile(r"^\s*input\s+\w+\s+(inp_\w+)\s*=\s*([^;]+);", re.M)


def defaults() -> dict[str, str]:
    out: dict[str, str] = {}
    for f in list((EA / "EA_XAUUSD").rglob("*.mqh")) + [EA / "EA_XAUUSD" / "EA_XAUUSD.mq5"]:
        for k, v in INPUT.findall(f.read_text(errors="replace")):
            out.setdefault(k, v.strip().strip('"'))
    return out


def preset(name: str) -> dict[str, str]:
    vals = dict(defaults())
    for line in (EA / "presets" / name).read_text(errors="replace").splitlines():
        if line.startswith("inp_") and "=" in line:
            k, v = line.split("=", 1)
            vals[k.strip()] = v.split("||")[0].strip()
    return vals


def num(v: dict, k: str) -> float:
    return float(v[k])


def on(v: dict, k: str) -> bool:
    return v[k].strip().lower() == "true"


def checked_presets() -> list[str]:
    text = DEPLOY.read_text()
    deploy = re.findall(r"[A-Za-z0-9_]+\.set", text)
    firm = [p.name for p in (EA / "presets").glob("*.set") if p.name.startswith(("E8_", "The5ers_"))]
    return sorted(set(deploy) | set(firm))


PRESETS = checked_presets()


def test_inputs_and_presets_found():
    d = defaults()
    assert len(d) > 100 and "inp_RiskPct" in d and "inp_MixMaxOpenRiskPct" in d
    assert "Demo_v17_stack_10K.set" in PRESETS and len(PRESETS) >= 8


@pytest.mark.parametrize("name", PRESETS)
def test_preset_rails(name):
    v = preset(name)
    firm_day = num(v, "inp_FirmDailyLossPct") or 5.0          # 0 = The5%ers table: 5% below $50K (CConfig comment)
    main_on = num(v, "inp_MainWeight") > 0
    # 2 Revenge trading: a day loss stop ends the day after losses (the live setups have no loss-streak pause, A347).
    assert num(v, "inp_PropDailyStopPct") > 0 and num(v, "inp_DailyLossLimit") > 0, "day loss stop missing"
    assert int(num(v, "inp_MaxDailyTrades")) > 0                         # main sleeve only (its weight is 0 today)
    # 5 Averaging down and 7 Gambler's fallacy: no size-up after a loss or a win streak on any live sleeve.
    assert not on(v, "inp_MixStreakSizing"), "mix streak sizing on"
    assert not (main_on and on(v, "inp_StreakSizing")), "main strategy on with streak sizing (1.5x after a win)"
    # 6 Over-leverage: small risk a trade, a hard lot cap, min-lot overshoot bounded.
    assert num(v, "inp_MixRiskPct") <= 0.5 and (not main_on or num(v, "inp_RiskPct") <= 0.5)
    lot_cap = 0.10 * num(v, "inp_AccountSize") / 10_000.0            # 0.10 lot per $10K
    assert num(v, "inp_MixMaxLot") <= lot_cap + 1e-9 and num(v, "inp_LotHardCap") <= lot_cap + 1e-9
    assert num(v, "inp_MixMinLotRiskX") <= 3.0
    # 10 No stop-loss: every mix order has a minimum stop distance.
    assert num(v, "inp_MinStopUsd") > 0 and num(v, "inp_SLPipsMin") > 0
    # 19 All-in on one + 20 tail risk: total open risk is capped, and with the EA's stop-slip allowance it still fits
    # inside the firm's daily loss line; the weekend book is sized for a gap.
    cap = num(v, "inp_MixMaxOpenRiskPct")
    assert 0 < cap <= 3.0
    assert cap * num(v, "inp_EntryRoomSlipMult") <= firm_day + 1e-9, f"{cap}% open risk x slip > {firm_day}% day line"
    assert 0 < num(v, "inp_WeekendLossBudgetPct") <= firm_day and num(v, "inp_WeekendGapPct") >= 3.56   # worst gold weekend gap 2008-2026 (CConfig)
    # Kill switch stays on (a human can stop the bot in one step).
    assert on(v, "inp_KillSwitchEnabled")


def gap_stress(cap_pct: float, account: float = 10_000.0, gaps=(1.25, 2.0, 3.7)) -> dict[float, float]:
    """Loss in $ if every open stop fills this many times its distance (3.7x = worst gap in the A335 note)."""
    return {g: round(cap_pct / 100.0 * account * g, 2) for g in gaps}


def test_gap_stress_numbers():
    s = gap_stress(2.0)
    assert s == {1.25: 250.0, 2.0: 400.0, 3.7: 740.0}
    v = preset("Demo_v17_stack_10K.set")
    day_line = num(v, "inp_FirmDailyLossPct") / 100 * num(v, "inp_AccountSize")
    assert s[1.25] <= day_line < s[2.0]          # documented residual tail risk: a 2x gap through every stop breaks the E8 day line
