"""A496: v1.6 demo preset (every time frame trades on its own) and the log flush fix (17 Dec 2026)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "ea" / "phase5" / "presets"
EA = ROOT / "ea" / "phase5" / "EA_XAUUSD"


def _kv(name):
    return dict(l.split("=", 1) for l in (P / name).read_text().splitlines() if l and not l.startswith(";"))


def test_v16_is_v15_with_every_time_frame_on_its_own():
    a, b = _kv("Demo_v15_brain_10K.set"), _kv("Demo_v16_alltf_10K.set")
    assert set(a) == set(b)
    changed = {k: b[k] for k in a if a[k] != b[k]}
    assert changed == {"inp_MixLowerOneAtATime": "false", "inp_W_DonchH1": "1.0", "inp_W_DonchM30": "1.0", "inp_W_PullM15": "1.0",
                       "inp_W_PullM5": "1.0", "inp_DailyProfitCapPct": "0.0"}
    # the account protections stay
    for k, v in {"inp_MixRiskPct": "0.30", "inp_DailyLossLimit": "150", "inp_PropDailyStopPct": "1.5", "inp_MixMLGate": "true",
                 "inp_MixBrainAll": "true", "inp_DryRun": "false"}.items():
        assert b[k] == v, k


def test_log_is_flushed_every_timer_fire():
    t = (EA / "Core" / "CTimerSystem.mqh").read_text()
    body = t[t.index("void OnTimerFire()"):]
    assert body.index("Logger.Flush();") < body.index("if(!m_initialized) return;")


def test_deploy_offers_v16():
    wf = (ROOT.parent / ".github" / "workflows" / "gold-bot-deploy.yml").read_text()
    assert "Demo_v16_alltf_10K.set" in wf
