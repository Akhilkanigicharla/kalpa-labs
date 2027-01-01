"""A601: KalpaGold4 (formula + its grid, from the gold brain thread) goes on two more XAUUSD M5 charts of the DEMO beside
EA_XAUUSD, only when the install job's gold4 box is ticked. A problem there never stops EA_XAUUSD from starting."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLOUD = ROOT / "07-trading" / "ea" / "cloud"
G4 = ROOT / "07-trading" / "ea" / "kalpa_gold4"
INST = (CLOUD / "install_gold4.sh").read_text()
SETUP = (CLOUD / "setup_mt5_free_cloud.sh").read_text()
WF = (ROOT / ".github" / "workflows" / "gold-bot-deploy.yml").read_text()
SRC = (G4 / "KalpaGold4.mq5").read_text()


def _sets(n):
    return {l.split("=", 1)[0]: l.split("=", 1)[1].strip() for l in (G4 / n).read_text().splitlines() if "=" in l and not l.startswith(";")}


def test_only_when_asked_and_after_old_charts_are_dropped():
    rm = SETUP.index('rm -f "${MT5_DIR}/MQL5/Profiles/Charts/"*/chart*.chr')
    src = SETUP.index('if [ "${GOLD4:-0}" = "1" ] && [ "$DRY_RUN" != "1" ]; then . "$(dirname "$SRC_DIR")/cloud/install_gold4.sh"; fi')
    start = SETUP.index("systemctl restart kalpa-xvfb kalpa-mt5")
    assert rm < src < start
    assert re.search(r"gold4:\s*\n\s*description:.*\n\s*type: boolean\n\s*default: false", WF)


def test_never_stops_the_main_bot():
    assert "fail " not in INST and INST.count("return 0") == 2 and "EA_XAUUSD starts as before" in INST


def test_two_m5_charts_with_their_own_settings():
    assert "period_type=0\\nperiod_size=5" in INST and "name=KalpaGold4" in INST and "expertmode=5" in INST
    assert "g4_chart chart02.chr" in INST and "Gold4_formula_demo.set" in INST
    assert "g4_chart chart03.chr" in INST and "Gold4_grid_demo.set" in INST
    assert "printf '\\xff\\xfe'; iconv -f UTF-8 -t UTF-16LE" in INST   # MT5's own chart file encoding


def test_demo_only_two_percent_and_own_magic():
    f, g = _sets("Gold4_formula_demo.set"), _sets("Gold4_grid_demo.set")
    for s in (f, g):
        assert s["InpDemoOnly"] == "true" and float(s["InpOpenRiskCapPct"]) <= 2.0
    assert f["InpMagicBase"] == "770400" and g["InpMagicBase"] == "770500"
    assert "GOLD4 refuses: this is not a demo account" in SRC and "return INIT_FAILED" in SRC


def test_daily_gate_and_start_check():
    assert "kalpa-gold4-gate.timer" in INST and "OnCalendar=*-*-* 00:30:00 UTC" in INST and "python3 -I" in INST
    assert 'grep -c "GOLD4 start: XAUUSD"' in WF and 'cp -r 07-trading/ea/kalpa_gold4 "$K/"' in WF


def test_dynamic_lot_no_fixed_lot():
    # A603: Sir, 1 Jan: "I don't said anywhere fixed lot I said dynamic lot"
    for n in ("Gold4_formula_demo.set", "Gold4_grid_demo.set"):
        s = _sets(n)
        assert float(s["InpFixedLot"]) == 0.0 and s["InpBrain"] == "true" and float(s["InpMaxLot"]) <= 0.10
        assert float(s["InpRiskPct"]) <= 1.0
    assert "if(InpFixedLot <= 0) lot = DynamicLot(" in SRC and "LadderRisk(R, n) * per * lot * units > room" in SRC


def test_bot_file_built_by_ci_not_on_server():
    assert 'cp -f "${G4_SRC}/KalpaGold4.ex5"' in INST and "MetaEditor64" not in INST


def test_waits_for_the_account_before_any_check_or_trade():
    # A603: on the demo (1 Jan 13:17 UTC) both charts started 1.5 s before the broker named the account, so the
    # hedging check read a blank account and refused. The bot now waits, checks every 5 s, and trades nothing before.
    assert "if(!TerminalInfoInteger(TERMINAL_CONNECTED) || AccountInfoInteger(ACCOUNT_LOGIN) == 0) return -1;" in SRC
    assert "acct = AccountCheck(); if(acct == 0) return INIT_FAILED;" in SRC
    assert "if(acct == 0) { ExpertRemove(); return; } StartLine();" in SRC
    tick = SRC[SRC.index("void OnTick()"):]
    assert tick.index("if(acct != 1) return;") < tick.index("Manage(")
