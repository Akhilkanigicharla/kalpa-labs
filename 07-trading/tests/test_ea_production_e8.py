"""A480: production checks for the v1.2 gold EA on E8 Pro $10K (text checks of the MQL5 source and presets;
the compile itself runs in .github/workflows/ea-compile.yml)."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EA = ROOT / "ea" / "phase5" / "EA_XAUUSD"
P = ROOT / "ea" / "phase5" / "presets"
CLOUD = ROOT / "ea" / "cloud"


def _src(rel):
    return (EA / rel).read_text()


def _all_src():
    return "\n".join(p.read_text() for p in EA.rglob("*.mq*"))


def _kv(name):
    return dict(l.split("=", 1) for l in (P / name).read_text().splitlines() if l and not l.startswith(";"))


def _inputs():
    return set(re.findall(r"^\s*input\s+\w+\s+(inp_\w+)", _all_src(), re.M))


def test_every_mix_strategy_magic_counts_as_ours():
    span = int(re.search(r"#define MIX_MAGIC_SPAN\s+(\d+)", _src("Include/Defines.mqh")).group(1))
    n = int(re.search(r"#define MIX_N (\d+)", _src("Execution/CMixEngine.mqh")).group(1))
    assert span >= n, "strategies above the span are invisible to the daily stop, floor close and weekend cut"
    assert "MIX_MAGIC_SPAN < MIX_N" in _src("EA_XAUUSD.mq5")                     # start-up refuses a short span


def test_stops_watch_the_lower_of_balance_and_equity():
    g = _src("Guards/CGuardCoordinator.mqh")
    assert "if(bal > 0.0) eq = MathMin(eq, bal);" in g
    assert "eq_raw >= cap_base + inp_DailyProfitCapPct" in g                      # the profit cap still banks on equity


def test_entry_checks_day_room_and_floor_room():
    m = _src("Execution/CMixEngine.mqh")
    body = m[m.index("bool RoomFor(double risk_usd)"):m.index("bool MarketCalm(")]
    for t in ("ACCOUNT_BALANCE", "(open + risk_usd) * MathMax(1.0, inp_EntryRoomSlipMult)", "0.9 * inp_FirmDailyLossPct / 100.0 * inp_AccountSize",
              "DailyStats.GetStartBalance()", "at_stops < FloorNow()"):
        assert t in body, t


def _room(balance, open_risk, new, start_balance, firm_day_pct=2.5, size=10_000, slip=1.25, floor=9_300, cap_pct=2.0, equity=None):
    """Python mirror of CMixEngine::RoomFor (A480)."""
    equity = balance if equity is None else equity
    if open_risk + new > equity * cap_pct / 100:
        return False
    at_stops = balance - (open_risk + new) * slip
    if at_stops < start_balance - 0.9 * firm_day_pct / 100 * size:
        return False
    return at_stops >= floor


def test_room_mirror_never_lets_all_stops_breach_e8_lines():
    assert _room(10_000, 0, 30, 10_000)                                         # a normal first trade goes
    assert not _room(9_851, 150, 30, 10_000)                                    # audit case: -$149 closed + $150 open + $30 new
    assert not _room(9_350, 0, 60, 9_350)                                       # the floor: $9,350 - $75 < $9,300
    for bal in range(9_300, 10_400, 25):
        for opn in range(0, 200, 10):
            for new in (15, 30, 45):
                if _room(bal, opn, new, 10_000):
                    worst = bal - (opn + new) * 1.25
                    assert worst >= 10_000 - 250 and worst >= 9_200


def test_kill_switch_blocks_entries_and_can_close_all():
    c = _src("Core/CConfig.mqh")
    assert 'GlobalVariableCheck("KALPA_KILL")' in c and 'FileIsExist("kalpa_kill.txt")' in c
    assert 'if(KillLevel() > 0)        { why = "kill_switch";' in _src("Execution/CPositionSizer.mqh")
    main = _src("EA_XAUUSD.mq5")
    assert main.count("KillSwitchAct();") == 2                                   # every tick and every second
    assert 'CloseAllOurPositions("kill_switch")' in main


def test_alerts_reach_phone_and_server_log():
    src = _all_src()
    assert "SendNotification(" in src and '"kalpa_alerts.log"' in src
    for t in ("FLOOR HIT", "DAILY STOP", "SUSPENDED: ", "FATAL: ", "CHALLENGE TARGET REACHED"):
        assert t in src, t


def test_holiday_eves_get_the_weekend_cut():
    c = _src("Core/CConfig.mqh")
    assert 'inp_HolidayCutDates      = "2026.12.24,2026.12.31"' in c and "return HolidayEveCut(s);" in c
    assert c.index("bool HolidayEveCut(") < c.index("bool WeekendCutActive()")   # declared before use
    assert "if(dow == 0 || dow == 6) return;" in _src("Guards/CGuardCoordinator.mqh")


def test_e8_v12_presets_match_e8_rules_and_v12_strategies():
    v12 = _kv("Demo_v12_10K.set")
    guard = {"inp_Stage", "inp_Program", "inp_AccountSize", "inp_MinProfitDays", "inp_FirmDailyLossPct", "inp_FirmMaxLossPct",
             "inp_PropDailyStopPct", "inp_DailyProfitCapPct", "inp_MetalLeverage", "inp_ProfitTarget", "inp_EquityFloor", "inp_MixRiskPct",
             "inp_RiskPct", "inp_WeekendLossBudgetPct", "inp_DailyLossLimit", "inp_DryRun"}
    inputs = _inputs()
    for name, stage, dry in (("E8_Pro_10K_v12_challenge.set", "1", "true"), ("E8_Pro_10K_v12_funded.set", "3", "true"),
                             ("Demo_v12_E8rules_10K.set", "1", "false"), ("Demo_v14_E8rules_10K.set", "1", "false")):
        kv = _kv(name)
        assert set(kv) <= inputs, (name, set(kv) - inputs)                      # every line is a real EA input
        assert kv["inp_FirmDailyLossPct"] == "2.5" and kv["inp_FirmMaxLossPct"] == "8" and kv["inp_MetalLeverage"] == "15"
        assert kv["inp_DailyProfitCapPct"] == "2.0" and kv["inp_AccountSize"] == "10000" and kv["inp_DailyLossLimit"] == "150"
        assert kv["inp_Stage"] == stage and kv["inp_DryRun"] == dry and kv["inp_MixRiskPct"] == "0.30"
        assert {k: v for k, v in kv.items() if k in v12 and k not in guard} == {k: v for k, v in v12.items() if k not in guard}
        assert kv.get("inp_MixMLNews", "false") == ("true" if "v14" in name else "false")   # v1.4 = v1.2 + news tone only
    assert _kv("E8_Pro_10K_v12_challenge.set")["inp_ProfitTarget"] == "10850"   # 8.5%: closed profit lands above E8's 8%
    assert _kv("E8_Pro_10K_v12_funded.set")["inp_FloorAfterPayoutPct"] == "101"


def test_cloud_scripts_are_valid_and_installed():
    for f in ("kalpa-kill.sh", "kalpa-telegram.sh", "kalpa-status.sh"):
        subprocess.run(["sh", "-n", str(CLOUD / f)], check=True)
    subprocess.run(["bash", "-n", str(CLOUD / "setup_mt5_free_cloud.sh")], check=True)
    sh = (CLOUD / "setup_mt5_free_cloud.sh").read_text()
    assert "kalpa-telegram.timer" in sh and "chmod 600 /etc/kalpa/telegram.env" in sh
    assert 'PRESET="${PRESET:-E8_Pro_10K_v12_challenge.set}"' in sh                 # default is the log-only E8 preset
    assert 'if [ "$SKIP_INSTALL" = "0" ]; then' in sh and "systemctl stop kalpa-watchdog.timer kalpa-mt5" in sh   # redeploy keeps the working wine
    tg = (CLOUD / "kalpa-telegram.sh").read_text()
    assert "curl -sS -m 20 -K -" in tg                                            # token is read from stdin, never argv
    kill = (CLOUD / "kalpa-kill.sh").read_text()
    assert "printf '1\\n'" in kill and "printf '2\\n'" in kill


def test_kill_script_writes_the_levels(tmp_path):
    env = {"KALPA_FILES": str(tmp_path), "PATH": "/usr/bin:/bin"}
    run = lambda a: subprocess.run(["sh", str(CLOUD / "kalpa-kill.sh"), a], env=env, capture_output=True, text=True, check=True).stdout
    run("stop"); assert (tmp_path / "kalpa_kill.txt").read_text().strip() == "1"
    run("close"); assert (tmp_path / "kalpa_kill.txt").read_text().strip() == "2"
    assert "level 2" in run("status")
    run("off"); assert not (tmp_path / "kalpa_kill.txt").exists()


def test_dummy_preset_is_demo_locked_all_strategies_no_firm_rails():
    d, e = _kv("Demo_v14_dummy_10K.set"), _kv("Demo_v14_E8rules_10K.set")              # A484
    assert set(d) <= _inputs() and d["inp_DemoOnly"] == "true" and d["inp_DryRun"] == "false"
    w = {k: v for k, v in d.items() if k.startswith("inp_W_")}
    assert len(w) == 32 and all(float(v) > 0 for v in w.values()) and w["inp_W_EMT"] == "1.0"
    assert all(w[k] == v for k, v in e.items() if k.startswith("inp_W_") and float(v) > 0)   # the 11 that were on keep their weights
    assert d["inp_MixRiskPct"] == e["inp_MixRiskPct"] and d["inp_DailyProfitCapPct"] in ("0", "0.0")
    assert float(d["inp_FirmMaxLossPct"]) >= 30 and float(d["inp_FirmDailyLossPct"]) >= 20 and d["inp_HolidayCutDates"] == ""
    for f in P.glob("*.set"):                                                             # only dummy presets set the lock
        assert _kv(f.name).get("inp_DemoOnly", "false") == ("true" if "dummy" in f.name else "false"), f.name
    ps = _src("Execution/CPositionSizer.mqh")
    assert 'why = "demo_only_lock"' in ps and "ACCOUNT_TRADE_MODE_DEMO" in ps and '"MetaQuotes-Demo"' in ps
    assert "Demo_v14_dummy_10K.set" in (ROOT.parent / ".github" / "workflows" / "gold-bot-deploy.yml").read_text()
