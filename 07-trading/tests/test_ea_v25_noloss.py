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
    # A589: one more spread in hand before any bot close, so a wide-spread minute (reopen, news) waits
    assert "if(pl >= (inp_NoLossCloseBuf + MathMax(spr, 0.0)) * vol * (cs > 0 ? cs : 100.0)) return false;" in body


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
    # A666: banking at the profit target has its own guard: a trade not in profit after costs returns before the close
    bank = g[g.index("int BankOne("):g.index("void BankAtTarget()")]
    assert bank.index("return 0;") < bank.index("ClosePositionByTicket(") and g[g.index("void BankAtTarget()"):g.index("bool CloseOpenPositionSafely")].count("ClosePositionByTicket(") == 0
    # 5 mix exits + news de-risk + the guard close helper (definition + 2 loops) + the Friday cut + banking
    assert calls == 11, calls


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


def test_floor_off_switch_v26():
    """A588: Akhil 25 Dec "Remove the floor" (demo). With inp_FloorOff the floor is $1, every floor close, the lock and
    the floor checks are skipped; default off, so real-money presets keep their floor."""
    cfg = (SRC / "Core" / "CConfig.mqh").read_text()
    assert re.search(r"input bool\s+inp_FloorOff\s*=\s*false", cfg)
    assert "EquityFloor     = inp_FloorOff ? 1.0 : (inp_EquityFloor != 0) ? inp_EquityFloor" in cfg
    assert "if(!inp_FloorOff && EquityFloor <= inp_AccountSize" in cfg and "floor_off=%d" in cfg
    pf = (SRC / "Guards" / "CPropFirmGuard.mqh").read_text()
    assert "if(m_lock_engaged && !inp_FloorOff)" in pf and "if(!inp_FloorOff && ctx.equity > 0.0 && ctx.equity <= FloorNow())" in pf
    g = (SRC / "Guards" / "CGuardCoordinator.mqh").read_text()
    assert "if(!inp_FloorOff && eq <= FloorNow())" in g and "if(!inp_FloorOff && current_equity > 0.0 && current_equity <= FloorNow())" in g
    # every other floor use compares against FloorNow()/Config.EquityFloor, which is $1 with the switch on
    eq_guard = (SRC / "Guards" / "CEquityGuard.mqh").read_text()
    assert "double floor = Config.EquityFloor;" in eq_guard and "if(m_tier3_threshold <= 0.0)" in eq_guard   # tier 3 = $1 > 0: no init error
    mix = (SRC / "Execution" / "CMixEngine.mqh").read_text(); ps = (SRC / "Execution" / "CPositionSizer.mqh").read_text()
    assert "if(at_stops < FloorNow())" in mix and "if(equity <= FloorNow())" in ps
    v25, v26 = _sets("Demo_v25_noloss_10K.set"), _sets("Demo_v26_nofloor_10K.set")
    assert {k: v for k, v in v26.items() if v25.get(k) != v} == {"inp_FloorOff": "1"} and set(v25) <= set(v26)
    for real in P.glob("E8_*.set"):
        assert _sets(real.name).get("inp_FloorOff", "0") in ("0", "false")


def test_floor_crossing_both_ways():
    """$9,300 crossing in both directions, on a line-by-line Python mirror of the floor checks (MetaTrader's own
    tester cannot run here): with the switch on nothing fires at, below or back above $9,300; with it off the old
    floor fires below and only below."""
    def fires(eq, off, floor=9300.0):
        f = 1.0 if off else floor
        fast = (not off) and eq <= f                       # CGuardCoordinator FastSafetyCheck + equity fast check
        lock = (not off) and eq > 0 and eq <= f            # CPropFirmGuard P1
        tier3 = eq <= f                                    # CEquityGuard tier 3 (threshold = floor)
        room = eq < f                                      # CMixEngine floor room / CPositionSizer
        return fast or lock or tier3 or room
    path = [9748.4, 9400, 9300.01, 9300, 9299.99, 9000, 8000, 9299.99, 9300, 9500, 9748.4]
    assert not any(fires(e, True) for e in path)
    assert [fires(e, False) for e in path] == [e <= 9300 for e in path]


def test_brain_clock_is_server_time():
    """A590: the exit brain and lot sizer were trained on the trade list's server-clock hour (hour 0 = daily break, 1 trade
    in 13,348), so the EA must not shift the entry time to UTC."""
    eb = (SRC / "Execution" / "CExitBrain.mqh").read_text()
    feat = eb.split("static bool Features(", 1)[1][:900]
    assert "TimeToStruct(CClock::ResearchTime(t_open), u);" in feat and "TimeGMT()" not in feat
