"""A455: VWAP band breakout fail (trial 603), from Akhil's "VWAP for cavemen" reel (8 Dec 2026). Bands as A452 trial 598.

Rules: research/validation/vwap-breakout-fail-2026-12-09.md section 1 (committed before results, 78bcfc5).
Usage (from 07-trading): python3 research/vwap_breakout_fail.py /tmp/gold_m1_stitched_srv.parquet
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
import vwap_wave as VW  # noqa: E402

OUT = HERE.parent / "reports" / "vwap-breakout-fail-2026-12-09.json"
V = HERE / "validation"


def signals(m: pd.DataFrame) -> pd.DataFrame:
    b = VW.bands(m, np.ones(len(m))); cut = R.day_cut(m); idx = m.index.values
    f = m.assign(pos=np.arange(len(m))).resample("5min").agg(dict(open="first", high="max", low="min", close="last", pos="last")).dropna()
    j = f.pos.values.astype(int); day = f.index.normalize().values
    mins = ((f.index + pd.Timedelta("5min")) - f.index.normalize()).total_seconds().values / 60
    up, dn, vw = b.up.values[j], b.dn.values[j], b.vwap.values[j]; c, h, l = f.close.values, f.high.values, f.low.values
    rows, per_day = [], {}
    for k in range(len(f) - 1):
        q = k + 1
        if day[q] != day[k] or not (VW.WARM <= mins[q] <= VW.LAST) or not np.isfinite(up[q]) or not np.isfinite(up[k]):
            continue
        s = -1 if (c[k] > up[k] and c[q] < up[q]) else 1 if (c[k] < dn[k] and c[q] > dn[q]) else 0
        if s == 0 or per_day.get(day[q], 0) >= VW.MAX_DAY:
            continue
        ei = j[q] + 1
        if ei >= len(idx) or ei >= cut[j[q]] or (s == -1 and vw[q] >= c[q]) or (s == 1 and vw[q] <= c[q]):
            continue
        stop = max(h[k], h[q]) + VW.PAD if s == -1 else min(l[k], l[q]) - VW.PAD
        per_day[day[q]] = per_day.get(day[q], 0) + 1; rows.append((ei, s, stop, vw[q], cut[j[q]]))
    e, s, sp, tp, x = (np.array(v) for v in zip(*rows))
    return N._sig(e, s, x, stop_px=sp.astype(float), tgt_px=tp.astype(float))


def main(path):
    import live_gates as L
    import volume_profile as VP
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge)
    s, t = VP.test(m, closed, signals(m), "2018-01-01"); print(s, flush=True)
    t.assign(r=t.r.round(3)).to_csv(V / "vwap-breakout-fail-trades-2009-2026.csv", index=False)
    OUT.write_text(json.dumps({"603 VWAP breakout fail": s}, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
