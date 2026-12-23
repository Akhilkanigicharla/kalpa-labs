"""T0059-T0061: NiccoFX "3-step sniper entry" reel (Akhil, 19 Dec 2026 IST): 1H sweep of the previous hour's low
(close back inside), the same sweep on 15M, then buy the first 5M fair value gap; stop below the 1H sweep, target the
previous 1H high. Mirror for sells. Rules: research/reel-sniper-2026-12-19.md section 1 (written before any result).

Step 1: alone on gold M1 2009-2026 (A401 pass bar). Step 2: added to the v1.6 replay as one more lower-timeframe
member at weight 1.0 (info only when step 1 fails).
Usage (from 07-trading): python3 research/reel_sniper.py /tmp/oanda_m1.parquet
Research only, not investment advice. The bot is not changed by this script."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))

OUT = HERE.parent / "reports" / "reel-sniper-2026-12-19.json"
PAD = 0.10                                   # stop $0.10 past the 1H sweep extreme
W15 = np.timedelta64(4, "h")                 # 15M confirmation must come within 4 h of the 1H sweep close
W5 = np.timedelta64(2, "h")                  # 5M gap must form within 2 h of the 15M confirmation close
WFILL = np.timedelta64(2, "h")               # the gap must be touched within 2 h of forming
HOLD = np.timedelta64(24, "h")               # time exit
NAME = "Reel sniper M5"
H, M15, M5 = np.timedelta64(1, "h"), np.timedelta64(15, "m"), np.timedelta64(5, "m")


def sweeps(t, o, h, l, c):
    """Bar i sweeps bar i-1: side +1 when low[i] < low[i-1] and the close is back inside bar i-1's range (above its
    low, below its high); side -1 the mirror. Returns (i, side, swept extreme, target = the other side of bar i-1)."""
    out = []
    for i in range(1, len(c)):
        inside = l[i - 1] < c[i] < h[i - 1]
        if not inside:
            continue
        if l[i] < l[i - 1]:
            out.append((i, 1, float(l[i]), float(h[i - 1])))
        if h[i] > h[i - 1]:
            out.append((i, -1, float(h[i]), float(l[i - 1])))
    return out


def confirm(t, h, l, c, t0, t1, s, L, T):
    """First bar starting at or after t0 (and starting before t1) that sweeps the bar before it in direction s and
    closes back past that bar's extreme. Cancel (None) if, before it, any bar trades past L or reaches T."""
    a, b = np.searchsorted(t, t0), np.searchsorted(t, t1)
    for j in range(max(a, 1), b):
        if (s == 1 and (l[j] < L or h[j] >= T)) or (s == -1 and (h[j] > L or l[j] <= T)):
            return None
        if (s == 1 and l[j] < l[j - 1] < c[j]) or (s == -1 and h[j] > h[j - 1] > c[j]):
            return j
    return None


def gap(t, h, l, t0, t1, s, L, T):
    """First 3-bar fair value gap in direction s whose first bar starts at or after t0 and whose third bar starts
    before t1: (bar k, gap edge to enter at, far edge). Buy gap: high[k-2] < low[k], enter at low[k] (the top).
    Cancel if a bar trades past L or reaches T first, or if the gap's far edge is not beyond L."""
    a, b = np.searchsorted(t, t0), np.searchsorted(t, t1)
    for k in range(a, b):
        if (s == 1 and (l[k] < L or h[k] >= T)) or (s == -1 and (h[k] > L or l[k] <= T)):
            return None
        if k - 2 < a:
            continue
        if s == 1 and h[k - 2] < l[k] and h[k - 2] > L:
            return k, float(l[k]), float(h[k - 2])
        if s == -1 and l[k - 2] > h[k] and l[k - 2] < L:
            return k, float(h[k]), float(l[k - 2])
    return None


def fill(mt, mh, ml, i0, i1, s, px, L, T):
    """First minute in [i0, i1) that trades back to px (the gap edge). Cancel if the stop side L or the target T is
    reached first (in the same minute as the touch the stop counts first)."""
    for j in range(i0, i1):
        if (s == 1 and (ml[j] < L or mh[j] >= T)) or (s == -1 and (mh[j] > L or ml[j] <= T)):
            return None
        if (s == 1 and ml[j] <= px) or (s == -1 and mh[j] >= px):
            return j
    return None


def frames(m: pd.DataFrame):
    import new_families as N
    return {tf: m.resample(tf).agg(N.AGG).dropna() for tf in ("1h", "15min", "5min")}


def arr(b):
    return b.index.values, b.open.values, b.high.values, b.low.values, b.close.values


