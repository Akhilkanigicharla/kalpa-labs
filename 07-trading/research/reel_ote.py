"""T0046-T0048: the reel's AI trade reverse-engineered (Akhil, 17 Dec 2026): liquidity sweep of a swing low, CHoCH
(close above the last swing high), buy the pull-back to 0.618 of the new leg, stop 0.06 of the leg under the swept low,
target the 1.5 extension, 48 h exit. Mirror for sells. Rules: research/reel-ote-2026-12-17.md section 1 (written first).

Step 1: alone on gold M1 2009-2026 (A401 pass bar). Step 2: added to the v1.6 replay (all_tf_v16) as one more
lower-timeframe member at weight 1.0.
Usage (from 07-trading): python3 research/reel_ote.py /tmp/oanda_m1.parquet
Research only, not investment advice. The bot is not changed by this script."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
from reel_patterns_ob import pivots  # noqa: E402

OUT = HERE.parent / "reports" / "reel-ote-2026-12-17.json"
K, ARM, ENT, PAD, EXT = 2, 12, 0.618, 0.06, 1.5
WAIT, HOLD = np.timedelta64(12, "h"), np.timedelta64(48, "h")
NAME = "Reel OTE M15"


def chochs(b: pd.DataFrame, k: int = K, arm: int = ARM, fvg: bool = False) -> list[tuple[int, int, float, float]]:
    """(CHoCH bar, side, L = swept extreme, H = leg extreme at the CHoCH close). Side +1: sweep of a swing low, then a
    close above the last swing high; -1 the mirror. A pivot at j is usable from bar j + k + 1."""
    o, h, l, c = (b[x].values for x in ("open", "high", "low", "close"))
    ph, pl = pivots(h, l, k); n = len(c)
    use_h = np.full(n, -1, np.int64); use_l = np.full(n, -1, np.int64)
    for arr, use in ((ph, use_h), (pl, use_l)):
        for j in arr:
            if j + k + 1 < n:
                use[j + k + 1] = j
    last_h = pd.Series(use_h).replace(-1, np.nan).ffill().values; last_l = pd.Series(use_l).replace(-1, np.nan).ffill().values
    out = []
    for s in (1, -1):
        armed = None                                                     # (sweep bar, L, T)
        for i in range(n):
            if armed is not None:
                a0, L_, T = armed
                if (s == 1 and l[i] < L_) or (s == -1 and h[i] > L_) or i - a0 > arm:
                    armed = None
                elif (s == 1 and c[i] > T) or (s == -1 and c[i] < T):
                    H_ = h[a0:i + 1].max() if s == 1 else l[a0:i + 1].min()
                    if not fvg or _fvg_ok(h, l, a0, i, s, H_ - ENT * (H_ - L_)):
                        out.append((i, s, float(L_), float(H_)))
                    armed = None
                    continue
            if armed is None:
                sw, tg = (last_l[i], last_h[i]) if s == 1 else (last_h[i], last_l[i])
                if np.isnan(sw) or np.isnan(tg):
                    continue
                lvl, T = (l[int(sw)], h[int(tg)]) if s == 1 else (h[int(sw)], l[int(tg)])
                if s == 1 and l[i] < lvl < c[i] and T > c[i]:
                    armed = (i, l[i], T)
                elif s == -1 and h[i] > lvl > c[i] and T < c[i]:
                    armed = (i, h[i], T)
    return sorted(out)


def _fvg_ok(h, l, a0, i, s, level) -> bool:
    """A 3-bar gap in direction s formed between bars a0 and i whose gap contains `level`."""
    for n_ in range(max(a0 + 2, 2), i + 1):
        lo, hi = (h[n_ - 2], l[n_]) if s == 1 else (h[n_], l[n_ - 2])
        if lo < hi and lo <= level <= hi:
            return True
    return False


def touch(mh, ml, L_, H0, s):
    """First minute (relative) whose low (high) touches the 0.618 level from the running extreme H before it."""
    if s == 1:
        H = np.maximum.accumulate(np.r_[H0, mh])[:-1]; hit = np.flatnonzero(ml <= H - ENT * (H - L_))
    else:
        H = np.minimum.accumulate(np.r_[H0, ml])[:-1]; hit = np.flatnonzero(mh >= H + ENT * (L_ - H))
    return (int(hit[0]), float(H[hit[0]])) if len(hit) else (None, None)


def signals(m: pd.DataFrame, tf: str = "15min", fvg: bool = False) -> pd.DataFrame:
    import new_families as N
    b = m.resample(tf).agg(N.AGG).dropna(); step = np.timedelta64(pd.Timedelta(tf))
    idx, mh, ml = m.index.values, m.high.values, m.low.values; rows = []
    for i, s, L_, H0 in chochs(b, fvg=fvg):
        t1 = b.index.values[i] + step; i0 = np.searchsorted(idx, t1); i1 = np.searchsorted(idx, t1 + WAIT)
        j, H = touch(mh[i0:i1], ml[i0:i1], L_, H0, s)
        if j is None:
            continue
        ei = i0 + j + 1
        if ei >= len(idx) - 1:
            continue
        leg = abs(H - L_); stop = L_ - s * PAD * leg; tgt = L_ + s * EXT * leg
        xi = min(int(np.searchsorted(idx, idx[ei] + HOLD)) - 1, len(idx) - 1)
        if xi > ei:
            rows.append((ei, s, stop, tgt, xi))
    if not rows:
        return N._sig(np.array([], np.int64), np.array([], np.int64), np.array([], np.int64))
    e, s, sp, tp, x = (np.array(v) for v in zip(*rows))
    return N._sig(e, s, x, stop_px=sp.astype(float), tgt_px=tp.astype(float))


def money(m: pd.DataFrame, ote: pd.DataFrame) -> dict:
    """Step 2: v1.6 replay with and without the reel trades as one more lower-timeframe member (weight 1.0)."""
    import all_tf_v16 as V
    import quick_exits_v15 as Q
    base = Q.v15_entries(m); sc = V.SCENARIOS["v1.6 all time frames"]
    add = ote[ote.t_in.dt.year >= Q.FIRST].assign(name=NAME, w=1.0, setup=-1)[["t_in", "t_out", "side", "entry", "stop", "r", "name", "w", "setup"]]
    both = pd.concat([base, add], ignore_index=True).sort_values("t_in").reset_index(drop=True)
    V.TF[NAME] = "M15 reel"; Q.LOWER_NAMES.add(NAME)
    a0, a1 = V.account(base, **sc), V.account(both, **sc); r0, r1 = V.score(a0), V.score(a1)
    years = {int(y): [round(float(a0[a0.t_in.dt.year == y].usd.sum()), 0), round(float(a1[a1.t_in.dt.year == y].usd.sum()), 0)]
             for y in range(Q.FIRST, 2027)}
    ok = r1["usd"] > r0["usd"] and r1["max_dd"] <= 1.10 * r0["max_dd"]
    return {"v1.6": r0, "v1.6 + reel OTE": r1, "usd by year [v1.6, v1.6 + reel]": years, "passes": bool(ok)}


def main(path, out: Path = OUT) -> dict:
    import live_gates as L
    import new_families as N
    import volume_profile as VP
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); res = {}; lists = {}
    for tid, tf, fvg in (("T0046 M15 (judged)", "15min", False), ("T0047 M15 + FVG (info)", "15min", True), ("T0048 H1 (info)", "1h", False)):
        s, t = VP.test(m, closed, signals(m, tf, fvg), "2018-01-01"); res[tid] = s; lists[tid] = t; print(tid, s, flush=True)
    t = lists["T0046 M15 (judged)"]; t.assign(r=t.r.round(3)).to_csv(HERE / "validation" / "reel-ote-trades-2009-2026.csv", index=False)
    step1 = res["T0046 M15 (judged)"]["passed"]
    mres = money(m, t); mres["counts"] = step1                                # info only when step 1 fails
    res["step 2 money test vs v1.6"] = mres
    res["verdict"] = ("passes step 1 and step 2" if step1 and mres["passes"] else "passes step 1, fails step 2" if step1
                      else "fails step 1 (step 2 shown for info only)")
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(res, indent=1, default=float))
    print("STEP2", json.dumps({k: (v if k.startswith("usd") or k == "passes" else {x: v[x] for x in ("trades", "usd", "max_dd", "worst_day")})
                               for k, v in mres.items() if k != "counts"}))
    print("VERDICT", res["verdict"]); return res


if __name__ == "__main__":
    main(sys.argv[1])
