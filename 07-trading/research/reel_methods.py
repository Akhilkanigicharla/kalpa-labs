"""A437: methods from Akhil's reels (7 Dec 2026): Candle Range Theory (15m range, 1m MSS) and the Market-profile D-shape
breakout (time-at-price profile from M1).

Rules: research/validation/reel-methods-2026-12-07.md section 1 (committed before results, e57994b).
Usage (from 07-trading): python3 research/reel_methods.py /tmp/gold_m1_stitched_srv.parquet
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

OUT = HERE.parent / "reports" / "reel-methods-2026-12-07.json"
V = HERE / "validation"
NAN = float("nan")


def day_cut(m: pd.DataFrame) -> np.ndarray:
    """For every minute: index of the first minute at or after 23:45 server on its day (or the day's last minute)."""
    day = m.index.normalize(); cut = np.searchsorted(m.index.values, (day + pd.Timedelta("23:45:00")).values, side="left")
    first = np.flatnonzero(np.r_[True, day[1:] != day[:-1]]); end = np.r_[first[1:], len(m)] - 1
    last = np.repeat(end, np.diff(np.r_[first, len(m)]))
    return np.minimum(cut, last)


def crt(m: pd.DataFrame) -> pd.DataFrame:
    o, h, l, c = m.open.values, m.high.values, m.low.values, m.close.values; idx = m.index.values; cut = day_cut(m)
    q = m.resample("15min").agg(N.AGG).dropna(); st = q.index.values; rows = []
    for a in range(len(q) - 2):
        if st[a + 1] - st[a] != np.timedelta64(15, "m") or st[a + 2] - st[a + 1] != np.timedelta64(15, "m"):
            continue
        h1, l1, h2, l2, c2 = q.high.iat[a], q.low.iat[a], q.high.iat[a + 1], q.low.iat[a + 1], q.close.iat[a + 1]
        bull = l2 < l1 and h2 <= h1 and l1 <= c2 <= h1; bear = h2 > h1 and l2 >= l1 and l1 <= c2 <= h1
        if not (bull or bear):
            continue
        s2 = int(np.searchsorted(idx, st[a + 1])); e2 = int(np.searchsorted(idx, st[a + 1] + np.timedelta64(15, "m"))); e3 = int(np.searchsorted(idx, st[a + 2] + np.timedelta64(15, "m")))
        if e2 <= s2 or e3 <= e2:
            continue
        ext = s2 + (int(np.argmin(l[s2:e2])) if bull else int(np.argmax(h[s2:e2])))
        ref = (h[ext:e2].max() if bull else l[ext:e2].min())
        for k in range(e2, e3):                                   # C3 minutes: first close beyond the swing since C2's extreme
            if (bull and c[k] > ref) or (bear and c[k] < ref):
                if k + 1 < len(m) and k + 1 < cut[k]:
                    rows.append((k + 1, 1 if bull else -1, (l2 - N.SPREAD) if bull else (h2 + N.SPREAD), h1 if bull else l1, cut[k]))
                break
            ref = max(ref, h[k]) if bull else min(ref, l[k])
    e, s, sp, tp, x = (np.array(v) for v in zip(*rows))
    return N._sig(e, s, x, stop_px=sp.astype(float), tgt_px=tp.astype(float))


def profile(closes: np.ndarray) -> tuple[float, float, float]:
    """Time-at-price in $1 bins: (POC, value-area low, value-area high) as bin centres/edges; 70% of minutes."""
    b = np.floor(closes).astype(np.int64); lo = b.min(); cnt = np.bincount(b - lo); p = int(np.argmax(cnt)); a = z = p; tot = cnt[p]; need = 0.7 * cnt.sum()
    while tot < need:
        up = cnt[z + 1] if z + 1 < len(cnt) else -1; dn = cnt[a - 1] if a - 1 >= 0 else -1
        if up >= dn:
            z += 1; tot += up
        else:
            a -= 1; tot += dn
    return lo + p + 0.5, float(lo + a), float(lo + z + 1)


def d_shape(m: pd.DataFrame) -> pd.DataFrame:
    idx = m.index.values; day = m.index.normalize(); first = np.flatnonzero(np.r_[True, day[1:] != day[:-1]]); end = np.r_[first[1:], len(m)]
    c, cut = m.close.values, day_cut(m); rows = []
    for j in range(len(first) - 1):
        a, b = first[j], end[j]; hi, lo = m.high.values[a:b].max(), m.low.values[a:b].min(); rg = hi - lo
        if rg <= 0:
            continue
        poc, val, vah = profile(c[a:b])
        if not (lo + rg / 3 <= poc < lo + 2 * rg / 3):
            continue
        a2, b2 = first[j + 1], end[j + 1]; seg = m.iloc[a2:b2].close.resample("5min").last().dropna()
        ends = seg.index + pd.Timedelta("5min")
        for t, v in zip(ends, seg.values):
            if v > vah or v < val:
                ei = int(np.searchsorted(idx, t.to_datetime64()))
                if ei < b2 and ei < cut[ei]:
                    rows.append((ei, 1 if v > vah else -1, poc, cut[ei]))
                break
    e, s, sp, x = (np.array(v) for v in zip(*rows))
    return N._sig(e, s, x, stop_px=sp.astype(float), tgt_r=np.full(len(e), 2.0))


def test(m, closed, sig) -> dict:
    t = N.trades(m, closed, sig, N.SPREAD); s = N.stats(t, (m.index[-1] - m.index[0]).days / 7)
    s["r_stress"] = round(float(N.trades(m, closed, sig, N.STRESS).r.mean()), 3); s["passed"] = N.passes(s); return s, t


def main(path):
    import live_gates as L
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); res = {}
    for name, f in (("CRT 15m + 1m MSS", crt), ("Market-profile D-shape breakout", d_shape)):
        sig = f(m); s, t = test(m, closed, sig); s["signals"] = int(len(sig)); res[name] = s; print(name, s, flush=True)
        t.assign(r=t.r.round(3)).to_csv(V / f"reel-{name.split()[0].lower()}-trades-2009-2026.csv", index=False)
    OUT.write_text(json.dumps(res, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
