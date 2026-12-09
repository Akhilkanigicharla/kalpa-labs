"""A466: Asia killzone failure swing to previous-day EQ (trial 609), from Akhil's reel (10 Dec 2026).
Rules: research/validation/asia-eq-2026-12-10.md section 1 (committed before results, 78fd712).
Usage (from 07-trading): python3 research/asia_eq.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import new_families as N  # noqa: E402
import reel_methods as R  # noqa: E402

OUT = HERE.parent / "reports" / "asia-eq-2026-12-10.json"
W0, W1, LEFT, PAD = pd.Timedelta("03:00:00"), pd.Timedelta("07:00:00"), 24, 0.10


def day_setup(f, s, href):
    """f: 5-min bars of the window (DataFrame), s: -1 short / +1 long, href: the level to the left.
    Returns (k_entry, sweep_extreme) or None."""
    o, h, l, c = (f[x].values for x in ("open", "high", "low", "close"))
    if s == 1:
        h, l, c, href = -l, -h, -c, -href          # a long is the short rule on negated prices
    k0 = next((k for k in range(len(c)) if h[k] > href and c[k] < href), None)
    if k0 is None:
        return None
    hs = h[k0]; L = np.inf; retr = False
    for j in range(k0 + 1, len(c)):
        if h[j] > hs:
            return None
        if retr and c[j] < L:
            return j, (hs if s == -1 else -hs)
        if j > k0 + 1 and h[j] > h[j - 1]:
            retr = True
        L = min(L, l[j])
    return None


def signals(m: pd.DataFrame) -> pd.DataFrame:
    cut = R.day_cut(m); f5 = m.assign(pos=np.arange(len(m))).resample("5min").agg(dict(open="first", high="max", low="min", close="last", pos="last")).dropna()
    d1 = m.resample("1D").agg(N.AGG).dropna(); eqs = ((d1.high + d1.low) / 2).shift(1)
    rows = []
    for d, eq in eqs.dropna().items():
        win = f5[(f5.index >= d + W0) & (f5.index < d + W1)]; pre = f5[(f5.index < d + W0)].iloc[-LEFT:]
        if len(win) < 12 or len(pre) < LEFT or pre.index[0] < d + W0 - pd.Timedelta("6h"):
            continue
        s = -1 if win.open.iat[0] > eq else 1
        href = pre.high.max() if s == -1 else pre.low.min()
        r = day_setup(win, s, href)
        if r is None:
            continue
        j, ext = r; pos = int(win.pos.iat[j]); ei = pos + 1; c = win.close.iat[j]
        if ei >= len(m) or ei >= cut[pos] or (s == -1 and eq >= c) or (s == 1 and eq <= c):
            continue
        rows.append((ei, s, ext + PAD if s == -1 else ext - PAD, eq, cut[pos]))
    e, s, sp, tp, x = (np.array(v) for v in zip(*rows))
    return N._sig(e, s, x, stop_px=sp.astype(float), tgt_px=tp.astype(float))


def main(path):
    import live_gates as L
    import volume_profile as VP
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge)
    s, t = VP.test(m, closed, signals(m), "2018-01-01"); print(s, flush=True)
    t.assign(r=t.r.round(3)).to_csv(HERE / "validation" / "asia-eq-trades-2009-2026.csv", index=False)
    OUT.write_text(json.dumps({"609 Asia failure swing to EQ": s}, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
