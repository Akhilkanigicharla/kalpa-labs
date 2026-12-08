"""A453: Initial Balance "Madonna" fade (trial 600) and breakout-and-hold (trial 601) on gold, from Akhil's reel (8 Dec 2026).

Rules: research/validation/initial-balance-2026-12-08.md section 1 (committed before results, 12bf2d7).
Usage (from 07-trading): python3 research/initial_balance.py /tmp/gold_m1_stitched_srv.parquet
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

OUT = HERE.parent / "reports" / "initial-balance-2026-12-08.json"
V = HERE / "validation"
IB0, IB1, LAST, PAD = pd.Timedelta("16:30:00"), pd.Timedelta("17:30:00"), pd.Timedelta("22:00:00"), 0.10


def days(m: pd.DataFrame):
    """Per server day: (IB high, IB low, list of post-IB 5-min bars as (open, high, low, close, last minute index))."""
    pos = pd.Series(np.arange(len(m)), index=m.index); day = m.index.normalize(); tod = m.index - day
    for d, g in m.assign(pos=pos.values).groupby(day):
        t = g.index - d; ib = g[(t >= IB0) & (t < IB1)]
        if len(ib) < 50:
            continue
        after = g[(t >= IB1) & (t < LAST)]
        if len(after) < 5:
            continue
        f = after.resample("5min").agg(dict(open="first", high="max", low="min", close="last", pos="last")).dropna()
        yield ib.high.max(), ib.low.min(), f


def fade(m, cut) -> pd.DataFrame:
    rows = []
    for hi, lo, f in days(m):
        mid = (hi + lo) / 2
        for b in f.itertuples():
            th, tl = b.high >= hi, b.low <= lo
            if not (th or tl):
                continue
            if th and not tl and b.close < hi and b.close < b.open:
                rows.append((int(b.pos) + 1, -1, b.high + PAD, mid, cut[int(b.pos)]))
            elif tl and not th and b.close > lo and b.close > b.open:
                rows.append((int(b.pos) + 1, 1, b.low - PAD, mid, cut[int(b.pos)]))
            break
    return _sig(rows)


def breakout(m, cut) -> pd.DataFrame:
    rows = []
    for hi, lo, f in days(m):
        mid, h = (hi + lo) / 2, hi - lo; c = f.close.values; p = f.pos.values.astype(int)
        for k in range(len(f) - 1):
            s = 1 if c[k] > hi else -1 if c[k] < lo else 0
            if s == 0:
                continue
            if (s == 1 and c[k + 1] > hi) or (s == -1 and c[k + 1] < lo):
                rows.append((p[k + 1] + 1, s, mid, hi + h if s == 1 else lo - h, cut[p[k + 1]]))
            break
    return _sig(rows)


def _sig(rows) -> pd.DataFrame:
    e, s, sp, tp, x = (np.array(v) for v in zip(*rows)); ok = e < x
    return N._sig(e[ok], s[ok], x[ok], stop_px=sp[ok].astype(float), tgt_px=tp[ok].astype(float))


def main(path):
    import live_gates as L
    import volume_profile as VP
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); cut = R.day_cut(m); res = {}
    for name, f in (("600 Madonna fade", fade), ("601 breakout and hold", breakout)):
        s, t = VP.test(m, closed, f(m, cut), "2018-01-01"); res[name] = s; print(name, s, flush=True)
        t.assign(r=t.r.round(3)).to_csv(V / f"initial-balance-{name.split()[1].lower()}-trades-2009-2026.csv", index=False)
    OUT.write_text(json.dumps(res, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
