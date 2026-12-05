"""A419: the session brain: how it is assembled, the EA's news trade and session switch, the presets."""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import session_brain as SB  # noqa: E402

MIX = (ROOT / "ea" / "phase5" / "EA_XAUUSD" / "Execution" / "CMixEngine.mqh").read_text()
PRESETS = ROOT / "ea" / "phase5" / "presets"


def test_build_keeps_v3_in_asia_and_london_and_news_in_new_york():
    t = pd.to_datetime(["2026-03-02 02:00", "2026-03-02 12:00", "2026-03-02 17:35", "2026-03-02 09:00", "2026-03-02 23:05"])
    v3 = pd.DataFrame(dict(strategy="x", t_in=t[:3], r=[1.0, 1.0, 1.0])); news = pd.DataFrame(dict(strategy="News drift", t_in=t[3:], r=[2.0, 2.0]))
    b = SB.build(v3, news, 0.5)
    assert b.t_in.tolist() == [t[0], t[1], t[4]] and b.w.tolist() == [1.0, 1.0, 0.5] and SB.NEWS_WEIGHTS == {"news at full risk": 1.0, "news at half risk": 0.5}


def test_buildable_list_is_donchian_in_asia_london_12h_everywhere_news_in_new_york():
    t = pd.read_csv(ROOT / "research" / "validation" / "session-brain-buildable-trades-2009-2026.csv")
    g = t.groupby(["strategy", "session"]).size().unstack(fill_value=0)
    assert len(t) == 1240 and g.loc["Donchian H4", "New York"] == 0 and g.loc["News drift", "New York"] == 326 and g.loc["News drift"].sum() == 326
    assert g.loc["12h buy"].sum() == 598 and g.loc["12h buy", "New York"] > 0 and abs(t.r.mean() - 237.3 / 1240) < 0.002


def test_ea_news_trade_mirrors_the_tested_rule():
    act = MIX[MIX.index("void Act(int i, datetime bar)"):MIX.index("void Housekeep()")]; n = act[act.index("if(m_s[i].kind == MIX_NEWS)"):act.index("if(m_s[i].kind == MIX_EMA9)")]
    for piece in ("KALPA_US_EVENTS_UTC[q] + noff + 120 * 60) == bar",            # the bar that just closed ends 125 minutes after the release
                  "if(nnow.hour < 16) return;",                                    # New York session only
                  "iBarShift(EA_SYMBOL, PERIOD_M5, nev - 600, true)",              # close 5 minutes before
                  "iBarShift(EA_SYMBOL, PERIOD_M5, nev + 115 * 60, true)",         # close 120 minutes after
                  "for(int q = h0 + 1; q <= h0 + 14; q++)", "double natr = ntr / 14.0;",
                  "if(MathAbs(nmove) < 1.0)", "double ndist = 2.0 * natr;", "Lot(i, ndist, nr_usd)", "RoomFor(nr_usd)", "OrderAllowed(nside, nlot, nen, why)", "if(Config.DryRun)",
                  "m_trade.Buy(nlot, EA_SYMBOL, 0, NormalizeDouble(nst, _Digits), 0, ncm)"):
        assert piece in n, piece
    assert act.index("GateOk(why)") < act.index("if(m_s[i].kind == MIX_NEWS)")
    assert re.search(r'Def\(22, "News drift",\s*PERIOD_M5,\s*MIX_NEWS,\s*0,\s*1, 288,\s*inp_W_NewsDrift\);', MIX) and "#define MIX_NEWS  4" in MIX
    assert "input double   inp_W_NewsDrift       = 0.0;" in MIX and "input int      inp_DonchLastEntryHour = 24;" in MIX and "if(dnow.hour > inp_DonchLastEntryHour) return;" in MIX
    import brain_v5 as W
    assert W.MIN_MOVE == 1.0 and W.WAIT == "125min" and W.HOLD == "24h"


def test_presets():
    kv = lambda name: dict(l.split("=", 1) for l in (PRESETS / name).read_text().splitlines() if "=" in l and not l.startswith(";"))
    s, v3 = kv("Demo_SessionBrain_10K.set"), kv("Demo_BrainV3_10K.set")
    assert {k: v for k, v in s.items() if k not in ("inp_DonchLastEntryHour", "inp_W_NewsDrift")} == v3 and s["inp_DonchLastEntryHour"] == "15" and s["inp_W_NewsDrift"] == "1.0"
    assert s["inp_MixMaxLot"] == "0.01" and s["inp_DryRun"] == "false" and "DEMO account only" in (PRESETS / "Demo_SessionBrain_10K.set").read_text().splitlines()[0]
    for name in ("Demo_Rebuild_10K.set", "Demo_BrainV3_10K.set", "Demo_Brain_10K.set", "E8_Pro_10K_challenge.set", "The5ers_HighStakes_10K_step1.set"):
        assert "inp_W_NewsDrift" not in (PRESETS / name).read_text() and "inp_DonchLastEntryHour" not in (PRESETS / name).read_text()
