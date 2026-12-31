"""A596 (v2.9): Akhil, 31 Dec 2026: "Repair the same settings with minimum of 5 trades maximum 15".
v2.8 asked for 15 a day, the code accepted 1..10, so the EA refused to start on 28 Dec. Checks: the code takes 15;
the v2.9 preset is v2.8 plus only the minimum; the maximum counts mix trades; the minimum only passes the ML filters,
never a guard; the install job turns red when the EA does not start."""
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EA = ROOT / "07-trading" / "ea" / "phase5"
SRC = EA / "EA_XAUUSD"
MIN = (SRC / "Execution" / "CMinTrades.mqh").read_text()
MIX = (SRC / "Execution" / "CMixEngine.mqh").read_text()
CFG = (SRC / "Core" / "CConfig.mqh").read_text()
WF = (ROOT / ".github" / "workflows" / "gold-bot-deploy.yml").read_text()


def _sets(name):
    return {l.split("=", 1)[0]: l.split("=", 1)[1].strip() for l in (EA / "presets" / name).read_text().splitlines() if "=" in l and not l.startswith(";")}


def test_code_accepts_15_a_day():
    assert re.search(r'ValidateInt\(\s*inp_MaxDailyTrades,\s*1,\s*15,', CFG)


def test_preset_is_v28_plus_the_minimum():
    v28, v29 = _sets("Demo_v28_active10_10K.set"), _sets("Demo_v29_min5_10K.set")
    assert {k: v for k, v in v29.items() if v28.get(k) != v} == {"inp_MinDailyTrades": "5"}
    assert set(v28) <= set(v29)
    assert v29["inp_MaxDailyTrades"] == "15" and v29["inp_NoLossClose"] == "1" and v29["inp_PropDailyStopPct"] == "1.0"
    assert v29["inp_FbWiderSteps"] == "false" and v29["inp_MixExitBrain"] == "0" and v29["inp_MixLockAtR"] == "0.5"
    assert "Demo_v29_min5_10K.set" in WF


def test_hooks_only_ml_filters_and_the_lot():
    assert MIX.count("CMinTrades::Take(") == 2
    assert 'return ok || !block || CMinTrades::Take(m_s[i].name, "ML brain");' in MIX
    assert 'return ok || CMinTrades::Take(m_s[i].name, "ML gate");' in MIX
    assert "if(risk_usd <= 0 || CMinTrades::AtMax(m_s[i].name)) return 0.0;" in MIX
    lot = MIX[MIX.index("double Lot(int i, double dist, double &risk_usd)"):]
    assert lot.index("CMinTrades::AtMax") < lot.index("risk_usd = lot * eff * vpp;")
    # the minimum never touches a guard: no stop, close, cap or day-stop call in the new file
    for word in ("PositionModify", "PositionClose", "OrderSend", "MaxOpenRisk", "DailyStop", "FloorNow", "RoomFor"):
        assert word not in MIN, word
    # "ML inputs not ready" skips stay skips (no data = no trade)
    assert MIX.count('ML inputs not ready: skipped"); return false;') == 1
    assert 'ML brain inputs not ready: skipped"); return false;' in MIX


def _due(minimum, hour, minute=0):
    """Mirror of CMinTrades::Due()."""
    if minimum <= 0:
        return 0
    f = max(0.0, min(1.0, (hour + minute / 60.0 - 1.0) / 21.0))
    return math.ceil(minimum * f - 1e-9)


def _take(n, minimum, maximum, hour):
    return minimum > 0 and n < _due(minimum, hour) and n < maximum


def test_pace_and_take_rule():
    assert [_due(5, h) for h in (0, 1, 5, 9, 13, 18, 22, 23)] == [0, 0, 1, 2, 3, 5, 5, 5]
    assert not _take(0, 5, 15, 1)            # day start: nothing due yet
    assert _take(0, 5, 15, 6)                # 0 by 6:00 server, 2 due: take
    assert not _take(2, 5, 15, 6)            # on pace: the ML filters decide as before
    assert _take(4, 5, 15, 22)               # behind at the end of the day
    assert not _take(5, 5, 15, 23)           # minimum met
    assert not _take(4, 0, 15, 22)           # switch off = v2.8
    assert not _take(15, 20, 15, 22)         # never past the maximum
    src = re.search(r"static int Due\(\)(.*?)\n   \}", MIN, re.S).group(1)
    assert "(h - 1.0) / 21.0" in src and "MathCeil(inp_MinDailyTrades * f - 1e-9)" in src
    take = re.search(r"static bool Take\((.*?)\n   \}", MIN, re.S).group(1)
    assert "if(n >= due || n >= Config.MaxDailyTrades) return false;" in take


def test_install_job_turns_red_when_the_ea_does_not_start():
    step = WF[WF.index("Bot started check"):WF.index("- name: Remove the key")]
    for need in ("FATAL|INIT_FAILED", "INITIALIZATION COMPLETE", "INI $PRESET", "-le 900", "terminal=1 expert=1 account=1 account_experts=1", "exit $bad"):
        assert need in step, need
    assert "trading allowed: terminal=%d expert=%d account=%d account_experts=%d" in MIN
    assert "CMinTrades::Start();" in MIX
