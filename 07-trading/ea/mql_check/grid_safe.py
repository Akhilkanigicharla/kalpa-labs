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


def main(price, ext, macro, gvz, work):
    w = Path(work); rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index(); m = Q.K.B.prices(price); tp = Q.A.Test(m, rd(ext), rd(macro).ry); Q.K.inputs(m, tp.sp, macro, gvz, w)  # noqa: E731
    with ThreadPoolExecutor(4) as ex: R = list(ex.map(lambda z: Q.bot(w, f"s{z[0]}", ONE, z[1][1], "9777", KALPA_FLAT="9777", KALPA_FINE="8"), enumerate(SETS.items())))
    for k, t in zip(SETS, R):
        Q.say(f"SAFE | {k} | orders, real wins, tiny wins, losers, dollars, worst drop", Q.O.table(t, PER)); d = t.sort_values("t_out"); y = d.usd.groupby(pd.to_datetime(d.t_out, unit="s").dt.date).sum(); Q.say(f"SAFE | {k} | worst day by closed trades", [round(float(y.min()), 1), str(y.idxmin())])
        g = t[t.bot == "grid"]
        if len(g): Q.say(f"SAFE, the grid itself | {k}", Q.O.table(g, PER)); Q.say(f"SAFE, grids | {k}", Q.O.whole(g))


if __name__ == "__main__": main(*sys.argv[1:])
