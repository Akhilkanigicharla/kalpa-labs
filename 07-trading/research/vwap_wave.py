"""A452: VWAP Wave System balance-day fade (Akhil's reel, 8 Dec 2026). Trials 598 (time-weighted VWAP, 2009-2026) and
599 (tick-weighted VWAP, Jul 2021 - May 2026).

Rules: research/validation/vwap-wave-2026-12-08.md section 1 (committed before results, 46df4d1).
Usage (from 07-trading): python3 research/vwap_wave.py /tmp/gold_m1_stitched_srv.parquet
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

OUT = HERE.parent / "reports" / "vwap-wave-2026-12-08.json"
V = HERE / "validation"
K, ACCEPT, WARM, LAST, PAD, MAX_DAY = 2.0, 75, 60, 22 * 60, 0.10, 3


def bands(m: pd.DataFrame, w: np.ndarray) -> pd.DataFrame:
    """Session (server day) VWAP of the typical price and +/-K weighted standard deviations, per minute."""
    tp = ((m.high + m.low + m.close) / 3).values; day = m.index.normalize()
    g = pd.DataFrame(dict(w=w, wp=w * tp, wp2=w * tp * tp), index=m.index).groupby(day).cumsum()
    cw = g.w.values; vw = np.where(cw > 0, g.wp.values / np.maximum(cw, 1e-12), np.nan)
    sd = np.sqrt(np.maximum(np.where(cw > 0, g.wp2.values / np.maximum(cw, 1e-12), np.nan) - vw * vw, 0.0))
    return pd.DataFrame(dict(vwap=vw, up=vw + K * sd, dn=vw - K * sd), index=m.index)


def trend_flag(m: pd.DataFrame, b: pd.DataFrame) -> np.ndarray:
    """True from the minute a run of ACCEPT consecutive closes outside the bands completes, to the session end."""
    out = ((m.close.values > b.up.values) | (m.close.values < b.dn.values)) & np.isfinite(b.up.values)
    day = m.index.normalize(); s = pd.Series(out, index=m.index)
    run = s.groupby((s != s.shift()).cumsum() + pd.Series(np.r_[0, np.cumsum(day[1:] != day[:-1])], index=m.index) * 10**9).cumsum()
    hit = pd.Series((run.values >= ACCEPT) & out, index=m.index)
    return hit.groupby(day).cummax().values


def signals(m: pd.DataFrame, w: np.ndarray, start=None, end=None) -> pd.DataFrame:
    b = bands(m, w); tf = trend_flag(m, b); cut = R.day_cut(m); idx = m.index.values
    pos = pd.Series(np.arange(len(m)), index=m.index)
    f = m.assign(pos=pos).resample("5min").agg(dict(open="first", high="max", low="min", close="last", pos="last")).dropna()
    if start is not None:
        f = f[(f.index >= start) & (f.index <= end)]
    j = f.pos.values.astype(int); mins = ((f.index + pd.Timedelta("5min")) - f.index.normalize()).total_seconds().values / 60
    up, dn, vw = b.up.values[j], b.dn.values[j], b.vwap.values[j]; ok = (mins >= WARM) & (mins <= LAST) & ~tf[j] & np.isfinite(up)
    short = ok & (f.high.values >= up) & (f.close.values < up) & (f.close.values < f.open.values)
    long_ = ok & (f.low.values <= dn) & (f.close.values > dn) & (f.close.values > f.open.values)
    side = np.where(short, -1, np.where(long_, 1, 0)); keep = np.flatnonzero(side != 0)
    stop = np.where(side == -1, f.high.values + PAD, f.low.values - PAD)
    rows, per_day = [], {}
    for k in keep:
        ei = j[k] + 1; d = f.index[k].normalize()
        if ei >= len(idx) or ei >= cut[j[k]] or per_day.get(d, 0) >= MAX_DAY:
            continue
        if (side[k] == -1 and vw[k] >= f.close.values[k]) or (side[k] == 1 and vw[k] <= f.close.values[k]):
            continue
        per_day[d] = per_day.get(d, 0) + 1; rows.append((ei, side[k], stop[k], vw[k], cut[j[k]]))
    e, s, sp, tp, x = (np.array(v) for v in zip(*rows))
    return N._sig(e, s, x, stop_px=sp.astype(float), tgt_px=tp.astype(float))


def main(path):
    import live_gates as L
    import order_flow as O
    import volume_profile as VP
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); res = {}
    s, t = VP.test(m, closed, signals(m, np.ones(len(m))), "2018-01-01"); res["598 time-weighted 2009-2026"] = s; print(s, flush=True)
    t.assign(r=t.r.round(3)).to_csv(V / "vwap-wave-twap-trades-2009-2026.csv", index=False)
    of = pd.read_parquet(O.CACHE); w = of.n.reindex(m.index).fillna(0.0).values
    s, t = VP.test(m, closed, signals(m, w, pd.Timestamp(O.START), of.index.max()), "2024-01-01"); res["599 tick-weighted 2021-2026"] = s; print(s, flush=True)
    t.assign(r=t.r.round(3)).to_csv(V / "vwap-wave-ticks-trades-2021-2026.csv", index=False)
    OUT.write_text(json.dumps(res, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
