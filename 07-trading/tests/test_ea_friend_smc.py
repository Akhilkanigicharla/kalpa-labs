"""A468: CMixEngine.SmcSignal (the friend's M15 state machine replayed over the last 400 bars), transcribed line for line,
fires on the same bars with the same side and stop as research/friend_smc.py signals() on random minute data."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import friend_smc as FS  # noqa: E402
import new_families as N  # noqa: E402
sys.path.insert(0, str(ROOT / "tests"))
from test_ea_v11 import _m1  # noqa: E402

MIX = (ROOT / "ea" / "phase5" / "EA_XAUUSD" / "Execution" / "CMixEngine.mqh").read_text()


def _mql(f, h1, uh, q):
    """SmcSignal for closed bar q of M15 frame f. Returns (side, stop) or None."""
    a0 = max(0, q - 399); o, h, l, c = (f[x].values[a0:q + 1] for x in ("open", "high", "low", "close")); n = len(c)
    if n < 120:
        return None
    e9 = e21 = c[0]; hasH = hasL = armL = armS = fvgL = fvgS = chL = chS = False
    swH = swL = sweepLo = sweepHi = tgtH = tgtL = runLo = runHi = 0.0; ageL = ageS = 0
    for i in range(1, n):
        e9 += (c[i] - e9) * 2 / 10; e21 += (c[i] - e21) * 2 / 22
        if i < 6:
            continue
        cc = i - 2; isH = all(h[j] < h[cc] for j in range(i - 4, i + 1) if j != cc); isL = all(l[j] > l[cc] for j in range(i - 4, i + 1) if j != cc)
        if isH:
            swH, hasH = h[cc], True
        if isL:
            swL, hasL = l[cc], True
        bullF, bearF = l[i] > h[i - 2], h[i] < l[i - 2]
        if not armL and hasL and l[i] < swL and c[i] > swL and hasH:
            armL, sweepLo, tgtH, runLo, fvgL, ageL = True, l[i], swH, l[i], False, 0
        elif armL:
            ageL += 1; runLo = min(runLo, l[i]); fvgL = fvgL or bullF
            if l[i] < sweepLo or ageL > 12:
                armL = False
        if not armS and hasH and h[i] > swH and c[i] < swH and hasL:
            armS, sweepHi, tgtL, runHi, fvgS, ageS = True, h[i], swL, h[i], False, 0
        elif armS:
            ageS += 1; runHi = max(runHi, h[i]); fvgS = fvgS or bearF
            if h[i] > sweepHi or ageS > 12:
                armS = False
        chL = armL and c[i] > tgtH; chS = armS and c[i] < tgtL
        if i < n - 1:
            armL = armL and not chL; armS = armS and not chS
    if not (chL or chS):
        return None
    a = np.mean([max(h[j] - l[j], abs(h[j] - c[j - 1]), abs(l[j] - c[j - 1])) for j in range(n - 14, n)])
    b0 = f.index[q] + pd.Timedelta("15min"); hh = h1[h1.index < b0.floor("1h")].close.values[-300:]
    if len(hh) < 60:
        return None
    H9 = H21 = hh[0]
    for x in hh[1:]:
        H9 += (x - H9) * 2 / 10; H21 += (x - H21) * 2 / 22
    if not (13 <= uh[q + 1] < 19):
        return None
    if chL and e9 > e21 and H9 > H21 and fvgL:
        return 1, runLo - 0.10 * a
    if chS and e9 < e21 and H9 < H21 and fvgS:
        return -1, runHi + 0.10 * a
    return None


def test_smc_signal_matches_research():
    m = _m1(120, 11, vol=0.7); sig = FS.signals(m)
    f = m.resample("15min").agg(N.AGG).dropna(); h1 = m.resample("1h").agg(N.AGG).dropna(); uh = FS.utc_hour(f.index)
    res = {}
    for e, s, sp in zip(sig.ei, sig.side, sig.stop_px):
        q = f.index.searchsorted(m.index[int(e)]) - 1; res[int(q)] = (int(s), float(sp))
    late = {q: v for q, v in res.items() if q >= 600}
    assert len(late) >= 3
    for q in range(600, len(f) - 1):
        r = _mql(f, h1, uh, q)
        if q in late:
            assert r is not None and r[0] == late[q][0] and abs(r[1] - late[q][1]) < 1e-6, q
        else:
            assert r is None, q


def test_wiring_and_presets():
    for t in ("#define MIX_N 32", "#define MIX_SMC  10", "inp_W_FriendSMC       = 0.0;", "if(m_smc_n >= 2) return;", "sen + ss * 5.0 * MathAbs(sen - sst), 0.05);",
              'Def(31, "Friend SMC M15",         PERIOD_M15, MIX_SMC,    0,  1, 96,', "if(uh < 13 || uh >= 19) return false;"):
        assert t in MIX, t
    P = ROOT / "ea" / "phase5" / "presets"
    for sz in ("10K", "100K"):
        p = (P / f"Demo_v13_FTMO2Step_{sz}.set").read_text()
        assert "inp_W_FriendSMC=1.0" in p and "inp_FirmDailyLossPct=5.0" in p and "inp_MixMLGate=true" in p
        assert "inp_W_FriendSMC" not in (P / f"Demo_v12_{sz}.set").read_text()      # off where F1 failed (FTMO 1-Step guards)
