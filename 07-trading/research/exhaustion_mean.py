"""A460: Exhaustion Mean Theory (trial 605), 5-minute gold, from Akhil's reel (9 Dec 2026).

Rules: research/validation/exhaustion-mean-2026-12-09.md section 1 (committed before results, fb1f844).
Usage (from 07-trading): python3 research/exhaustion_mean.py /tmp/gold_m1_stitched_srv.parquet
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

OUT = HERE.parent / "reports" / "exhaustion-mean-2026-12-09.json"
V = HERE / "validation"
RUN, OF, STRETCH, HI_N, WICK, WAIT, PAD = 6, 8, 2.0, 12, 0.5, 3, 0.10


def bars(m: pd.DataFrame) -> pd.DataFrame:
    b = VW.bands(m, np.ones(len(m)))
    f = m.assign(pos=np.arange(len(m))).resample("5min").agg(dict(open="first", high="max", low="min", close="last", pos="last")).dropna()
    j = f.pos.values.astype(int); pc = f.close.shift(1)
    tr = pd.concat([f.high - f.low, (f.high - pc).abs(), (f.low - pc).abs()], axis=1).max(axis=1)
    f["atr"] = tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean(); f["ema"] = f.close.ewm(span=9, adjust=False).mean()
    f["vwap"] = b.vwap.values[j]; f["day"] = f.index.normalize()
    f["mins"] = ((f.index + pd.Timedelta("5min")) - f.index.normalize()).total_seconds() / 60
    up = (f.close.diff() > 0).astype(int); dn = (f.close.diff() < 0).astype(int)
    f["ups"] = up.rolling(OF).sum(); f["dns"] = dn.rolling(OF).sum()
    f["hh"] = f.high.rolling(HI_N).max(); f["ll"] = f.low.rolling(HI_N).min()
    return f


def setups(f: pd.DataFrame) -> np.ndarray:
    """+1 / -1 / 0 per bar: exhaustion candle after a stretch (short / long)."""
    o, h, l, c = f.open.values, f.high.values, f.low.values, f.close.values; rg = np.maximum(h - l, 1e-9)
    upw = h - np.maximum(o, c); low_w = np.minimum(o, c) - l
    ok = (f.mins.values >= VW.WARM) & (f.mins.values <= VW.LAST) & np.isfinite(f.vwap.values) & np.isfinite(f.atr.values)
    sh = ok & (f.ups.values >= RUN) & (c >= f.vwap.values + STRETCH * f.atr.values) & (h >= f.hh.values) & (upw >= WICK * rg)
    lg = ok & (f.dns.values >= RUN) & (c <= f.vwap.values - STRETCH * f.atr.values) & (l <= f.ll.values) & (low_w >= WICK * rg)
    return np.where(sh, -1, np.where(lg, 1, 0))


def signals(m: pd.DataFrame) -> pd.DataFrame:
    f = bars(m); st = setups(f); cut = R.day_cut(m); idx = m.index.values
    c, h, l, p, ema, day = f.close.values, f.high.values, f.low.values, f.pos.values.astype(int), f.ema.values, f.day.values
    rows, busy = [], -1
    for k in np.flatnonzero(st):
        if k <= busy:
            continue
        s = st[k]
        for q in range(k + 1, min(k + 1 + WAIT, len(f))):
            if day[q] != day[k]:
                break
            if (s == -1 and c[q] < l[k]) or (s == 1 and c[q] > h[k]):
                ei = p[q] + 1; stop = h[k] + PAD if s == -1 else l[k] - PAD
                if ei < len(idx) and ei < cut[p[q]] and ((s == -1 and ema[q] < c[q]) or (s == 1 and ema[q] > c[q])):
                    rows.append((ei, s, stop, ema[q], cut[p[q]])); busy = q
                break
    e, s, sp, tp, x = (np.array(v) for v in zip(*rows))
    return N._sig(e, s, x, stop_px=sp.astype(float), tgt_px=tp.astype(float))


def main(path):
    import live_gates as L
    import volume_profile as VP
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge)
    s, t = VP.test(m, closed, signals(m), "2018-01-01"); print(s, flush=True)
    t.assign(r=t.r.round(3)).to_csv(V / "exhaustion-mean-trades-2009-2026.csv", index=False)
    OUT.write_text(json.dumps({"605 Exhaustion Mean Theory 5m": s}, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
