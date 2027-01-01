"""A666 (Akhil, 1 Jan 2027): at the profit target the demo bot banks and carries on; a funded challenge still stops; no trade in loss is ever closed for it.
These read the code; whether it trades like this is MetaTrader's tester's to show."""
from pathlib import Path

EA = Path(__file__).resolve().parents[1] / "ea/phase5"
src = lambda p: (EA / "EA_XAUUSD" / p).read_text(encoding="utf-8")  # noqa: E731
sets = lambda n: dict(ln.split("=", 1) for ln in (EA / "presets" / n).read_text(encoding="utf-8").splitlines() if "=" in ln and not ln.startswith(";"))  # noqa: E731


def test_off_unless_the_new_preset_asks_and_nothing_else_changes():
    assert "inp_BankAtTarget    = false;" in src("Core/CConfig.mqh")
    on = [p.name for p in (EA / "presets").glob("*.set") if "inp_BankAtTarget=true" in p.read_text(encoding="utf-8")]; assert on == ["Demo_v32_bank_10K.set"]
    a, b = sets("Demo_v31_capall_10K.set"), sets("Demo_v32_bank_10K.set"); assert {k: v for k, v in b.items() if a.get(k) != v} == {"inp_BankAtTarget": "true", "inp_BankStep": "850"} and set(a) <= set(b)


def test_losers_stay_and_the_target_moves_first():
    c = src("Guards/CGuardCoordinator.mqh"); one = c[c.index("int BankOne("):c.index("void BankAtTarget()")]; b = c[c.index("void BankAtTarget()"):c.index("bool CloseOpenPositionSafely(string reason)")]
    assert one.index("return 0;") < one.index("ClosePositionByTicket("); assert b.index("BankMoveTarget(bal)") < b.index("BankOne(t)") and "IsOurMagic(" in b
    assert c.index("if(inp_BankAtTarget) { BankAtTarget(); return; }") < c.index("StateManager.Transition(STATE_PROFIT_TARGET")


def test_a_refused_close_is_tried_again():
    c = src("Guards/CGuardCoordinator.mqh"); assert "BankOne(m_bank_again[i]) <= 0" in c and c.rfind("\npublic:", 0, c.index("void BankAgain()")) > c.rfind("\nprivate:", 0, c.index("void BankAgain()")) and src("EA_XAUUSD.mq5").count("GuardCoordinator.BankAgain();") == 2


def test_a_moved_terminal_sets_its_target_and_closes_nothing():
    c, g = src("Core/CConfig.mqh"), src("Guards/CPropFirmGuard.mqh"); r = c[c.index("void BankReady("):c.index("#endif // CCONFIG_MQH")]
    assert "BankKept() > 0.0" in r and "BankMoveTarget(balance)" in r and "Close" not in r; assert r.index("BankReady(balance)") < r.index("BankNextTarget() : Config.ProfitTarget") and "ctx.balance >= TargetNow(ctx.balance) && !m_target_reached" in g and g.count("\n") <= 350


def test_a_grown_account_needs_the_kept_target_as_proof():
    c = src("Core/CConfig.mqh"); assert "BankKept() > inp_AccountSize && b <= BankKept() + BankStepUsd()) return true;" in c and "if(!AccountSizeFits(bal_now))" in c and "AccountSizeFits(b)" in src("Execution/CPositionSizer.mqh")
