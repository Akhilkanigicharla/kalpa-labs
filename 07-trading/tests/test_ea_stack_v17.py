"""A497: v1.7 demo preset (lower trend setups may stack 2 trades, entries at any hour) and the stacking code (17 Dec 2026)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "ea" / "phase5" / "presets"
MIX = (ROOT / "ea" / "phase5" / "EA_XAUUSD" / "Execution" / "CMixEngine.mqh").read_text()


def _kv(name):
    return dict(l.split("=", 1) for l in (P / name).read_text().splitlines() if l and not l.startswith(";"))


def test_v17_is_v16_with_stacking_and_all_hours():
    a, b = _kv("Demo_v16_alltf_10K.set"), _kv("Demo_v17_stack_10K.set")
    assert set(b) - set(a) == {"inp_MixMaxPerSetup"} and set(a) <= set(b)
    changed = {k: b[k] for k in b if a.get(k) != b[k]}
    assert changed == {"inp_MixMaxPerSetup": "2", "inp_DonchLastEntryHour": "23"}
    for k, v in {"inp_MixRiskPct": "0.30", "inp_DailyLossLimit": "150", "inp_PropDailyStopPct": "1.5",
                 "inp_MixMLGate": "true", "inp_MixBrainAll": "true", "inp_DryRun": "false"}.items():
        assert b[k] == v, k
    assert "inp_MixMaxOpenRiskPct" not in b and "input double   inp_MixMaxOpenRiskPct = 2.0;" in MIX   # the 2% open-risk cap stays at its default


def test_default_keeps_one_trade_per_setup():
    assert "input int      inp_MixMaxPerSetup = 1;" in MIX


def test_only_the_four_lower_trend_setups_stack_and_at_most_five():
    body = MIX[MIX.index("int MaxPerSetup(int i)"):MIX.index("int Positions(int i)")]
    assert "PERIOD_H1" in body and "PERIOD_M30" in body and "PERIOD_M15" in body and "PERIOD_M5" in body
    assert "PERIOD_H4" not in body and "MathMin(5, inp_MixMaxPerSetup)" in body and ": 1;" in body
    assert "if(Positions(i) >= MaxPerSetup(i) || Pendings(i) > 0) return;" in MIX


def test_stacked_trades_all_get_the_exit():
    assert MIX.count("if(Positions(i) == 0) m_s[i].exit_bar = xbar;") == 1
    assert MIX.count("if(Positions(i) == 0) m_s[i].exit_bar = hbar;") == 1


def test_deploy_offers_v17():
    wf = (ROOT.parent / ".github" / "workflows" / "gold-bot-deploy.yml").read_text()
    assert "Demo_v17_stack_10K.set" in wf
