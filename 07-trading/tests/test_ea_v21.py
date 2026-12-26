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


def test_v22b_akhil_rule_preset():
    v22, b = _keys("Demo_v22_lock_10K.set"), _keys("Demo_v22b_akhil_10K.set")
    changed = {k: b[k] for k in b if v22.get(k) != b[k]}
    assert changed == {"inp_MixLockAtR": "0.5", "inp_MixLockR": "0.05", "inp_MixStep2AtR": "1.5", "inp_MixStep2R": "0.5",
                       "inp_MixStep3AtR": "2.5", "inp_MixStep3R": "1.5", "inp_MixKeepFromR": "4.0", "inp_MixKeepShare": "0.6"}


def _lock(side, open_px, stop, px, best, lock_at=0.5, lock_r=0.05, steps=((1.5, 0.5), (2.5, 1.5)), keep=(4.0, 0.6), spread=0.15):
    """Python mirror of CProfitLock for buys (+1) and sells (-1): the stop it would ask for, or None."""
    r = abs(open_px - stop); gain = side * (px - open_px) / r
    if gain < lock_at: return None
    want = open_px + side * max(lock_r * r, 2 * spread + 0.10)
    peak = side * (best - open_px) / r; lk = -1e9
    for at, to in steps:
        if peak >= at: lk = max(lk, to)
    if peak >= keep[0]: lk = max(lk, keep[1] * peak)
    if lk > -1e9: want = max(want, open_px + lk * r) if side > 0 else min(want, open_px - lk * r)
    return round(want, 2)


def test_rule_on_buys_and_sells():
    assert _lock(1, 3634.57, 3607.25, 3640.00, 3640.00) is None                 # +0.2R: stop stays
    assert _lock(1, 3634.57, 3607.25, 3648.30, 3648.30) == 3635.94              # +0.5R: entry + 0.05R ($1.37 > costs $0.40)
    assert _lock(-1, 3611.23, 3615.47, 3609.10, 3609.10) == 3610.83             # sell +0.5R: entry - costs $0.40 (0.05R is only $0.21)
    assert _lock(1, 3634.57, 3607.25, 3675.60, 3675.60) == 3648.23              # +1.5R: +0.5R as v2.2
    assert _lock(-1, 3627.28, 3638.80, 3598.48, 3598.48) == 3610.0              # sell +2.5R: +1.5R
    assert _lock(1, 3634.57, 3607.25, 3750.00, 3750.00) == round(3634.57 + 0.6 * (3750.00 - 3634.57), 2)


def test_lock_floor_uses_spread_and_only_tightens():
    pl = (EA / "EA_XAUUSD" / "Execution" / "CProfitLock.mqh").read_text()
    assert "MathMax(p.r * r_px, 2.0 * spr + 0.10)" in pl and "p.r = inp_MixLockR;" in pl
    assert "want < sl + step) || (s < 0 && want > sl - step))) return;" in pl
