"""A462: order-block strength levels (trial 606 = strong tier), H1 gold 2009-2026, from Akhil's reel image (9 Dec 2026).

Rules: research/validation/ob-strength-2026-12-09.md section 1 (committed before results, 947c9c0).
Usage (from 07-trading): python3 research/ob_strength.py /tmp/gold_m1_stitched_srv.parquet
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

OUT = HERE.parent / "reports" / "ob-strength-2026-12-09.json"
V = HERE / "validation"
PAD, WAITB, HOLD = 0.10, 48, np.timedelta64(24, "h")


def grade(o, h, l, c, atr, k, s):
    """'strong' / 'normal' / 'weak' for zone bar k, side s (+1 demand, -1 supply), or None if no zone."""
    if s == 1:
        if not (c[k] < o[k] and c[k + 1] > o[k + 1] and c[k + 1] > h[k]):
            return None
        mv = c[k + 1:k + 4].max() - h[k]; allc = all(c[j] > o[j] for j in range(k + 1, k + 4))
    else:
        if not (c[k] > o[k] and c[k + 1] < o[k + 1] and c[k + 1] < l[k]):
            return None
        mv = l[k] - c[k + 1:k + 4].min(); allc = all(c[j] < o[j] for j in range(k + 1, k + 4))
    if mv >= 2.0 * atr[k] and allc:
        return "strong"
    return "normal" if mv >= 1.0 * atr[k] else "weak"


def signals(m: pd.DataFrame) -> dict:
    b = m.resample("1h").agg(N.AGG).dropna(); o, h, l, c = (b[x].values for x in ("open", "high", "low", "close"))
    pc = np.r_[np.nan, c[:-1]]; tr = np.maximum.reduce([h - l, np.abs(h - pc), np.abs(l - pc)])
    atr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().values
    idx, ml, mh = m.index.values, m.low.values, m.high.values; bt = b.index.values; rows = {"strong": [], "normal": [], "weak": []}
    for k in range(14, len(b) - 4 - WAITB):
        for s in (1, -1):
            g = grade(o, h, l, c, atr, k, s)
            if g is None:
                continue
            a = int(np.searchsorted(idx, bt[k + 3] + np.timedelta64(1, "h"))); z = int(np.searchsorted(idx, bt[k + 3 + WAITB] + np.timedelta64(1, "h")))
            edge, dead = (h[k], l[k]) if s == 1 else (l[k], h[k])
            seg_touch = ml[a:z] <= edge if s == 1 else mh[a:z] >= edge
            t = np.flatnonzero(seg_touch)
            if not len(t):
                continue
            ei = a + int(t[0]) + 1
            # dead if an H1 close went through the zone's far side before the touch
            kk = np.searchsorted(bt, idx[a + int(t[0])]) - 1
            far = c[k + 4:kk] < dead if s == 1 else c[k + 4:kk] > dead
            if far.any() or ei >= len(idx) - 1:
                continue
            xi = min(int(np.searchsorted(idx, idx[ei] + HOLD)) - 1, len(idx) - 1)
            if xi > ei:
                rows[g].append((ei, s, dead - PAD if s == 1 else dead + PAD, xi))
    out = {}
    for g, r in rows.items():
        r = sorted(set(r)); e, s, sp, x = (np.array(v) for v in zip(*r))
        out[g] = N._sig(e, s, x, stop_px=sp.astype(float), tgt_r=np.full(len(e), 2.0))
    return out


def main(path):
    import live_gates as L
    import volume_profile as VP
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); res = {}
    for g, sig in signals(m).items():
        s, t = VP.test(m, closed, sig, "2018-01-01"); res[g] = s; print(g, s, flush=True)
        if g == "strong":
            t.assign(r=t.r.round(3)).to_csv(V / "ob-strength-strong-trades-2009-2026.csv", index=False)
    res["passed"] = res["strong"]["passed"]; OUT.write_text(json.dumps(res, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
