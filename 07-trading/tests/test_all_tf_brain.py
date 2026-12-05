"""A420: the all-timeframes brain: the EA's H4 state and pullback signal, transcribed line for line, match the tested
Python rules; wiring, weights and preset."""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import all_tf_brain as A  # noqa: E402
import brain_v7 as B7  # noqa: E402
import new_families as N  # noqa: E402
import scalp_trend as S  # noqa: E402

MIX = (ROOT / "ea" / "phase5" / "EA_XAUUSD" / "Execution" / "CMixEngine.mqh").read_text()
PRESETS = ROOT / "ea" / "phase5" / "presets"


def _h4state(h, l, c):                                    # CMixEngine::H4State over bars 0..n-1
    s = 0
    for k in range(20, len(c)):
        hh20, ll20, hh10, ll10 = h[k - 1], l[k - 1], h[k - 1], l[k - 1]
        for j in range(k - 20, k):
            hh20 = max(hh20, h[j]); ll20 = min(ll20, l[j])
            if j >= k - 10:
                hh10 = max(hh10, h[j]); ll10 = min(ll10, l[j])
        if s == 1 and c[k] < ll10:
            s = 0
        elif s == -1 and c[k] > hh10:
            s = 0
        if s == 0:
            s = 1 if c[k] > hh20 else (-1 if c[k] < ll20 else 0)
    return s


def _pull(h, l, c, k, h4):                                # CMixEngine::PullSignal with k = last closed bar
    if k < 20 or h4 == 0:
        return 0, 0.0
    sma = sum(c[k - 19:k + 1]) / 20.0; tr = sum(max(h[j] - l[j], abs(h[j] - c[j - 1]), abs(l[j] - c[j - 1])) for j in range(k - 19, k + 1))
    sd = (sum((x - sma) ** 2 for x in c[k - 19:k + 1]) / 20.0) ** 0.5
    side = 1 if (h4 == 1 and c[k] < sma - 2 * sd) else (-1 if (h4 == -1 and c[k] > sma + 2 * sd) else 0)
    return side, 2.0 * tr / 20.0


def _m(n=60 * 24 * 30, seed=11):
    rng = np.random.default_rng(seed); c = 2000 + np.cumsum(rng.normal(0, 0.5, n)); o = np.r_[c[0], c[:-1]]
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c) + 0.2, low=np.minimum(o, c) - 0.2, close=c), index=pd.date_range("2026-03-02", periods=n, freq="1min"))


def test_mql_h4_state_equals_the_tested_state_at_every_bar():
    m = _m(); _, st = S.h4_state(m); b = m.resample("4h").agg(N.AGG).dropna(); h, l, c = b.high.values, b.low.values, b.close.values
    assert len(set(st)) == 3 and all(_h4state(h[:k + 1], l[:k + 1], c[:k + 1]) == st[k] for k in range(20, len(c)))


def test_mql_pullback_signal_equals_the_tested_entries():
    m = _m(); times, st = S.h4_state(m); sig = B7.entry_exit(m, "15min", times, st); b = m.resample("15min").agg(N.AGG).dropna(); h, l, c = b.high.values, b.low.values, b.close.values
    end = (b.index + pd.Timedelta("15min")).values; j = np.searchsorted(times, end, "right") - 1; h4 = np.where(j >= 0, st[np.maximum(j, 0)], 0)
    want = {}
    for k in range(20, len(c)):
        side, dist = _pull(list(h), list(l), list(c), k, int(h4[k]))
        if side:
            want[int(np.searchsorted(m.index.values, end[k]))] = (side, dist)
    got = {int(e): (int(s), float(d)) for e, s, d in zip(sig.ei, sig.side, sig.stop_dist)}
    assert len(got) > 10 and set(got) == set(want) and all(got[e][0] == want[e][0] and abs(got[e][1] - want[e][1]) < 1e-9 for e in got)


