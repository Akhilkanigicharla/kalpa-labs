"""A454: hammer / shooting star after three trend closes with next-bar confirmation, H1 gold 2009-2026 (trial 602),
from Akhil's "10 Candlesticks" reel (8 Dec 2026).

Rules: research/validation/candle-group-2026-12-08.md section 1 (committed before results, f6b0e61).
Usage (from 07-trading): python3 research/candle_group.py /tmp/gold_m1_stitched_srv.parquet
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

OUT = HERE.parent / "reports" / "candle-group-2026-12-08.json"
V = HERE / "validation"
PAD, HOLD = 0.10, np.timedelta64(24, "h")


def shapes(o, h, l, c):
    body = np.abs(c - o); rg = h - l; up = h - np.maximum(o, c); lo = np.minimum(o, c) - l; ok = (rg > 0) & (body >= 0.05 * rg)
    return ok & (lo >= 2 * body) & (up <= body), ok & (up >= 2 * body) & (lo <= body)


def signals(m: pd.DataFrame) -> pd.DataFrame:
    b = m.resample("1h").agg(N.AGG).dropna(); o, h, l, c = (b[x].values for x in ("open", "high", "low", "close"))
    ham, star = shapes(o, h, l, c); idx = m.index.values; rows = []
    for k in range(3, len(b) - 1):
        down = k >= 4 and c[k - 3] < c[k - 4] and c[k - 2] < c[k - 3] and c[k - 1] < c[k - 2]
        up_ = k >= 4 and c[k - 3] > c[k - 4] and c[k - 2] > c[k - 3] and c[k - 1] > c[k - 2]
        s = 1 if (down and ham[k] and c[k + 1] > h[k]) else -1 if (up_ and star[k] and c[k + 1] < l[k]) else 0
        if s == 0:
            continue
        t = b.index.values[k + 1] + np.timedelta64(1, "h"); ei = int(np.searchsorted(idx, t)); xi = int(np.searchsorted(idx, t + HOLD)) - 1
        if ei < len(idx) - 1 and xi > ei:
            rows.append((ei, s, l[k] - PAD if s == 1 else h[k] + PAD, min(xi, len(idx) - 1)))
    e, s, sp, x = (np.array(v) for v in zip(*rows))
    return N._sig(e, s, x, stop_px=sp.astype(float), tgt_r=np.full(len(e), 2.0))


def main(path):
    import live_gates as L
    import volume_profile as VP
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge)
    s, t = VP.test(m, closed, signals(m), "2018-01-01"); print(s, flush=True)
    t.assign(r=t.r.round(3)).to_csv(V / "candle-group-trades-2009-2026.csv", index=False)
    OUT.write_text(json.dumps({"602 hammer/star + confirmation H1": s}, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
