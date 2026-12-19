"""T0090-T0091: ICT "Asian session range" card from Akhil's 18 Dec 2026 reel (trade_with_ritz, 8 strategy cards).
London killzone sweep of the Asian range, close back inside, trade to the other side of the range (T0090, judged) or to
a fixed 2R (T0091, info only). Rules: research/reel-strategy-cards-2026-12-18.md section 2 (written before any result).
Usage (from 07-trading): python3 research/reel_ict_asia.py /tmp/oanda_m1.parquet
Research only, not investment advice. The bot is not changed by this script."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))

OUT = HERE.parent / "reports" / "reel-ict-asia-2026-12-18.json"
TRADES = HERE / "validation" / "reel-ict-asia-trades-2009-2026.csv"
A0, A1 = pd.Timedelta("03:00:00"), pd.Timedelta("07:00:00")     # Asian range, server time (20:00-00:00 New York)
K0, K1 = pd.Timedelta("09:00:00"), pd.Timedelta("12:00:00")     # London killzone, server time (02:00-05:00 New York)
PAD, MIN_ASIA_BARS, FIXED_R = 0.10, 120, 2.0


def day_setup(h: np.ndarray, l: np.ndarray, c: np.ndarray, ah: float, al: float):
    """5-minute bars of one day's London window and that day's Asian high/low. Returns (k, side, sweep extreme) for the
    first trigger, or None. Short: a bar trades above ah (the sweep); the first bar from the sweep on that closes back
    below ah is the trigger; the sweep extreme is the highest high from the sweep to the trigger. Long: the mirror at al.
    Only the side swept first is traded that day."""
    sw_hi = sw_lo = None                                    # running sweep extremes, None until a sweep happens
    for k in range(len(c)):
        if sw_hi is None and h[k] > ah and sw_lo is None:
            sw_hi = h[k]
        elif sw_hi is not None:
            sw_hi = max(sw_hi, h[k])
        if sw_lo is None and l[k] < al and sw_hi is None:
            sw_lo = l[k]
        elif sw_lo is not None:
            sw_lo = min(sw_lo, l[k])
        if sw_hi is not None and c[k] < ah:
            return k, -1, float(sw_hi)
        if sw_lo is not None and c[k] > al:
            return k, 1, float(sw_lo)
    return None


def signals(m: pd.DataFrame, fixed_r: bool = False) -> pd.DataFrame:
    import new_families as N
    import reel_methods as R
    cut = R.day_cut(m)
    f5 = m.assign(pos=np.arange(len(m))).resample("5min").agg(dict(open="first", high="max", low="min", close="last", pos="last")).dropna()
    rows = []
    for d in pd.DatetimeIndex(sorted(set(m.index.normalize()))):
        asia = m[(m.index >= d + A0) & (m.index < d + A1)]
        if len(asia) < MIN_ASIA_BARS:
            continue
        ah, al = float(asia.high.max()), float(asia.low.min())
        win = f5[(f5.index >= d + K0) & (f5.index < d + K1)]
        if len(win) < 12:
            continue
        r = day_setup(win.high.values, win.low.values, win.close.values, ah, al)
        if r is None:
            continue
        k, s, ext = r; pos = int(win.pos.iat[k]); ei = pos + 1; px = float(win.close.iat[k])
        stop = ext + PAD if s == -1 else ext - PAD
        tgt = al if s == -1 else ah
        if ei >= len(m) or ei >= cut[pos] or (s == -1 and tgt >= px) or (s == 1 and tgt <= px):
            continue
        rows.append((ei, s, stop, tgt, cut[pos]))
    if not rows:
        return N._sig(np.array([], np.int64), np.array([], np.int64), np.array([], np.int64))
    e, s, sp, tp, x = (np.array(v) for v in zip(*rows))
    if fixed_r:
        return N._sig(e, s, x, stop_px=sp.astype(float), tgt_r=np.full(len(e), FIXED_R))
    return N._sig(e, s, x, stop_px=sp.astype(float), tgt_px=tp.astype(float))


def main(path, out: Path = OUT) -> dict:
    import live_gates as L
    import new_families as N
    import volume_profile as VP
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); res = {}
    s, t = VP.test(m, closed, signals(m), "2018-01-01"); res["T0090 sweep of Asian range, target other side (judged)"] = s
    print("T0090", s, flush=True); t.assign(r=t.r.round(3)).to_csv(TRADES, index=False)
    s2, _ = VP.test(m, closed, signals(m, fixed_r=True), "2018-01-01"); res["T0091 same entry, fixed 2R target (info)"] = s2
    print("T0091", s2, flush=True)
    res["verdict"] = "passes A401" if s["passed"] else "fails A401"
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(res, indent=1, default=float))
    print("VERDICT", res["verdict"]); return res


if __name__ == "__main__":
    main(sys.argv[1])
