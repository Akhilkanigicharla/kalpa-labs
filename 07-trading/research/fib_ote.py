"""A465: Fibonacci OTE (trial 608): H1 20-bar impulse, first M1 touch of the 0.705 retracement, stop past 0.786,
target the swing extreme, 48 h. From Akhil's reel (9 Dec 2026). Rules: research/validation/fib-ote-2026-12-09.md section 1.
Usage (from 07-trading): python3 research/fib_ote.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import new_families as N  # noqa: E402

OUT = HERE.parent / "reports" / "fib-ote-2026-12-09.json"
LOOK, ENT, DEF, PAD, WAIT = 20, 0.705, 0.786, 0.10, np.timedelta64(48, "h")


def touch(mh, ml, a, s, start_extreme):
    """First minute j (relative) where the 0.705 level from the running extreme B (before minute j) is touched.
    Returns (j, B) or (None, None). s = +1 buy (B = running high), -1 sell (B = running low)."""
    if s == 1:
        B = np.maximum.accumulate(np.r_[start_extreme, mh])[:-1]; lvl = B - ENT * (B - a); hit = np.flatnonzero(ml <= lvl)
    else:
        B = np.minimum.accumulate(np.r_[start_extreme, ml])[:-1]; lvl = B + ENT * (a - B); hit = np.flatnonzero(mh >= lvl)
    return (int(hit[0]), float(B[hit[0]])) if len(hit) else (None, None)


def signals(m: pd.DataFrame) -> pd.DataFrame:
    h = m.resample("1h").agg(N.AGG).dropna(); hh = h.high.rolling(LOOK).max().shift(1).values; ll = h.low.rolling(LOOK).min().shift(1).values
    c = h.close.values; up = c > hh; dn = c < ll
    idx, mh, ml = m.index.values, m.high.values, m.low.values; rows = []
    for k in range(LOOK + 1, len(h)):
        for s, ok, prev in ((1, up[k], up[k - 1]), (-1, dn[k], dn[k - 1])):
            if not ok or prev:
                continue
            seg = h.iloc[k - LOOK:k + 1]
            a = seg.low.min() if s == 1 else seg.high.max(); b0 = h.high.iat[k] if s == 1 else h.low.iat[k]
            t1 = h.index.values[k] + np.timedelta64(1, "h"); i0 = np.searchsorted(idx, t1); i1 = np.searchsorted(idx, t1 + WAIT)
            j, B = touch(mh[i0:i1], ml[i0:i1], a, s, b0)
            if j is None:
                continue
            ei = i0 + j + 1
            if ei >= len(idx) - 1:
                continue
            stop = (B - DEF * (B - a) - PAD) if s == 1 else (B + DEF * (a - B) + PAD)
            xi = min(int(np.searchsorted(idx, idx[ei] + WAIT)) - 1, len(idx) - 1)
            if xi > ei:
                rows.append((ei, s, stop, B, xi))
    e, s, sp, tp, x = (np.array(v) for v in zip(*rows))
    return N._sig(e, s, x, stop_px=sp.astype(float), tgt_px=tp.astype(float))


def main(path):
    import live_gates as L
    import volume_profile as VP
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge)
    s, t = VP.test(m, closed, signals(m), "2018-01-01"); print(s, flush=True)
    t.assign(r=t.r.round(3)).to_csv(HERE / "validation" / "fib-ote-trades-2009-2026.csv", index=False)
    OUT.write_text(json.dumps({"608 Fibonacci OTE 0.705 / 0.786": s}, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
