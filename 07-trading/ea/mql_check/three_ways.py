"""A669: the orders of 2025 and 2026 written out from our two tests, to lay them beside MetaTrader's own run order by order (that is done where the tester's reports are).
Usage: three_ways.py FB PRICE FX EXT MACRO GVZ OUT BOT_DIR. Simulated. Research only: no server, no orders."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

import grid_gap as Q
import grid_safe as S

FROM = pd.Timestamp("2025-01-01"); t8 = {"KALPA_FLAT": "9777", "KALPA_FINE": "8"}; t1 = {"KALPA_FLAT": "9777"}  # noqa: E702
RUNS = {"grid4": (Q.G4, Q.GRID, t1), "grid8": (Q.G4, Q.GRID, t8), "form8": (Q.G4, [], t8), "form4": (Q.G4, [], t1), "both5": (S.ONE, S.SETS["with the grid: up to 5, one at risk, 1%"], t8), "both3": (S.ONE, S.SETS["with the grid: up to 3, one at risk, 0.5%"], t8)}


def main(fb, price, fx, ext, macro, gvz, out, work):
    out, w = Path(out), Path(work); out.mkdir(parents=True, exist_ok=True); g = Q.G.main(fb, price, fx, ext, macro, gvz, str(out), out / "lot.mqh", "parts"); m, tp, D, one, yr = g["m"], g["tp"], g["days"], g["one"], g["year"]; Q.K.inputs(m, tp.sp, macro, gvz, w)
    with ThreadPoolExecutor(4) as ex: R = dict(zip(RUNS, ex.map(lambda z: Q.bot(w, f"t{z[0]}", *z[1][:2], "9777", **z[1][2]), RUNS.items())))
    for k, t in R.items():
        for r in t[pd.to_datetime(t.t_in, unit="s") >= FROM].itertuples(): Q.say("ROW", f"{k},{r.bot},{Q.CORE[r.part]},{r.no},{int(r.t_in)},{int(r.t_out)},{r.side},{r.lot},{r.entry:.2f},{r.stop:.2f},{r.exit:.2f},{r.usd:.2f}")
    Q.Z.G.dynamic = Q.Z.dynamic; EQ = Q.Z.EQ; share = {n: EQ * .005 * np.array([g["W"].get(int(u), {}).get(n, 0) for u in yr[one[n]["a"]]]) * g["scale"][one[n]["a"]] for n in Q.CORE}; more = lambda c: dict(c, legs=[q.assign(usd=q.usd + Q.A.EXTRA * q.on) for q in c["legs"]])  # noqa: E731
    F = {n: ([more(one[n])], share[n], g["brain"][n]) for n in Q.CORE}; P = {n: ([more(Q.Z.grids(tp, tp.F[n], 5, 1, True, .01 * EQ))], share[n], g["brain"][n]) for n in Q.CORE}; sec = m.index.values.astype("datetime64[s]").astype("int64")
    for k, b in (("pygrid", {"g": P}), ("pyform", {"f": F})):
        t = Q.G.account(b, EQ, 15, D, live_rules=True)[0]; t = t.assign(a1=sec[t.i.values], a2=sec[t.e.values])
        for r in t[pd.to_datetime(t.a1, unit="s") >= FROM].itertuples(): Q.say("ROW", f"{k},{'grid' if k == 'pygrid' else 'formula'},{r.part},0,{r.a1},{r.a2},{r.s},{r.lot},{r.ent:.2f},0,0,{r.usd:.2f}")


if __name__ == "__main__": main(*sys.argv[1:])
