"""T0062-T0064: Xauusd.gang "3-step sniper entry" reel (Akhil, 19 Dec 2026 01:44 IST): the A502 recipe (1H sweep of the
previous hour, 15M sweep confirmation) with step 3 changed to a 5M order block: buy the top of the last down M5 bar
before the bar that closes above it, stop under the block, target the previous 1H high. Mirror for sells.
Rules: research/reel-sniper-ob-2026-12-19.md section 1 (written before any result).
Usage (from 07-trading): python3 research/reel_sniper_ob.py /tmp/oanda_m1.parquet
Research only, not investment advice. The bot is not changed by this script."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import reel_sniper as R  # noqa: E402

OUT = HERE.parent / "reports" / "reel-sniper-ob-2026-12-19.json"
NAME = "Reel sniper OB M5"


def order_block(t, o, h, l, c, t0, t1, s, L, T):
    """First M5 bar k (start before t1) whose bar k-1 starts at or after t0, is against s (down bar for a buy) and is
    closed through by bar k (close above bar k-1's high for a buy). Returns (k, entry = near edge of bar k-1, far edge).
    Cancel (None) if a bar from t0 on trades past L or reaches T first."""
    a, b = np.searchsorted(t, t0), np.searchsorted(t, t1)
    for k in range(a, b):
        if (s == 1 and (l[k] < L or h[k] >= T)) or (s == -1 and (h[k] > L or l[k] <= T)):
            return None
        if k - 1 < a:
            continue
        if s == 1 and c[k - 1] < o[k - 1] and c[k] > h[k - 1]:
            return k, float(h[k - 1]), float(l[k - 1])
        if s == -1 and c[k - 1] > o[k - 1] and c[k] < l[k - 1]:
            return k, float(l[k - 1]), float(h[k - 1])
    return None


def signals(m: pd.DataFrame, stop_at: str = "block", min_rr: float = 0.0, fr=None) -> pd.DataFrame:
    """stop_at "block": stop past the order block's far edge (the reel). "sweep": stop past the 1H sweep (A502)."""
    import new_families as N
    fr = fr or R.frames(m)
    th, oh, hh, lh, ch = R.arr(fr["1h"]); t15, _, h15, l15, c15 = R.arr(fr["15min"]); t5, o5, h5, l5, c5 = R.arr(fr["5min"])
    mt, mh, ml = m.index.values, m.high.values, m.low.values
    rows, busy = [], np.datetime64("1970-01-01")
    for i, s, L, T in R.sweeps(th, oh, hh, lh, ch):
        t_arm = th[i] + R.H
        if t_arm < busy:
            continue
        j = R.confirm(t15, h15, l15, c15, t_arm, t_arm + R.W15, s, L, T)
        if j is None:
            continue
        t_c = t15[j] + R.M15
        g = order_block(t5, o5, h5, l5, c5, t15[j], t_c + R.W5, s, L, T)
        if g is None:
            continue
        k, entry, far = g
        stop = (far if stop_at == "block" else L) - s * R.PAD
        t_f = max(t5[k] + R.M5, t_c)
        i0, i1 = np.searchsorted(mt, t_f), np.searchsorted(mt, t_f + R.WFILL)
        f = R.fill(mt, mh, ml, i0, i1, s, entry, stop + s * R.PAD, T)
        if f is None:
            continue
        ei = f + 1
        if ei >= len(mt) - 1:
            continue
        risk, reward = s * (entry - stop), s * (T - entry)
        if risk < N.MIN_RISK or reward <= 0 or reward < min_rr * risk:
            continue
        xi = min(int(np.searchsorted(mt, mt[ei] + R.HOLD)) - 1, len(mt) - 1)
        if xi > ei:
            rows.append((ei, s, stop, T, xi)); busy = mt[xi]
    if not rows:
        return N._sig(np.array([], np.int64), np.array([], np.int64), np.array([], np.int64))
    e, s_, sp, tp, x = (np.array(v) for v in zip(*rows))
    return N._sig(e, s_, x, stop_px=sp.astype(float), tgt_px=tp.astype(float))


def money(m: pd.DataFrame, t: pd.DataFrame) -> dict:
    old = R.NAME; R.NAME = NAME
    try:
        return R.money(m, t)
    finally:
        R.NAME = old


def main(path, out: Path = OUT) -> dict:
    import live_gates as L
    import new_families as N
    import volume_profile as VP
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); fr = R.frames(m); res = {}; lists = {}
    for tid, stop_at, rr in (("T0062 reel OB, stop under the block (judged)", "block", 0.0),
                             ("T0063 reel OB, stop under the 1H sweep (info)", "sweep", 0.0),
                             ("T0064 reel OB, only 3R or more (info)", "block", 3.0)):
        s, t = VP.test(m, closed, signals(m, stop_at, rr, fr), "2018-01-01"); res[tid] = s; lists[tid] = t; print(tid, s, flush=True)
        side = {k: round(float(v.r.mean()), 3) for k, v in t.groupby("side")}; res[tid]["avg_r_by_side"] = side
    key = "T0062 reel OB, stop under the block (judged)"; t = lists[key]
    t.assign(r=t.r.round(3)).to_csv(HERE / "validation" / "reel-sniper-ob-trades-2009-2026.csv", index=False)
    step1 = res[key]["passed"]; mres = money(m, t); res["step 2 money test vs v1.6"] = mres
    res["verdict"] = ("passes step 1 and step 2" if step1 and mres["passes"] else "passes step 1, fails step 2" if step1
                      else "fails step 1 (step 2 shown for info only)")
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(res, indent=1, default=float))
    print("VERDICT", res["verdict"]); return res


if __name__ == "__main__":
    main(sys.argv[1])
