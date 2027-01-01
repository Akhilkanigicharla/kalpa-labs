"""A666 (Akhil, 1 Jan 2027): at the profit target the demo bot banks and carries on; a funded challenge still stops; no trade in loss is ever closed for it."""
from pathlib import Path

EA = Path(__file__).resolve().parents[1] / "ea/phase5"
src = lambda p: (EA / "EA_XAUUSD" / p).read_text(encoding="utf-8")  # noqa: E731


def test_off_unless_a_preset_asks():
    assert "inp_BankAtTarget    = false;" in src("Core/CConfig.mqh")
    on = [p.name for p in (EA / "presets").glob("*.set") if "inp_BankAtTarget=true" in p.read_text(encoding="utf-8")]; assert on == ["Demo_v31_capall_10K.set"]


def test_losers_stay_and_the_target_moves_first():
    c = src("Guards/CGuardCoordinator.mqh"); b = c[c.index("void BankAtTarget()"):c.index("bool CloseOpenPositionSafely(string reason)")]
    assert b.index("BankMoveTarget(bal)") < b.index("PositionsTotal()") and b.index("kept++; continue;") < b.index("ClosePositionByTicket(") and "IsOurMagic(" in b
    i = c.index("if(inp_BankAtTarget) { BankAtTarget(); return; }"); assert i < c.index("StateManager.Transition(STATE_PROFIT_TARGET")


def test_target_outlives_a_restart_and_a_grown_account_is_no_wrong_one():
    c = src("Core/CConfig.mqh"); assert "GlobalVariableSet(BankKey(), v); GlobalVariablesFlush();" in c and "b <= 3.0 * inp_AccountSize) return true;" in c
    assert "if(!AccountSizeFits(bal_now))" in c and "AccountSizeFits(b)" in src("Execution/CPositionSizer.mqh")
