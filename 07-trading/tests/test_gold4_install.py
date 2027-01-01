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
    assert "period_type=0\\nperiod_size=5" in INST and "name=%s" in INST and 'bot="${4:-KalpaGold4}"' in INST and "expertmode=5" in INST
    assert "g4_chart chart02.chr" in INST and "Gold4_formula_demo.set" in INST
    assert "g4_chart chart03.chr" in INST and "Gold4_grid_demo.set" in INST
    assert "printf '\\xff\\xfe'; iconv -f UTF-8 -t UTF-16LE" in INST   # MT5's own chart file encoding


def test_demo_only_two_percent_and_own_magic():
    f, g = _sets("Gold4_formula_demo.set"), _sets("Gold4_grid_demo.set")
    for s in (f, g):
        assert s["InpDemoOnly"] == "true" and float(s["InpOpenRiskCapPct"]) <= 2.0
    assert f["InpMagicBase"] == "770400" and g["InpMagicBase"] == "770500"
    assert "Kalpa refuses: this is not a demo account" in (G4 / "KalpaAccount.mqh").read_text() and "return INIT_FAILED" in SRC


def test_daily_gate_and_start_check():
    assert "kalpa-gold4-gate.timer" in INST and "OnCalendar=*-*-* 00:30:00 UTC" in INST and "python3 -I" in INST
    assert 'grep -c "GOLD4 start: XAUUSD"' in WF and 'cp -r 07-trading/ea/kalpa_gold4 07-trading/ea/kalpa_half "$K/"' in WF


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
    # A603/A604: on the demo (1 Jan 13:17 UTC) KalpaGold4 read "not hedging" 1.5 s before the broker filled in the account and
    # refused. Every Kalpa bot now checks every 5 s, trades nothing before, and refuses only if still wrong after 60 s.
    acc = (G4 / "KalpaAccount.mqh").read_text()
    assert "if(TimeLocal() - kStart < 60) return -1;" in acc and "Kalpa refuses: this is not a demo account" in acc
    assert "EventSetTimer(5)" in acc and "if(kAcct == 0) ExpertRemove(); else KalpaReady();" in acc
    kit = (ROOT / "07-trading/ea/kalpa_everything/KalpaKit.mqh").read_text()
    for src in (SRC, kit):
        assert "if(!KalpaStart(InpDemoOnly)) return INIT_FAILED;" in src and "Sleep(" not in src
    for f in ("kalpa_gold4/KalpaGold4.mq5", "kalpa_half/KalpaHalf.mq5", "kalpa_everything/KalpaExtra.mq5"):
        s = (ROOT / "07-trading/ea" / f).read_text(); tick = s[s.index("void OnTick()"):]
        assert tick.index("if(kAcct != 1) return;") < tick.index("\n", tick.index("if(kAcct != 1) return;")) < len(tick)
        assert tick.find("if(kAcct != 1) return;") < 40


def test_kalpahalf_ten_a_day_on_its_own_chart():
    h = {l.split("=", 1)[0]: l.split("=", 1)[1].strip() for l in (ROOT / "07-trading/ea/kalpa_half/Half_ten_a_day_demo.set").read_text().splitlines() if "=" in l and not l.startswith(";")}
    assert h["InpDemoOnly"] == "true" and float(h["InpFixedLot"]) == 0.0 and float(h["InpMaxLot"]) <= 0.10
    assert float(h["InpOpenRiskCapPct"]) <= 2.0 and int(h["InpMaxDay"]) <= 15 and h["InpMagicBase"] == "770900"
    assert h["InpCountFrom"] == "770400" and h["InpCountTo"] == "770599"           # the formula and the grid count in its 15 a day
    assert "g4_chart chart04.chr 133000000000000404 Half_ten_a_day_demo.set KalpaHalf" in INST
    assert 'grep -q "KalpaHalf start: asked for"' in WF and "07-trading/ea/kalpa_half" in WF


def test_no_two_bots_share_a_magic_number():
    bases = {}
    for f in ("kalpa_gold4/Gold4_formula_demo.set", "kalpa_gold4/Gold4_grid_demo.set", "kalpa_gold4/Gold4_martingale_demo.set",
              "kalpa_gold4/Gold4_hedge4x_demo.set", "kalpa_half/Half_ten_a_day_demo.set", "kalpa_everything/Extra_demo.set"):
        for l in (ROOT / "07-trading/ea" / f).read_text().splitlines():
            if l.startswith("InpMagicBase="): bases[f] = int(l.split("=")[1])
    spans = sorted((b, b + (48 if "half" in f else 64 if "Extra" in f else 4)) for f, b in bases.items())
    assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:])), spans
    assert all(not (770700 <= b < 770733) for b in bases.values())               # KalpaEvery's own setups


def test_weekend_brain_file_falls_back_to_the_built_in_brain():
    # A608: the weekend relearn's .bin is used only when its marks, inputs, sizes and three check rows all pass
    bf = (G4 / "KalpaBrainFile.mqh").read_text()
    for s in ('return "not a brain file"', 'return "made for other inputs"', 'return "its check rows come out wrong"', 'return "cut off"'):
        assert s in bf
    assert "lotFile.on ? lotFile.Score(0, q.x) : CFbTrees::Score(0, q.x)" in (G4 / "KalpaBrain.mqh").read_text()
