"""T0045: harmonic X-A-B-C-D patterns (Gartley, Bat, Butterfly, Crab) as an agree filter on the gold bot's own entries,
from Akhil's 17 Dec 2026 reel (SpikeCharting, "GPT-6.3 Astra vs Claude Fable 5.2"). Rules, written before any result:
research/reel-harmonic-2026-12-17.md section 1.

The pattern never trades alone: it only keeps a bot trade when a same-direction harmonic finished just before the entry.
Reuses the T0040-T0044 frame (research/reel_patterns_ob.py): same bot trades, agree rule, scores and verdict.

Usage (from 07-trading): python3 research/reel_harmonic.py /tmp/oanda_m1.parquet
Research only, not investment advice. The bot is not changed by this script."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reel_patterns_ob as R  # noqa: E402

OUT = HERE.parent / "reports" / "reel-harmonic-2026-12-17.json"
WINDOWS_H = (1, 4, 24)
JUDGED_H = 24
K = 3                     # pivot bars on each side; a pivot at j is known at the close of bar j + K
MIN_XA_ATR = 2.0          # XA leg at least 2 ATR (ATR at D)
MAX_SPAN = 120            # X to D within 120 H1 bars
C_RANGE = (0.382, 0.886)  # BC / AB, all patterns
# name -> (b = AB/XA, d1 = CD/BC, d2 = AD/XA); Carney's ratios, single targets +/- 0.03
PATTERNS = {
    "Gartley": ((0.588, 0.648), (1.272, 1.618), (0.756, 0.816)),
    "Bat": ((0.382, 0.500), (1.618, 2.618), (0.856, 0.916)),
    "Butterfly": ((0.756, 0.816), (1.618, 2.240), (1.270, 1.618)),
    "Crab": ((0.382, 0.618), (2.240, 3.618), (1.588, 1.648)),
}


def zigzag(h: np.ndarray, l: np.ndarray, k: int = K) -> list[tuple[int, int]]:
    """Pivots (R.pivots, k bars each side) merged in time order as (bar, kind), kind +1 = high, -1 = low. Two of the same
    kind in a row keep the more extreme one (a high and a low on one bar: the high first)."""
    ph, pl = R.pivots(h, l, k)
    pts = sorted([(int(j), 1) for j in ph] + [(int(j), -1) for j in pl], key=lambda p: (p[0], -p[1]))
    z: list[tuple[int, int]] = []
    for j, kind in pts:
        if z and z[-1][1] == kind:
            if (kind == 1 and h[j] > h[z[-1][0]]) or (kind == -1 and l[j] < l[z[-1][0]]):
                z[-1] = (j, kind)
            continue
        z.append((j, kind))
    return z


def classify(x: float, a: float, b: float, c: float, d: float) -> str | None:
    """Pattern name for five prices X, A, B, C, D (bullish or mirrored bearish), or None."""
    xa, ab, bc, cd, ad = abs(a - x), abs(a - b), abs(c - b), abs(c - d), abs(a - d)
    if min(xa, ab, bc) <= 0:
        return None
    rb, rc, d1, d2 = ab / xa, bc / ab, cd / bc, ad / xa
    if not (C_RANGE[0] <= rc <= C_RANGE[1]):
        return None
    for name, ((b0, b1), (e0, e1), (f0, f1)) in PATTERNS.items():
        if b0 <= rb <= b1 and e0 <= d1 <= e1 and f0 <= d2 <= f1:
            return name
    return None


def harmonic_events(b: pd.DataFrame, k: int = K) -> dict:
    """Events per pattern (and 'any'): t = close of bar D + k, s = +1 bullish (D is a low), -1 bearish."""
    h, l, atr = b.high.values, b.low.values, b.atr.values
    z = zigzag(h, l, k); rows: dict[str, list] = {n: [] for n in PATTERNS}
    for i in range(4, len(z)):
        pts = z[i - 4:i + 1]; jx, jd = pts[0][0], pts[4][0]; s = -pts[4][1]           # D low -> buy (+1)
        if jd + k >= len(b) or jd - jx > MAX_SPAN or not np.isfinite(atr[jd]):
            continue
        px = [h[j] if kind == 1 else l[j] for j, kind in pts]
        if abs(px[1] - px[0]) < MIN_XA_ATR * atr[jd]:
            continue
        name = classify(*px)
        if name is not None:
            rows[name].append((jd + k, s))
    out = {n: (R._ev(b, [r[0] for r in v], [r[1] for r in v]) if v else pd.DataFrame(dict(t=pd.DatetimeIndex([]), s=[])))
           for n, v in rows.items()}
    out["any harmonic"] = pd.concat(list(out.values())).sort_values("t").reset_index(drop=True)
    return out


def run(b: pd.DataFrame, b1: pd.DataFrame) -> dict:
    res = {}
    for name, ev in harmonic_events(b).items():
        r = dict(events=int(len(ev)), buys=int((ev.s == 1).sum()) if len(ev) else 0)
        for w in WINDOWS_H:
            r[f"B1 within {w}h"] = R.judge(b1, R.agree(b1, ev, w))
        r["judged_window_h"] = JUDGED_H; r["verdict"] = r[f"B1 within {JUDGED_H}h"]["verdict"]
        res[name] = r
    res["judged"] = res["any harmonic"]["verdict"]
    return res


def main(price_path: str, out: Path = OUT) -> dict:
    sys.path.insert(0, str(HERE / "validation"))
    import live_gates as L
    b1 = R.bot_trades(R.B1); m = L.load(price_path); b = R.h1_bars(m)
    res = dict(trial="T0045", note="Research only. Agree filter on the bot's own entries; harmonics never trade alone.",
               prices=f"{m.index[0]} to {m.index[-1]}", h1_bars=int(len(b)), base_B1=R.score(b1), result=run(b, b1))
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(res, indent=1, default=str))
    return res


if __name__ == "__main__":
    r = main(sys.argv[1])
    print("base", json.dumps(r["base_B1"]))
    for n, d in r["result"].items():
        if n != "judged":
            k = d[f"B1 within {JUDGED_H}h"]["kept"]
            print(f"{n}: events {d['events']}, kept {k.get('trades', 0)}, R {k.get('r')}, verdict {d['verdict']}")
    print("judged:", r["result"]["judged"])
