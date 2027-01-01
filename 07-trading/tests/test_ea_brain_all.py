"""A491: the ML brain check in front of every entry, and the VWAP fail setup (12 Dec 2026).

Checks that the EA computes the same brain inputs as research/brain_all.py, that every entry path asks the brain,
that the VWAP fail rules match research/vwap_breakout_fail.py, and that the v1.5 demo preset is v1.4 plus the two
switches. Research only, not investment advice."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EA = ROOT / "ea" / "phase5" / "EA_XAUUSD"
PRESETS = ROOT / "ea" / "phase5" / "presets"
sys.path.insert(0, str(ROOT / "research"))
import brain_all as B  # noqa: E402

MIX = (EA / "Execution" / "CMixEngine.mqh").read_text()
BA = (EA / "Execution" / "CBrainAll.mqh").read_text()


def _kv(name):
    return dict(l.split("=", 1) for l in (PRESETS / name).read_text().splitlines() if l and not l.startswith(";"))


def _mql_inputs(r: pd.DataFrame, ti: pd.Timestamp, side: int, dist: float) -> np.ndarray:
    """Line-by-line Python copy of CBrainAll::Inputs (r = closed M5 bars, oldest first)."""
    n = len(r); atr = r.high.iloc[0] - r.low.iloc[0]; ema = r.close.iloc[0]; atrs = [atr]
    h, l, c = r.high.values, r.low.values, r.close.values
    for k in range(1, n):
        pc = c[k - 1]; tr = max(h[k] - l[k], abs(h[k] - pc), abs(l[k] - pc))
        atr += (tr - atr) / 14.0; atrs.append(atr); ema += (c[k] - ema) * 2.0 / 51.0
    L = n - 1; m = min(5760, n); atr_mean = sum(atrs[n - m:]) / m
    mom = c[L] - c[L - 12]
    day = r.index[L].normalize(); sel = r.index >= day
    hi, lo = h[sel].max(), l[sel].min()
    hr = ti.hour + ti.minute / 60
    clip = lambda v: max(-B.CLIP, min(B.CLIP, v))
    return np.array([clip(np.sin(2 * np.pi * hr / 24)), clip(np.cos(2 * np.pi * hr / 24)), clip(dist / atr), clip(side * (c[L] - ema) / atr),
                     clip(side * mom / atr), clip(atr / atr_mean), clip((hi - lo) / atr), side])


def _prices(days=40, seed=3):
    idx = pd.date_range("2025-03-03", periods=days * 1440, freq="1min"); idx = idx[idx.dayofweek < 5]
    rng = np.random.default_rng(seed); c = 2900 + np.cumsum(rng.normal(0, 0.25, len(idx)))
    o = np.r_[c[0], c[:-1]]; hi = np.maximum(o, c) + rng.uniform(0, 0.3, len(idx)); lo = np.minimum(o, c) - rng.uniform(0, 0.3, len(idx))
    return pd.DataFrame(dict(open=o, high=hi, low=lo, close=c), index=idx)


def test_ea_inputs_match_the_research_inputs():
    m = _prices(); f = B.m5(m)
    for ti, side, dist in ((pd.Timestamp("2025-04-08 14:37"), 1, 3.2), (pd.Timestamp("2025-04-10 03:05"), -1, 7.5)):
        t = pd.DataFrame(dict(t_in=[ti], side=["buy" if side == 1 else "sell"], entry=[100.0], stop=[100.0 - side * dist]))
        py = B.features(f, t)[B.FEATURES].values[0]
        bars = f[f.index <= ti - pd.Timedelta("5min")].tail(6400)
        ea = _mql_inputs(bars[["open", "high", "low", "close"]], ti, side, dist)
        # the EA starts its averages 6,400 bars back instead of at the first bar: allow a small warm-up difference
        assert np.allclose(py, ea, rtol=0.02, atol=0.02), (py, ea)


def test_every_entry_path_asks_the_brain():
    act = MIX[MIX.index("void Act(int i, datetime bar)"):MIX.index("void Housekeep()")]
    assert MIX.count("if(!BrainAllPass(i, side, dist)) return;") == 2                       # SendMarket and SendBracket
    assert "if(!BrainAllPass(i, dside, ddist)) return;" in act                             # Donchian market entry
    assert "if(!BrainAllPass(i, nside, ndist)) return;" in act                             # news drift
    assert "if(!BrainAllPass(i, lside, dist)) return;" in act                              # limit orders, when placed
    assert act.count("m_trade.Buy(") == 3 and act.count("BrainAllPass(") == 3              # Donchian, news and EMA9 send inline; EMA9 is never on
    body = MIX[MIX.index("bool BrainAllPass(int i, int side, double dist)"):MIX.index("void SendMarket(")]
    assert 'ML brain inputs not ready: skipped"); return false;' in body                    # no inputs = no trade
    assert "bool ok = (p >= cut);" in body and "return ok || !block || CMinTrades::Take(m_s[i].name, \"ML brain\");" in body   # A596: the minimum may pass a brain skip, never a guard


def test_brain_covers_every_v15_setup_outside_the_tree_gate():
    on = {k for k, v in _kv("Demo_v15_brain_10K.set").items() if k.startswith("inp_W_") and float(v) > 0}
    tree = {"inp_W_DonchH1", "inp_W_DonchM30", "inp_W_PullM15", "inp_W_PullM5"}            # A443 gate (MlMember)
    slots = [int(x) for x in re.search(r"BA_SETUP\[BA_NS\] = \{([^}]*)\}", BA).group(1).split(",")]
    by_input = {re.search(r"Def\((\d+),[^;]*?(inp_W_\w+)\);", line).group(2): int(re.search(r"Def\((\d+),", line).group(1))
                for line in MIX.splitlines() if line.strip().startswith("Def(")}
    for w in on - tree:
        assert by_input[w] in slots, w
    assert sorted(slots) == sorted(B.SETUPS)


def test_vwap_fail_rules_match_research():
    import vwap_wave as VW
    sig = MIX[MIX.index("bool VwfSignal("):MIX.index("//--- A461: research/exhaustion_mean.py")]
    assert VW.K == 2.0 and "up = vw + 2.0 * sd; dn = vw - 2.0 * sd;" in MIX
    assert VW.WARM == 60 and VW.LAST == 22 * 60 and "if(mins < 60 || mins > 22 * 60) return false;" in sig
    assert VW.MAX_DAY == 3 and "if(m_vwf_n >= 3) return false;" in sig
    assert VW.PAD == 0.10 and "MathMax(f[0].high, f[1].high) + 0.10 : MathMin(f[0].low, f[1].low) - 0.10;" in sig
    assert "(f[0].close > uk && f[1].close < uq) ? -1 : (f[0].close < dk && f[1].close > dq) ? 1 : 0;" in sig
    assert "side = s; tp = vq;" in sig
    assert "m_s[i].kind == MIX_EMT || m_s[i].kind == MIX_VWF" in MIX                       # 23:45 day-end exit
    assert '"VWAP fail M5",           PERIOD_M5,  MIX_VWF' in MIX


def test_v15_preset_is_v14_plus_the_brain_switch():
    a, b = _kv("Demo_v14_E8rules_10K.set"), _kv("Demo_v15_brain_10K.set")
    assert {k: v for k, v in b.items() if k not in a} == {"inp_MixBrainAll": "true", "inp_W_VwapFail": "0.0"}   # VWAP fail lost on the MetaQuotes list
    assert {k: v for k, v in b.items() if k in a} == a
    span = int(re.search(r"#define MIX_MAGIC_SPAN\s+(\d+)", (EA / "Include" / "Defines.mqh").read_text()).group(1))
    assert span >= 33 and "#define MIX_N 34" in MIX
