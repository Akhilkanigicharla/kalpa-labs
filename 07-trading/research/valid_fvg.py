"""A467: "valid" fair value gap with TradingLab's checks (trial 610), H1 gold. Rules:
research/validation/valid-fvg-2026-12-10.md section 1 (committed before results, c219411).
Usage (from 07-trading): python3 research/valid_fvg.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import new_families as N  # noqa: E402

OUT = HERE.parent / "reports" / "valid-fvg-2026-12-10.json"
BOS, MOVE, WAITB, PAD, HOLD = 20, 22, 48, 0.10, np.timedelta64(48, "h")


def setup(o, h, l, c, k, s):
    """Trial 610 on bars (oldest first). Returns (touch bar q, stop, target) or None. s = +1 bull, -1 bear (mirrored)."""
    if s == -1:
        o, h, l, c = -o, -l, -h, -c
    if k < BOS + 2 or not (h[k - 2] < l[k]):
        return None
    if not (max(c[k - 1], c[k]) > h[k - 2 - BOS:k - 2].max()):
        return None
    top, bot = l[k], h[k - 2]; A = l[k - MOVE:k + 1].min(); B = h[k]
    for q in range(k + 1, min(k + 1 + WAITB, len(c))):
        if l[q] <= top:
            if c[q] < bot or top > A + 0.5 * (B - A):
                return None
            stop, tgt = l[k - 1] - PAD, B
            return (q, stop, tgt) if s == 1 else (q, -stop, -tgt)
        B = max(B, h[q])
    return None


def signals(m: pd.DataFrame) -> pd.DataFrame:
    b = m.resample("1h").agg(N.AGG).dropna(); o, h, l, c = (b[x].values for x in ("open", "high", "low", "close"))
    idx = m.index.values; rows = []
    for k in range(BOS + 2, len(b) - 1):
        for s in (1, -1):
            r = setup(o, h, l, c, k, s)
            if r is None:
                continue
            q, stop, tgt = r; t = b.index.values[q] + np.timedelta64(1, "h"); ei = int(np.searchsorted(idx, t))
            if ei >= len(idx) - 1 or (s == 1 and tgt <= c[q]) or (s == -1 and tgt >= c[q]):
                continue
            xi = min(int(np.searchsorted(idx, idx[ei] + HOLD)) - 1, len(idx) - 1)
            if xi > ei:
                rows.append((ei, s, stop, tgt, xi))
    rows = sorted(set(rows)); e, s, sp, tp, x = (np.array(v) for v in zip(*rows))
    return N._sig(e, s, x, stop_px=sp.astype(float), tgt_px=tp.astype(float))


def main(path):
    import live_gates as L
    import volume_profile as VP
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge)
    s, t = VP.test(m, closed, signals(m), "2018-01-01"); print(s, flush=True)
    t.assign(r=t.r.round(3)).to_csv(HERE / "validation" / "valid-fvg-trades-2009-2026.csv", index=False)
    OUT.write_text(json.dumps({"610 valid FVG (TradingLab checks) H1": s}, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