def test_ea_wiring_for_the_lower_timeframes():
    assert "#define MIX_N 27" in MIX and "#define MIX_PULL  5" in MIX
    for n, name, tf, kind, w in ((23, "Donchian H1", "PERIOD_H1", "MIX_DONCH", "inp_W_DonchH1"), (24, "Donchian M30", "PERIOD_M30", "MIX_DONCH", "inp_W_DonchM30"),
                                 (25, "Pullback M15", "PERIOD_M15", "MIX_PULL", "inp_W_PullM15"), (26, "Pullback M5", "PERIOD_M5", "MIX_PULL", "inp_W_PullM5")):
        assert re.search(rf'Def\({n}, "{name}",\s*{tf},\s*{kind},\s*0,\s*1, 20000, {w}\);', MIX) and re.search(rf"input double   {w}\s*= 0\.0;", MIX)
    act = MIX[MIX.index("void Act(int i, datetime bar)"):MIX.index("void Housekeep()")]
    assert "if(m_s[i].tf != PERIOD_H4 && H4State() != dside) return;" in act
    p = act[act.index("if(m_s[i].kind == MIX_PULL)"):act.index("if(m_s[i].kind == MIX_NEWS)")]
    for piece in ("> 300) return;", "if(pnow.hour > inp_DonchLastEntryHour) return;", "PullSignal(b, H4State(), pside, pdist)", "SendMarket(i, bar, pside, pdist);"):
        assert piece in p, piece
    assert act.index("GateOk(why)") < act.index("if(m_s[i].kind == MIX_PULL)")
    send = MIX[MIX.index("void SendMarket("):MIX.index("bool Ema9Signal(")]
    assert send.index("Lot(i, dist, r_usd)") < send.index("RoomFor(r_usd)") < send.index("OrderAllowed(side, lot, en, why)") < send.index("if(Config.DryRun)") < send.index("m_trade.Buy(")
    hk = MIX[MIX.index("void Housekeep()"):]; x = hk[hk.index("if(m_s[i].kind == MIX_PULL)"):hk.index("datetime opened = (datetime)PositionGetInteger(POSITION_TIME);")]
    assert "iTime(EA_SYMBOL, PERIOD_H4, 1)" in x and "if(H4State() == pos_side) { m_s[i].exit_bar = hbar; continue; }" in x and "m_trade.PositionClose(tk)" in x


def test_weights_preset_and_committed_list():
    assert A.WEIGHTS == {"Donchian H1 (H4 trend, Asia/London)": 0.5, "Donchian M30 (H4 trend, Asia/London)": 0.35, "X 15min entry, H4 exit": 0.25, "X 5min entry, H4 exit": 0.125}
    kv = lambda name: dict(l.split("=", 1) for l in (PRESETS / name).read_text().splitlines() if "=" in l and not l.startswith(";"))
    a, s = kv("Demo_AllTF_10K.set"), kv("Demo_SessionBrain_10K.set"); extra = dict(inp_W_DonchH1="0.5", inp_W_DonchM30="0.35", inp_W_PullM15="0.25", inp_W_PullM5="0.125")
    assert {k: v for k, v in a.items() if k not in extra} == s and {k: a[k] for k in extra} == extra and a["inp_MixMaxLot"] == "0.01"
    head = (PRESETS / "Demo_AllTF_10K.set").read_text().splitlines()
    assert "DEMO account only" in head[0] and "not for a prop challenge" in head[0] and "110 of 186" in head[3]
    for name in ("Demo_SessionBrain_10K.set", "Demo_BrainV3_10K.set", "Demo_Rebuild_10K.set"):       # E8_Pro_10K_brain.set carries them at earned size since A421 (test_brain_enhance.py)
        assert "inp_W_PullM15" not in (PRESETS / name).read_text() and "inp_W_DonchH1" not in (PRESETS / name).read_text()
    t = pd.read_csv(A.CSV); g = t.groupby("timeframe").agg(n=("r", "size"), w=("w", "first"))
    assert len(t) == 9493 and g.n.to_dict() == {"12h": 598, "H1": 966, "H4": 316, "M15": 2289, "M30": 1835, "M5": 3163, "news": 326} and g.w["M5"] == 0.125
