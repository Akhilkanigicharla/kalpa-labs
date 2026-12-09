"""A464: "Tradefather" open breakout (trial 607): 15-min opening range at the London and New York opens, first M1 close
beyond it with EMA 8/21 agreeing, stop other side, 2R, 120-min exit. From Akhil's reel (9 Dec 2026).
Rules: research/validation/tradefather-2026-12-09.md section 1.
Usage (from 07-trading): python3 research/tradefather.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import new_families as N  # noqa: E402

OUT = HERE.parent / "reports" / "tradefather-2026-12-09.json"
OPENS = (pd.Timedelta("10:00:00"), pd.Timedelta("15:20:00"))
RANGE, WINDOW, HOLD = pd.Timedelta("15min"), pd.Timedelta("60min"), np.timedelta64(120, "m")


def signals(m: pd.DataFrame) -> pd.DataFrame:
    c = m.close; e8 = c.ewm(span=8, adjust=False).mean().values; e21 = c.ewm(span=21, adjust=False).mean().values
    idx = m.index.values; cl, hi, lo = c.values, m.high.values, m.low.values; rows = []
    for d in pd.DatetimeIndex(np.unique(m.index.normalize())):
        for o in OPENS:
            t0 = (d + o).to_datetime64(); a = np.searchsorted(idx, t0); b = np.searchsorted(idx, t0 + RANGE.to_timedelta64())
            z = np.searchsorted(idx, t0 + (RANGE + WINDOW).to_timedelta64())
            if b - a < 10 or z <= b:
                continue
            rh, rl = hi[a:b].max(), lo[a:b].min()
            for k in range(b, z):
                s = 1 if (cl[k] > rh and e8[k] > e21[k]) else -1 if (cl[k] < rl and e8[k] < e21[k]) else 0
                if s:
                    ei = k + 1
                    if ei < len(idx):
                        xi = min(int(np.searchsorted(idx, idx[ei] + HOLD)) - 1, len(idx) - 1)
                        if xi > ei:
                            rows.append((ei, s, rl if s == 1 else rh, xi))
                    break
    e, s, sp, x = (np.array(v) for v in zip(*rows))
    return N._sig(e, s, x, stop_px=sp.astype(float), tgt_r=np.full(len(e), 2.0))


def main(path):
    import live_gates as L
    import volume_profile as VP
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge)
    s, t = VP.test(m, closed, signals(m), "2018-01-01"); print(s, flush=True)
    t.assign(r=t.r.round(3)).to_csv(HERE / "validation" / "tradefather-trades-2009-2026.csv", index=False)
    OUT.write_text(json.dumps({"607 Tradefather open breakout": s}, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
