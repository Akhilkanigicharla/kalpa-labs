"""A402: Donchian H4 in the EA: the MQL5 rule, transcribed line for line, gives the same signals and exits as the tested
Python rule; the wiring (off by default, market order, channel exit, preset) is as designed."""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import new_families as N  # noqa: E402

MIX = (ROOT / "ea" / "phase5" / "EA_XAUUSD" / "Execution" / "CMixEngine.mqh").read_text()
PRESETS = ROOT / "ea" / "phase5" / "presets"


def _signal(h, l, c, k):                                  # CMixEngine::DonchSignal with k = last closed bar
    if k < 21:
        return 0, 0.0
    hh, ll, tr = h[k - 1], l[k - 1], 0.0
    for j in range(k - 20, k):
        hh = max(hh, h[j]); ll = min(ll, l[j])
    for j in range(k - 19, k + 1):
        tr += max(h[j] - l[j], abs(h[j] - c[j - 1]), abs(l[j] - c[j - 1]))
    return (1 if c[k] > hh else (-1 if c[k] < ll else 0)), 2.0 * tr / 20.0


def _exit(h, l, c, k, side):                              # CMixEngine::DonchExit
    hh, ll = h[k - 1], l[k - 1]
    for j in range(k - 10, k):
        hh = max(hh, h[j]); ll = min(ll, l[j])
    return c[k] < ll if side == 1 else c[k] > hh


def test_mql_rule_equals_the_tested_python_rule_on_random_bars():
    rng = np.random.default_rng(5); n = 600; c = 2000 + np.cumsum(rng.normal(0, 6, n)); o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + rng.random(n) * 3; l = np.minimum(o, c) - rng.random(n) * 3
    b = pd.DataFrame(dict(open=o, high=h, low=l, close=c)); pc = b.close.shift(1)
    atr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1).rolling(20).mean().values
    up = (b.close > b.high.rolling(20).max().shift(1)).values; dn = (b.close < b.low.rolling(20).min().shift(1)).values
    xl = (b.close < b.low.rolling(10).min().shift(1)).values; xs = (b.close > b.high.rolling(10).max().shift(1)).values
    hits = 0
    for k in range(21, n):
        side, dist = _signal(h, l, c, k)
        assert side == (1 if up[k] else (-1 if dn[k] else 0)) and abs(dist - 2.0 * atr[k]) < 1e-9
        assert _exit(h, l, c, k, 1) == bool(xl[k]) and _exit(h, l, c, k, -1) == bool(xs[k]); hits += side != 0
    assert hits > 30
    assert N.donchian.__defaults__ == (20, 10, 2.0)


def test_mql_source_has_the_same_loops():
    sig = MIX[MIX.index("bool DonchSignal("):MIX.index("int DonchExit(")]; ex = MIX[MIX.index("int DonchExit("):MIX.index("bool Ema9Signal(")]
    for piece in ("if(k < 21) return false;", "for(int j = k - 20; j <= k - 1; j++)", "for(int j = k - 19; j <= k; j++)", "dist = 2.0 * tr / 20.0;",
                  "side = (b.c[k] > hh) ? 1 : ((b.c[k] < ll) ? -1 : 0);"):
        assert piece in sig, piece
    for piece in ("for(int j = k - 10; j <= k - 1; j++)", "if(side == 1) return (b.c[k] < ll) ? 1 : 0;", "return (b.c[k] > hh) ? 1 : 0;"):
        assert piece in ex, piece


def test_wiring_off_by_default_market_order_no_target_channel_exit():
    assert "#define MIX_N 23" in MIX and "#define MIX_DONCH 3" in MIX and "input double   inp_W_DonchH4         = 0.0;" in MIX
    assert re.search(r'Def\(21, "Donchian H4",\s*PERIOD_H4,\s*MIX_DONCH,\s*0,\s*1, 20000, inp_W_DonchH4\);', MIX)
    act = MIX[MIX.index("void Act(int i, datetime bar)"):MIX.index("void Housekeep()")]; d = act[act.index("if(m_s[i].kind == MIX_DONCH)"):act.index("if(m_s[i].kind == MIX_NEWS)")]
    for piece in ("> 300) return;", "DonchSignal(b, dside, ddist)", "Lot(i, ddist, dr_usd)", "RoomFor(dr_usd)", "OrderAllowed(dside, dlot, den, why)", "if(Config.DryRun)",
                  "m_trade.Buy(dlot, EA_SYMBOL, 0, NormalizeDouble(dst, _Digits), 0, dcm)", "m_trade.Sell(dlot, EA_SYMBOL, 0, NormalizeDouble(dst, _Digits), 0, dcm)"):
        assert piece in d, piece
    assert act.index("GateOk(why)") < act.index("if(m_s[i].kind == MIX_DONCH)")              # entries stay behind the gate
    hk = MIX[MIX.index("void Housekeep()"):]; x = hk[hk.index("if(m_s[i].kind == MIX_DONCH)"):hk.index("datetime opened = (datetime)PositionGetInteger(POSITION_TIME);")]
    assert "DonchExit(i, xside)" in x and "m_trade.PositionClose(tk)" in x and x.rstrip().endswith("continue;\n         }".rstrip()) and "exit_bar" in x


def test_brain_v3_preset_runs_the_two_strategies_at_demo_size():
    kv = lambda name: dict(l.split("=", 1) for l in (PRESETS / name).read_text().splitlines() if "=" in l and not l.startswith(";"))
    v3, base = kv("Demo_BrainV3_10K.set"), kv("Demo_Rebuild_10K.set")
    on = sorted(k for k, v in v3.items() if k.startswith("inp_W_") and float(v) > 0)
    assert on == ["inp_W_DonchH4", "inp_W_FreshLongH12"] and float(v3["inp_BrainMin"]) == 0.0 and v3["inp_MixMaxLot"] == "0.01" and v3["inp_DryRun"] == "false"
    assert {k: v for k, v in v3.items() if k not in ("inp_W_DonchH4", "inp_BrainMin")} == base and "inp_MixTargetR" not in v3
    for name in ("Demo_Rebuild_10K.set", "Demo_Brain_10K.set", "E8_Pro_10K_challenge.set", "The5ers_HighStakes_10K_step1.set"):      # A414: E8_Pro_10K_brain.set now holds brain v3, log-only
        assert "inp_W_DonchH4" not in (PRESETS / name).read_text()
    assert "DEMO account only" in (PRESETS / "Demo_BrainV3_10K.set").read_text().splitlines()[0]
