"""A500: v1.8 demo preset = v1.7 with the EMT M5 quick trades switched off (19 Dec 2026, Akhil: "Build v1.8")."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "ea" / "phase5" / "presets"
MIX = (ROOT / "ea" / "phase5" / "EA_XAUUSD" / "Execution" / "CMixEngine.mqh").read_text()


def _kv(name):
    return dict(l.split("=", 1) for l in (P / name).read_text().splitlines() if l and not l.startswith(";"))


def test_v18_is_v17_with_emt_off_only():
    a, b = _kv("Demo_v17_stack_10K.set"), _kv("Demo_v18_noemt_10K.set")
    assert set(a) == set(b)
    assert {k: b[k] for k in b if a[k] != b[k]} == {"inp_W_EMT": "0.0"}
    for k, v in {"inp_MixMaxPerSetup": "2", "inp_MixMinLotRiskX": "2.0", "inp_MixRiskPct": "0.30", "inp_DailyLossLimit": "150",
                 "inp_MixMLGate": "true", "inp_MixBrainAll": "true", "inp_DryRun": "false"}.items():
        assert b[k] == v, k


def test_weight_zero_switches_a_setup_off():
    assert "if(m_s[i].weight <= 0) continue;" in MIX


def test_deploy_offers_v18():
    wf = (ROOT.parent / ".github" / "workflows" / "gold-bot-deploy.yml").read_text()
    assert "Demo_v18_noemt_10K.set" in wf and "Demo_v17_stack_10K.set" in wf


def test_v18_header_gives_the_replay_numbers():
    head = (P / "Demo_v18_noemt_10K.set").read_text().splitlines()[:4]
    assert all(l.startswith(";") for l in head) and "14,504" in head[2] and "13,484" in head[3]
