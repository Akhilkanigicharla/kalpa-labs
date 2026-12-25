"""A583 (v2.5): Akhil's rule, 25 Dec 2026: "if it SL that ok but you can't close a trade in loss".
Every place the EA closes a trade itself checks CNoLossClose::Keep first; only the account floor and the manual
kill switch are exempt; the rule is off by default; the v2.5 preset is v2.4 plus only the switch; the stop is never
widened (profit lock and trail only move it toward profit)."""
import re
from pathlib import Path

EA = Path(__file__).resolve().parents[1] / "ea" / "phase5"
SRC = EA / "EA_XAUUSD"
NLC = (SRC / "Execution" / "CNoLossClose.mqh").read_text()
P = EA / "presets"


def _sets(name):
    return {l.split("=", 1)[0]: l.split("=", 1)[1].strip() for l in (P / name).read_text().splitlines() if "=" in l and not l.startswith(";")}


def test_off_by_default_and_exceptions_named():
    assert re.search(r"input bool\s+inp_NoLossClose\s*=\s*false", NLC)
    body = NLC.split("static bool Keep", 1)[1]
    assert body.index("if(!inp_NoLossClose) return false;") < body.index("PositionSelectByTicket")
    for ex in ("equity_floor", "EQUITY_FAST_CHECK", "fatal:PROP_FIRM", "kill_switch"):
        assert f'"{ex}"' in body
    assert "POSITION_PROFIT" in body and "POSITION_SWAP" in body


def test_every_close_call_is_guarded():
    """Each PositionClose / ClosePositionByTicket loop in the live code paths sits behind a Keep() check."""
    mix = (SRC / "Execution" / "CMixEngine.mqh").read_text()
    manage = mix[mix.index("CProfitLock::Manage(m_trade, tk"):]
    assert manage.count("m_trade.PositionClose(tk)") == 5
    assert manage.count("CNoLossClose::Keep(tk, m_s[i].name + ") == 5
    for part in manage.split("m_trade.PositionClose(tk)")[:5]:
        assert "CNoLossClose::Keep" in part.rsplit("MarkTry(tk)", 1)[0][-400:]
    g = (SRC / "Guards" / "CGuardCoordinator.mqh").read_text()
    safe = g[g.index("bool CloseOpenPositionSafely"):g.index("void EmergencyCloseAll")]
    assert "CNoLossClose::Keep(t, reason)" in safe
    emer = g[g.index("void EmergencyCloseAll"):g.index("bool ClosePositionByTicket")]
    assert emer.index("CNoLossClose::Keep(ticket, reason)") < emer.index("ClosePositionByTicket(ticket, reason)")
    fri = g[g.index('CancelAllPendingOrders("friday_cut")'):]
    assert 'CNoLossClose::Keep(t, "friday_cut")' in fri and "if(r <= 0 || keep) continue;" in fri
    news = (SRC / "Intelligence" / "CMSNREngine.mqh").read_text()
    assert 'CNoLossClose::Keep(t, "news de-risk")' in news.split("void NewsDerisk()", 1)[1]
    calls = 0
    for f in SRC.rglob("*.mq*"):
        s = "\n".join(l for l in f.read_text(errors="ignore").splitlines() if not l.strip().startswith("//"))
        calls += len(re.findall(r"\.PositionClose\(|ClosePositionByTicket\(", s))
    # 5 mix exits + news de-risk + the guard close helper (definition + 2 loops) + the Friday cut
    assert calls == 10, calls


def test_stop_is_never_widened():
    lock = (SRC / "Execution" / "CProfitLock.mqh").read_text()
    assert "if(sl > 0.0 && ((s > 0 && want < sl + step) || (s < 0 && want > sl - step))) return;" in lock


def test_presets():
    v24, v25, v25b = _sets("Demo_v24_size_10K.set"), _sets("Demo_v25_noloss_10K.set"), _sets("Demo_v25b_rule_10K.set")
    assert {k: v for k, v in v25.items() if v24.get(k) != v} == {"inp_NoLossClose": "1"}
    assert set(v24) <= set(v25)
    assert {k: v for k, v in v25b.items() if v25.get(k) != v} == {"inp_MixExitBrain": "0"}
    wf = (Path(__file__).resolve().parents[2] / ".github" / "workflows" / "gold-bot-deploy.yml").read_text()
    assert "Demo_v25_noloss_10K.set" in wf and "Demo_v25b_rule_10K.set" in wf
