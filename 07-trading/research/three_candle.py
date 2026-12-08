"""A456: "3 Candle Top Down" (trial 604): daily PDL/PDH sweep bias, 1H sweep-and-reject, 5-min order-block retest,
target the 1H range high. From Akhil's reel (8 Dec 2026).

Rules: research/validation/three-candle-2026-12-09.md section 1 (committed before results, fc219c8).
Usage (from 07-trading): python3 research/three_candle.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import new_families as N  # noqa: E402
import reel_methods as R  # noqa: E402

OUT = HERE.parent / "reports" / "three-candle-2026-12-09.json"
V = HERE / "validation"
PAD, LOOK, WAIT = 0.10, 6, np.timedelta64(2, "h")
AGG5 = dict(open="first", high="max", low="min", close="last", pos="last")


def bias(f5: pd.DataFrame, pdh: float, pdl: float):
    """(side, time of the bar close that set it) or (0, None)."""
    lo = np.minimum.accumulate(f5.low.values); hi = np.maximum.accumulate(f5.high.values); c = f5.close.values
    L = (lo < pdl) & (c > pdl); S = (hi > pdh) & (c < pdh)
    for k in range(len(f5)):
        if L[k] and S[k]:
            return 0, None
        if L[k] or S[k]:
            return (1 if L[k] else -1), f5.index[k] + pd.Timedelta("5min")
    return 0, None


def day_signal(g: pd.DataFrame, pdh: float, pdl: float, idx: np.ndarray, low: np.ndarray, high: np.ndarray, cut: int):
    f5 = g.resample("5min").agg(AGG5).dropna()
    s, t0 = bias(f5, pdh, pdl)
    if s == 0:
        return None
    h1 = g.resample("1h").agg(AGG5).dropna(); hs = h1.index
    for k in range(1, len(h1)):
        if hs[k] < t0:
            continue
        ok = (h1.low.iat[k] < h1.low.iat[k - 1] and h1.close.iat[k] > h1.low.iat[k - 1]) if s == 1 else \
             (h1.high.iat[k] > h1.high.iat[k - 1] and h1.close.iat[k] < h1.high.iat[k - 1])
        if not ok:
            continue
        tgt = h1.high.iat[k - 1] if s == 1 else h1.low.iat[k - 1]; t1 = hs[k] + pd.Timedelta("1h")
        q0 = int(np.searchsorted(f5.index.values, t1.to_datetime64()))
        o, h, l, c, p = (f5[x].values for x in ("open", "high", "low", "close", "pos"))
        for q in range(max(q0, LOOK), len(f5)):
            brk = c[q] > h[q - LOOK:q].max() if s == 1 else c[q] < l[q - LOOK:q].min()
            if not brk:
                continue
            obs = [j for j in range(q - LOOK, q) if (c[j] < o[j] if s == 1 else c[j] > o[j])]
            if not obs:
                return None
            j = obs[-1]; edge = h[j] if s == 1 else l[j]; stop = l[j] - PAD if s == 1 else h[j] + PAD
            a = int(p[q]) + 1; b = int(np.searchsorted(idx, idx[int(p[q])] + WAIT))
            touch = np.flatnonzero(low[a:b] <= edge) if s == 1 else np.flatnonzero(high[a:b] >= edge)
            if not len(touch):
                return None
            ei = a + int(touch[0]) + 1
            if ei >= cut or (s == 1 and tgt <= edge) or (s == -1 and tgt >= edge):
                return None
            return ei, s, stop, tgt, cut
        return None
    return None


def signals(m: pd.DataFrame) -> pd.DataFrame:
    idx, low, high = m.index.values, m.low.values, m.high.values; cut = R.day_cut(m)
    mm = m.assign(pos=np.arange(len(m))); rows = []; prev = None
    for d, g in mm.groupby(m.index.normalize()):
        if prev is not None and len(g) > 120:
            r = day_signal(g, prev[0], prev[1], idx, low, high, int(cut[int(g.pos.iat[0])]))
            if r:
                rows.append(r)
        prev = (g.high.max(), g.low.min())
    e, s, sp, tp, x = (np.array(v) for v in zip(*rows))
    return N._sig(e, s, x, stop_px=sp.astype(float), tgt_px=tp.astype(float))


def main(path):
    import live_gates as L
    import volume_profile as VP
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge)
    s, t = VP.test(m, closed, signals(m), "2018-01-01"); print(s, flush=True)
    t.assign(r=t.r.round(3)).to_csv(V / "three-candle-trades-2009-2026.csv", index=False)
    OUT.write_text(json.dumps({"604 3 Candle Top Down": s}, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
