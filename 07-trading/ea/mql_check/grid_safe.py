"""A669: which real grid is the safest one beside the formula, in the one bot's own code: small price steps, lots for a $9,777 account that doesn't grow, one 2% limit.
Usage: grid_safe.py PRICE EXT MACRO GVZ BOT_DIR. Simulated. Research only: no server, no orders."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

import grid_gap as Q

PER = ((2013, 2021), (2018, 2024), (2022, 2024), (2025, 2026), (2026, 2026)); ONE = "kalpa_one/KalpaOne.mq5"
SETS = {"formula alone": ["InpMode=ONE_SWITCHES", *[f"{x}=false" for x in Q.O.OFF if x != "InpFormula"]], **{f"with the grid: {k}": Q.ONE + v for k, v in {
    "up to 5, one at risk, 1%": ["InpGridWay=2", "InpGridCapPct=1.0"], "up to 5, one at risk, 0.5%": ["InpGridWay=2", "InpGridCapPct=0.5"], "up to 3, one at risk, 0.5%": ["InpGridWay=2", "InpGridCapPct=0.5", "InpGridOrders=3"],
    "3 waiting orders, 1%": ["InpGridWay=1", "InpGridCapPct=1.0", "InpGridOrders=3"], "5 waiting orders, 1%": ["InpGridWay=1", "InpGridCapPct=1.0", "InpGridOrders=5"]}.items()}}


FINAL = {k: SETS[k] for k in ("formula alone", "with the grid: up to 3, one at risk, 0.5%", "with the grid: up to 5, one at risk, 0.5%")}


def dear(t, more=.2): return t.assign(usd=t.usd - more * 100 * t.lot)


def main(price, ext, macro, gvz, work):
    w = Path(work); rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index(); m = Q.K.B.prices(price); tp = Q.A.Test(m, rd(ext), rd(macro).ry); Q.K.inputs(m, tp.sp, macro, gvz, w)  # noqa: E731
    # last look, about double costs ($0.20 an ounce more on every order): the safest grids beside the formula, and the demo as it is now
    J = [(k, ONE, v) for k, v in FINAL.items()] + [("the demo now: the formula and its copy", Q.OLD + ONE, Q.ONE)]
    with ThreadPoolExecutor(4) as ex: R = list(ex.map(lambda z: Q.bot(w, f"d{z[0]}", z[1][1], z[1][2], "9777", KALPA_FLAT="9777", KALPA_FINE="8"), enumerate(J)))
    for (k, _, _), t in zip(J, R):
        t = dear(t); Q.say(f"SAFE2 | {k} | orders, real wins, tiny wins, losers, dollars, worst drop", Q.O.table(t, PER)); d = t.sort_values("t_out"); y = d.usd.groupby(pd.to_datetime(d.t_out, unit="s").dt.date).sum(); Q.say(f"SAFE2 | {k} | worst day by closed trades; worst in 2026", [round(float(y.min()), 1), str(y.idxmin()), round(float(y[[x.year == 2026 for x in y.index]].min()), 1)])
        g = t[t.bot == "grid"]
        if len(g):
            Q.say(f"SAFE2, the grid itself | {k}", Q.O.table(g, PER)); u = g.sort_values("usd", ascending=False); Q.say(f"SAFE2, the grid without its best 1% of orders | {k}", Q.O.table(g.drop(u.index[:len(g) // 100]), PER))
            Q.say(f"SAFE2, grids | {k}", Q.O.whole(g)); x = g.sort_values(["part", "t_in", "t_out"]); x["grid"] = (x.no == 1).groupby(x.part).cumsum(); z = x.groupby(["part", "grid"]).usd.sum().nsmallest(5)
            for (a, b), v in z.items(): Q.say("SAFE2, worst grids", f"{k} | {Q.CORE[a]} {v:.1f} | " + "; ".join(f"L{r.no} {Q.day(r.t_in)} {r.entry:.2f} stop {r.stop:.2f} lot {r.lot} out {Q.day(r.t_out)} {r.exit:.2f} {r.usd:.1f}" for r in x[(x.part == a) & (x.grid == b)].itertuples()))


if __name__ == "__main__": main(*sys.argv[1:])
