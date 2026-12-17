"""A494, trials 620-633: the 14 chart patterns from Akhil's screenshot (Bitsoftrade reel, 18 Dec 2026) on gold H1.
Rules: research/validation/fourteen-patterns-2026-12-18.md section 1 (pushed before results, 8af35b50).
Every sell pattern is the mirror of a buy pattern: detect() finds buy shapes, and is run again on negated prices.
Usage (from 07-trading): python3 research/fourteen_patterns.py /tmp/gold_m1_stitched_srv.parquet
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

OUT = HERE.parent / "reports" / "fourteen-patterns-2026-12-18.json"
K, TOL, WIN, PAD, HOLD = 3, 0.5, 24, 0.10, np.timedelta64(24, "h")
BUY = dict(hammer="620 Hammer", engulf="621 Bullish engulfing", double="622 Double bottom", hs="623 Inverse head and shoulders",
           wolfe="624 Wolfe wave", flag="625 Bull flag", star="626 Morning star")
SELL = dict(hammer="627 Shooting star", engulf="628 Bearish engulfing", hs="629 Head and shoulders", triple="630 Triple top",
            triangle="631 Descending triangle", star="632 Evening star", flag="633 Bear flag")


def atr(h, l, c, n: int = 14) -> np.ndarray:
    pc = np.r_[c[0], c[:-1]]
    return pd.Series(np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))).rolling(n).mean().values


def detect(o, h, l, c) -> list[tuple]:
    """Buy-side shapes. Returns (name, k, stop, target or nan): the signal is complete at the close of bar k; enter at the next open.
    Uses only bars up to k (swing points are known K bars late)."""
    A = atr(h, l, c); out = []; P = []; pend = {}                       # P: swings [bar, price, 'L'|'H']; pend: waiting for a close past the trigger
    left = lambda px, k, stop: px > c[k] + 0.25 * (c[k] - stop) and c[k] > stop
    for i in range(30, len(c)):
        a = A[i]
        dec = lambda first: c[first - 1] < c[first - 11] - A[first - 1]  # "not alone": a fall of at least 1 ATR before the pattern
        body, rng = abs(c[i] - o[i]), h[i] - l[i]
        if rng >= 0.5 * a and min(o[i], c[i]) - l[i] >= 2 * body and h[i] - max(o[i], c[i]) <= 0.25 * rng and dec(i):
            out.append(("hammer", i, l[i] - PAD, np.nan))
        if c[i - 1] < o[i - 1] and c[i] > o[i] and c[i] >= o[i - 1] and o[i] <= c[i - 1] and c[i] - o[i] >= 0.5 * a and dec(i - 1):
            out.append(("engulf", i, min(l[i], l[i - 1]) - PAD, np.nan))
        b1 = o[i - 2] - c[i - 2]
        if (b1 >= 0.7 * a and abs(c[i - 1] - o[i - 1]) <= 0.3 * b1 and max(o[i - 1], c[i - 1]) <= c[i - 2] + 0.1 * b1
                and c[i] > o[i] and c[i] > (o[i - 2] + c[i - 2]) / 2 and dec(i - 2)):
            out.append(("star", i, l[i - 2:i + 1].min() - PAD, np.nan))
        j = i - K; new = None
        lo = l[j] < l[j - K:j].min() and l[j] <= l[j + 1:i + 1].min(); hi = h[j] > h[j - K:j].max() and h[j] >= h[j + 1:i + 1].max()
        if lo != hi:
            kind, px = ("L", l[j]) if lo else ("H", h[j])
            if P and P[-1][2] == kind:
                if (px < P[-1][1]) if lo else (px > P[-1][1]):
                    P[-1] = [j, px, kind]; new = kind
            else:
                P.append([j, px, kind]); new = kind
            del P[:-6]
        if new == "L":
            if len(P) >= 3:
                L1, Hm, L2 = P[-3:]; low = min(L1[1], L2[1])
                if abs(L1[1] - L2[1]) <= TOL * a and Hm[1] - low >= 2 * a:
                    pend[("double", Hm[1])] = dict(level=Hm[1], bad=low - PAD, stop=low - PAD, tgt=2 * Hm[1] - low, until=i + WIN)
            if len(P) >= 4:
                H1, L1, H2, L2 = P[-4:]
                if abs(H1[1] - H2[1]) <= TOL * a and L2[1] > L1[1] + 0.5 * a:
                    lv = max(H1[1], H2[1]); pend[("triangle", lv)] = dict(level=lv, bad=L2[1] - PAD, stop=L2[1] - PAD, tgt=2 * lv - L1[1], until=i + WIN)
            if len(P) >= 5:
                L1, H1, L2, H2, L3 = P[-5:]; lv = max(H1[1], H2[1]); lows = (L1[1], L2[1], L3[1])
                if L2[1] < min(L1[1], L3[1]) - 0.5 * a and abs(L1[1] - L3[1]) <= a:
                    pend[("hs", lv)] = dict(level=lv, bad=L3[1] - PAD, stop=L3[1] - PAD, tgt=2 * lv - L2[1], until=i + WIN)
                if max(lows) - min(lows) <= TOL * a and lv - min(lows) >= 2 * a:
                    pend[("triple", lv)] = dict(level=lv, bad=min(lows) - PAD, stop=min(lows) - PAD, tgt=2 * lv - min(lows), until=i + WIN)
                if L2[1] < L1[1] and H2[1] < H1[1] and H2[1] > L1[1] and L3[1] < L2[1] and L3[1] < L1[1] + (L2[1] - L1[1]) * (L3[0] - L1[0]) / (L2[0] - L1[0]):
                    stop = L3[1] - PAD; tgt = L1[1] + (H2[1] - L1[1]) * (i + 1 - L1[0]) / (H2[0] - L1[0])
                    if left(tgt, i, stop):
                        out.append(("wolfe", i, stop, tgt))
        if new == "H" and j >= 12:
            top = P[-1][1]; pole = top - l[j - 12:j + 1].min()
            if pole >= 3 * A[j] and l[j + 1:i + 1].min() >= top - 0.5 * pole:
                pend[("flag", top)] = dict(level=top, bad=top - 0.5 * pole, stop=None, j0=j, tgt=top + pole, until=i + WIN)
        for key in list(pend):
            s = pend[key]
            if l[i] < s["bad"]:
                del pend[key]
            elif c[i] > s["level"]:
                stop = s["stop"] if s["stop"] is not None else l[s["j0"] + 1:i + 1].min() - PAD
                if left(s["tgt"], i, stop):
                    out.append((key[0], i, stop, s["tgt"]))
                del pend[key]
            elif i >= s["until"]:
                del pend[key]
    return out


def all_signals(b: pd.DataFrame) -> dict:
    """{trial name: [(k, side, stop, target)]} for the 14 patterns from hourly bars."""
    o, h, l, c = (b[x].values.astype(float) for x in ("open", "high", "low", "close")); res = {n: [] for n in list(BUY.values()) + list(SELL.values())}
    for name, k, stop, tgt in detect(o, h, l, c):
        if name in BUY:
            res[BUY[name]].append((k, 1, stop, tgt))
    for name, k, stop, tgt in detect(-o, -l, -h, -c):                    # mirror: highs and lows swap
        if name in SELL:
            res[SELL[name]].append((k, -1, -stop, -tgt))
    return res


def to_sig(m: pd.DataFrame, b: pd.DataFrame, rows: list) -> pd.DataFrame:
    idx = m.index.values; bt = b.index.values; e, s, sp, tp, x = [], [], [], [], []
    for k, side, stop, tgt in rows:
        t = bt[k] + np.timedelta64(1, "h"); ei = int(np.searchsorted(idx, t)); xi = min(int(np.searchsorted(idx, t + HOLD)) - 1, len(idx) - 1)
        if ei < len(idx) - 1 and xi > ei:
            e.append(ei); s.append(side); sp.append(stop); tp.append(tgt); x.append(xi)
    tp = np.array(tp, float)
    return N._sig(np.array(e), np.array(s), np.array(x), stop_px=np.array(sp, float), tgt_px=tp, tgt_r=np.where(np.isnan(tp), 2.0, np.nan))


def main(path):
    import live_gates as L
    import volume_profile as VP
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge)
    b = m.resample("1h").agg(N.AGG).dropna(); res = {}
    for name, rows in sorted(all_signals(b).items()):
        sig = to_sig(m, b, rows)
        if len(sig) == 0:
            res[name] = dict(trades=0, signals=0, passed=False); print(name, res[name], flush=True); continue
        s, t = VP.test(m, closed, sig, "2018-01-01"); res[name] = s; print(name, {k: s[k] for k in ("trades", "win", "r", "r_h1", "r_h2", "r_recent", "r_stress", "passed")}, flush=True)
        t.assign(r=t.r.round(3), pattern=name).to_csv(HERE / "validation" / f"fourteen-patterns-{name[:3]}-trades-2009-2026.csv", index=False)
    OUT.write_text(json.dumps(res, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
