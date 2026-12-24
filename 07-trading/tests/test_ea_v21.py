"""A565 (v2.1): the setup day stop is wired in, defaults off, and the v2.1 preset is v2.0 plus only the guards."""
import re
from pathlib import Path

EA = Path(__file__).resolve().parents[1] / "ea" / "phase5"
MIX = (EA / "EA_XAUUSD" / "Execution" / "CMixEngine.mqh").read_text()
GATE = (EA / "EA_XAUUSD" / "Execution" / "CForecastGate.mqh").read_text()
SDS = (EA / "EA_XAUUSD" / "Execution" / "CSetupDayStop.mqh").read_text()


def _keys(name):
    return {l.split("=", 1)[0]: l.split("=", 1)[1] for l in (EA / "presets" / name).read_text().splitlines() if l and not l.startswith(";")}


def test_v21_preset_is_v20_plus_the_guards_only():
    v20, v21 = _keys("Demo_v20_desk_10K.set"), _keys("Demo_v21_guard_10K.set")
    changed = {k: v21[k] for k in v21 if v20.get(k) != v21[k]}
    assert changed == {"inp_Stage": "3", "inp_EquityFloor": "9300", "inp_MixRiskPct": "0.25", "inp_RiskPct": "0.25",
                       "inp_PropDailyStopPct": "1.0", "inp_DailyLossLimit": "100", "inp_MixSetupDayLosses": "2"}
    assert set(v20) <= set(v21)


def test_setup_day_stop_defaults_off_and_is_wired():
    assert re.search(r"input int\s+inp_MixSetupDayLosses\s*=\s*0;", SDS)
    assert '#include "CSetupDayStop.mqh"' in GATE
    assert "CSetupDayStop::Off(i, m_s[i].name)) return;" in MIX
    assert "CSetupDayStop::OnClose(i, pnl);" in MIX


def test_only_losses_count_and_days_reset():
    assert "if(pnl < 0.0) s_losses[i]++;" in SDS
    assert "ArrayInitialize(s_losses, 0);" in SDS and "TimeTradeServer()" in SDS


def test_v22_preset_is_v21_plus_profit_lock():
    v21, v22 = _keys("Demo_v21_guard_10K.set"), _keys("Demo_v22_lock_10K.set")
    changed = {k: v22[k] for k in v22 if v21.get(k) != v22[k]}
    assert changed == {"inp_MixLockAtR": "1.5", "inp_MixLockR": "0.5", "inp_MixTrailR": "0.0"}


def test_profit_lock_defaults_off_and_only_tightens():
    pl = (EA / "EA_XAUUSD" / "Execution" / "CProfitLock.mqh").read_text()
    assert re.search(r"input double\s+inp_MixLockAtR\s*=\s*0\.0;", pl)
    assert "want < sl + step) || (s < 0 && want > sl - step))) return;" in pl
    assert "CProfitLock::Manage(m_trade, tk, Magic(i), m_s[i].name)" in MIX and '#include "CProfitLock.mqh"' in GATE
