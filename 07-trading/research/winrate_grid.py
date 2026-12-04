"""A380: win rate against profit for the bot's fresh_v entry: 10 timeframes x 2 sides x 5 targets, EA order.

Pass rules: research/validation/winrate-60-grid-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/winrate_grid.py /path/xauusd_M1.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
OUT = HERE.parent / "reports" / "winrate-60-grid-2026-12-05.json"
TFS = ("5min", "15min", "30min", "1h", "2h", "4h", "6h", "8h", "12h", "1D")
TARGETS = (2.0, 1.5, 1.0, 0.75, 0.5)
COST, SPLIT, SEEDS = 0.40, np.datetime64("2018-01-01"), 5


def cell(t: pd.DataFrame, t2: pd.DataFrame) -> dict:
    if len(t) == 0:
        return dict(trades=0)
    h = pd.DatetimeIndex(t.t_in).values < SPLIT
    return dict(trades=int(len(t)), win=round(float((t.r > 0).mean()), 3), r=round(float(t.r.mean()), 3),
                r_h1=round(float(t.r[h].mean()), 3) if h.any() else None, r_h2=round(float(t.r[~h].mean()), 3) if (~h).any() else None,
                r_2x=round(float(t2.r.mean()), 3), total_r=round(float(t.r.sum()), 1))


def base_ok(c: dict, min_win: float) -> bool:
    """Everything in section 0 except the neighbour and random-zone conditions."""
    return bool(c.get("trades", 0) >= 300 and (c.get("win") or 0) >= min_win and (c.get("r_h1") or -9) >= 0.05
                and (c.get("r_h2") or -9) >= 0.05 and (c.get("r_2x") or -9) > 0)


def neighbours_ok(row: dict, target: float) -> bool:
    """The next-nearer and next-further target on the same timeframe and side are above zero after cost."""
    i = TARGETS.index(target)
    return all((row[str(TARGETS[j])].get("r") or -9) > 0 for j in (i - 1, i + 1) if 0 <= j < len(TARGETS))


def make_scale_sim(f: float):
    """EA-order simulator with a scale-out: half off at f x risk, the rest to rr x risk with the stop at entry from
    the next bar. Returns a blended exit price, so ea_order.run's R formula stays valid."""
    from numba import njit

    @njit(cache=False)
    def sim(h, lo, c, o, zk, ztop, zstop, wait, hold, rr):
        n = len(h); nz = len(zk)
        eb = np.empty(nz, np.int64); xb = np.empty(nz, np.int64); en = np.empty(nz); st = np.empty(nz); xp = np.empty(nz)
        m = 0; free_from = 0
        for z in range(nz):
            ka = zk[z]
            if ka < free_from:
                continue
            top = ztop[z]; stop = zstop[z]
            if top - stop <= 0 or top <= 0:
                continue
            e = -1; px = 0.0
            for i in range(ka + 1, min(ka + wait, n - 1) + 1):
                if lo[i] <= top:
                    e = i; px = min(top, o[i])
                    break
            if e < 0:
                free_from = ka + wait
                continue
            if px <= stop:
                free_from = e
                continue
            risk = px - stop; t1 = px + f * risk; t2 = px + rr * risk
            end = min(e + hold, n); ex = end - 1; x1 = -1.0; x2 = -1.0; be_from = n
            for i in range(e, end):
                if x1 < 0:                                        # whole position still open
                    if lo[i] <= stop:
                        x1 = min(stop, o[i]) if i > e else stop
                        x2 = x1; ex = i
                        break
                    if (h[i] >= t1 and i > e) or (i == e and c[i] >= t1):
                        x1 = max(t1, o[i]) if i > e else t1
                        be_from = i + 1
                        if (h[i] >= t2 and i > e) or (i == e and c[i] >= t2):
                            x2 = max(t2, o[i]) if i > e else t2
                            ex = i
                            break
                else:                                             # second half, stop at entry
                    if i >= be_from and lo[i] <= px:
                        x2 = min(px, o[i]); ex = i
                        break
                    if h[i] >= t2:
                        x2 = max(t2, o[i]); ex = i
                        break
            if x1 < 0:
                x1 = c[ex]
            if x2 < 0:
                x2 = c[ex]
            eb[m] = e; xb[m] = ex; en[m] = px; st[m] = stop; xp[m] = 0.5 * (x1 + x2)
            m += 1; free_from = ex
        return eb[:m], xb[:m], en[:m], st[:m], xp[:m]
    return sim


FIRST = (0.5, 0.75, 1.0)


def scale(path):
    import ea_order as EO, scalp14 as S
    from winner_anatomy import utc_to_srv
    m1 = S.load_m1(path); m1.index = utc_to_srv(m1.index); m1 = m1[~m1.index.duplicated()].sort_index()
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    base = EO._sim_ea
    try:
        for tf in ("12h", "1D"):
            d = EO.oriented(m1.resample(tf).agg(S.AGG).dropna(), "long"); z = EO.zones(d, "fresh_v"); row = {}
            for f in FIRST:
                EO._sim_ea = make_scale_sim(f)
                c = cell(EO.run(d, z, tf, "long", COST), EO.run(d, z, tf, "long", 2 * COST))
                c["random_r"] = round(float(np.mean([EO.run(d, z, tf, "long", COST, seed=s).r.mean() for s in range(SEEDS)])), 3)
                row[str(f)] = c
            for i, f in enumerate(FIRST):
                c = row[str(f)]
                nb = all((row[str(FIRST[j])].get("r") or -9) > 0 for j in (i - 1, i + 1) if 0 <= j < len(FIRST))
                c["pass"] = bool(base_ok(c, 0.60) and nb and c["random_r"] < c["r"])
                print("scale-out", tf, f, c, flush=True)
            res[f"scale-out {tf} long"] = row
    finally:
        EO._sim_ea = base
    OUT.write_text(json.dumps(res, indent=1))
    return 0


def main(path):
    import ea_order as EO, scalp14 as S
    from winner_anatomy import utc_to_srv
    EO.PARAMS.setdefault("5min", (20, 48)); EO.PARAMS.setdefault("15min", (20, 48)); EO.PARAMS.setdefault("30min", (20, 48))
    m1 = S.load_m1(path); m1.index = utc_to_srv(m1.index); m1 = m1[~m1.index.duplicated()].sort_index()
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    for tf in TFS:
        x = m1.resample(tf).agg(S.AGG).dropna()
        for side in ("long", "short"):
            k = f"{tf} {side}"
            if k in res:
                continue
            d = EO.oriented(x, side); z = EO.zones(d, "fresh_v"); row = {}
            for rr in TARGETS:
                row[str(rr)] = cell(EO.run(d, z, tf, side, COST, rr=rr), EO.run(d, z, tf, side, 2 * COST, rr=rr))
            for rr in TARGETS:
                c = row[str(rr)]
                c["pass44"] = base_ok(c, 0.44); c["pass"] = False
                if base_ok(c, 0.60) and neighbours_ok(row, rr):
                    c["random_r"] = round(float(np.mean([EO.run(d, z, tf, side, COST, seed=s, rr=rr).r.mean() for s in range(SEEDS)])), 3)
                    c["pass"] = bool(c["random_r"] < c["r"])
            res[k] = row; OUT.write_text(json.dumps(res, indent=1))
            print(k, " | ".join(f"{rr}R {row[str(rr)].get('win', 0) * 100:.0f}% {row[str(rr)].get('r', 0):+.3f} n={row[str(rr)]['trades']}" for rr in TARGETS), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(scale(sys.argv[1]) if len(sys.argv) > 2 and sys.argv[2] == "scale" else main(sys.argv[1]))
