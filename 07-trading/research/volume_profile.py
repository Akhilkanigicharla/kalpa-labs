"""A451: volume-profile accumulation box + POC breakout (Akhil's reel, 8 Dec 2026). Trials 596 (time at price, 2009-2026)
and 597 (tick-count volume, Jul 2021 - May 2026).

Rules: research/validation/volume-profile-2026-12-08.md section 1 (committed before results, 775f547).
Usage (from 07-trading): python3 research/volume_profile.py /tmp/gold_m1_stitched_srv.parquet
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

OUT = HERE.parent / "reports" / "volume-profile-2026-12-08.json"
V = HERE / "validation"
BOX, BIN, TIGHT, HOLD, MIN_STOP = 24, 0.5, 1.0, pd.Timedelta("24h"), 1.5


def poc(closes: np.ndarray, w: np.ndarray) -> float:
    """Centre of the $0.50 bin holding the most weight."""
    b = np.floor(closes / BIN).astype(np.int64); lo = b.min(); cnt = np.bincount(b - lo, weights=w)
    return (lo + int(np.argmax(cnt)) + 0.5) * BIN


def d1_atr(m: pd.DataFrame) -> pd.Series:
    d = m.resample("1D").agg(N.AGG).dropna(); pc = d.close.shift(1)
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().shift(1)          # completed days only


def signals(m: pd.DataFrame, weight: np.ndarray, start=None, end=None) -> pd.DataFrame:
    h = m.resample("1h").agg(N.AGG).dropna()
    if start is not None:
        h = h[(h.index >= start) & (h.index <= end)]
    hi = h.high.rolling(BOX).max().shift(1).values; lo = h.low.rolling(BOX).min().shift(1).values; first = h.index.to_series().shift(BOX).values
    atr = d1_atr(m).reindex(h.index.normalize()).values; c = h.close.values; idx = m.index.values; cl = m.close.values
    rows = []; next_ok = np.datetime64("1900-01-01")
    for k in range(BOX, len(h)):
        t_close = h.index.values[k] + np.timedelta64(1, "h")
        if t_close < next_ok or not np.isfinite(atr[k]) or hi[k] - lo[k] > TIGHT * atr[k]:
            continue
        side = 1 if c[k] > hi[k] else -1 if c[k] < lo[k] else 0
        if side == 0:
            continue
        a, b = np.searchsorted(idx, first[k]), np.searchsorted(idx, h.index.values[k])
        if b - a < 60:
            continue
        p = poc(cl[a:b], weight[a:b]); rg = hi[k] - lo[k]
        if not (lo[k] + rg / 3 <= p < lo[k] + 2 * rg / 3) or abs(c[k] - p) < MIN_STOP:
            continue
        ei = int(np.searchsorted(idx, t_close)); xi = int(np.searchsorted(idx, t_close + HOLD)) - 1
        if ei >= len(idx) - 1 or xi <= ei:
            continue
        rows.append((ei, side, p, c[k] + side * rg, min(xi, len(idx) - 1))); next_ok = t_close + np.timedelta64(BOX, "h")
    e, s, sp, tp, x = (np.array(v) for v in zip(*rows))
    return N._sig(e, s, x, stop_px=sp.astype(float), tgt_px=tp.astype(float))


def test(m, closed, sig, split) -> tuple[dict, pd.DataFrame]:
    N.SPLIT = pd.Timestamp(split); t = N.trades(m, closed, sig, N.SPREAD); s = N.stats(t, (t.t_in.max() - t.t_in.min()).days / 7)
    s["r_stress"] = round(float(N.trades(m, closed, sig, N.STRESS).r.mean()), 3); s["passed"] = N.passes(s); s["signals"] = int(len(sig)); return s, t


def main(path):
    import live_gates as L
    import order_flow as O
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); res = {}
    s, t = test(m, closed, signals(m, np.ones(len(m))), "2018-01-01"); res["596 time-at-price 2009-2026"] = s; print(s, flush=True)
    t.assign(r=t.r.round(3)).to_csv(V / "volume-profile-tpo-trades-2009-2026.csv", index=False)
    of = pd.read_parquet(O.CACHE); w = of.n.reindex(m.index).fillna(0.0).values
    a, b = pd.Timestamp(O.START), of.index.max()
    s, t = test(m, closed, signals(m, w, a, b), "2024-01-01"); res["597 tick volume 2021-2026"] = s; print(s, flush=True)
    t.assign(r=t.r.round(3)).to_csv(V / "volume-profile-ticks-trades-2021-2026.csv", index=False)
    OUT.write_text(json.dumps(res, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