def signals(m: pd.DataFrame, mode: str = "reel", min_rr: float = 0.0, fr=None) -> pd.DataFrame:
    """mode "reel": 1H sweep -> 15M sweep -> 5M gap -> limit at the gap edge. mode "h1": enter at the open of the
    minute after the 1H sweep bar closes (what the two lower steps add). min_rr: skip when target / risk < min_rr."""
    import new_families as N
    fr = fr or frames(m)
    th, oh, hh, lh, ch = arr(fr["1h"]); t15, _, h15, l15, c15 = arr(fr["15min"]); t5, _, h5, l5, _ = arr(fr["5min"])
    mt, mh, ml = m.index.values, m.high.values, m.low.values
    rows, busy = [], np.datetime64("1970-01-01")
    for i, s, L, T in sweeps(th, oh, hh, lh, ch):
        t_arm = th[i] + H
        if t_arm < busy:
            continue
        stop = L - s * PAD
        if mode == "h1":
            ei = int(np.searchsorted(mt, t_arm))
            if ei >= len(mt) - 1:
                continue
            entry = None
        else:
            j = confirm(t15, h15, l15, c15, t_arm, t_arm + W15, s, L, T)
            if j is None:
                continue
            t_c = t15[j] + M15
            g = gap(t5, h5, l5, t_c, t_c + W5, s, L, T)
            if g is None:
                continue
            k, entry, _ = g
            t_g = t5[k] + M5
            i0, i1 = np.searchsorted(mt, t_g), np.searchsorted(mt, t_g + WFILL)
            f = fill(mt, mh, ml, i0, i1, s, entry, L, T)
            if f is None:
                continue
            ei = f + 1
            if ei >= len(mt) - 1:
                continue
        px = entry if entry is not None else float(m.open.values[ei])
        risk, reward = s * (px - stop), s * (T - px)
        if risk <= 0 or reward <= 0 or reward < min_rr * risk:
            continue
        xi = min(int(np.searchsorted(mt, mt[ei] + HOLD)) - 1, len(mt) - 1)
        if xi > ei:
            rows.append((ei, s, stop, T, xi)); busy = mt[xi]
    if not rows:
        return N._sig(np.array([], np.int64), np.array([], np.int64), np.array([], np.int64))
    e, s_, sp, tp, x = (np.array(v) for v in zip(*rows))
    return N._sig(e, s_, x, stop_px=sp.astype(float), tgt_px=tp.astype(float))


def money(m: pd.DataFrame, t: pd.DataFrame) -> dict:
    """Step 2: v1.6 replay with and without the reel trades as one more lower-timeframe member (weight 1.0)."""
    import all_tf_v16 as V
    import quick_exits_v15 as Q
    base = Q.v15_entries(m); sc = V.SCENARIOS["v1.6 all time frames"]
    add = t[t.t_in.dt.year >= Q.FIRST].assign(name=NAME, w=1.0, setup=-1)[["t_in", "t_out", "side", "entry", "stop", "r", "name", "w", "setup"]]
    both = pd.concat([base, add], ignore_index=True).sort_values("t_in").reset_index(drop=True)
    V.TF[NAME] = "M5 reel"; Q.LOWER_NAMES.add(NAME)
    a0, a1 = V.account(base, **sc), V.account(both, **sc); r0, r1 = V.score(a0), V.score(a1)
    years = {int(y): [round(float(a0[a0.t_in.dt.year == y].usd.sum()), 0), round(float(a1[a1.t_in.dt.year == y].usd.sum()), 0)]
             for y in range(Q.FIRST, 2027)}
    ok = r1["usd"] > r0["usd"] and r1["max_dd"] <= 1.10 * r0["max_dd"]
    return {"v1.6": r0, "v1.6 + reel sniper": r1, "usd by year [v1.6, v1.6 + reel]": years, "passes": bool(ok)}


def main(path, out: Path = OUT) -> dict:
    import live_gates as L
    import new_families as N
    import volume_profile as VP
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); fr = frames(m); res = {}; lists = {}
    for tid, mode, rr in (("T0059 reel 3 steps (judged)", "reel", 0.0), ("T0060 reel, only 3R or more (info)", "reel", 3.0),
                          ("T0061 1H sweep alone (info)", "h1", 0.0)):
        s, t = VP.test(m, closed, signals(m, mode, rr, fr), "2018-01-01"); res[tid] = s; lists[tid] = t; print(tid, s, flush=True)
    t = lists["T0059 reel 3 steps (judged)"]; t.assign(r=t.r.round(3)).to_csv(HERE / "validation" / "reel-sniper-trades-2009-2026.csv", index=False)
    step1 = res["T0059 reel 3 steps (judged)"]["passed"]
    mres = money(m, t); res["step 2 money test vs v1.6"] = mres
    res["verdict"] = ("passes step 1 and step 2" if step1 and mres["passes"] else "passes step 1, fails step 2" if step1
                      else "fails step 1 (step 2 shown for info only)")
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(res, indent=1, default=float))
    print("VERDICT", res["verdict"]); return res


if __name__ == "__main__":
    main(sys.argv[1])
