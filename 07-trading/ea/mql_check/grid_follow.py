"""A671: the grid that adds to the formula's own trade instead of opening a copy of it first. In the one bot's own code: small price steps, lots for a $9,777 account that doesn't grow, one 2% limit, about double costs.
Usage: grid_follow.py PRICE EXT MACRO GVZ BOT_DIR. Simulated. Research only: no server, no orders."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

import grid_gap as Q
import grid_safe as S

C = Q.ONE + ["InpGridWay=2"]; F = [*C, "InpGridFollows=true"]
J = {"formula alone": S.SETS["formula alone"], "own first order, up to 3, 0.5%": [*C, "InpGridCapPct=0.5", "InpGridOrders=3"], **{f"adds to the formula's trade, up to {n}, {c}%": [*F, f"InpGridCapPct={c}", f"InpGridOrders={n}"] for n in (3, 5) for c in (0.5, 1.0)}}


def main(price, ext, macro, gvz, work):
    w = Path(work); rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index(); m = Q.K.B.prices(price); tp = Q.A.Test(m, rd(ext), rd(macro).ry); Q.K.inputs(m, tp.sp, macro, gvz, w)  # noqa: E731
    with ThreadPoolExecutor(4) as ex: R = dict(zip(J, ex.map(lambda z: S.dear(Q.bot(w, f"f{z[0]}", S.ONE, z[1], "9777", KALPA_FLAT="9777", KALPA_FINE="8")), enumerate(J.values()))))
    for k, t in R.items():
        y = pd.to_datetime(t.t_in, unit="s").dt.year; Q.say(f"FOLLOW | {k} | orders, real wins, tiny wins, losers, dollars, worst drop", Q.O.table(t, S.PER)); g = t[t.bot == "grid"]; a, b = g[g.no == 1], g[g.no > 1]
        for name, x in (("the grid's first orders", a), ("the added orders", b)):
            if len(x): u = x.sort_values("usd", ascending=False); Q.say(f"FOLLOW, {name} | {k}", Q.O.table(x, S.PER)); Q.say(f"FOLLOW, {name} without their best 1% | {k}", Q.O.table(x.drop(u.index[:len(x) // 100]), S.PER))
        if len(b): Q.say(f"FOLLOW | {k} | grids with added orders by year", b[b.no == 2].groupby(y).size().to_dict())
        d = t.sort_values("t_out"); s = d.usd.groupby(pd.to_datetime(d.t_out, unit="s").dt.year).sum().round().to_dict(); Q.say(f"FOLLOW | {k} | dollars by year", s)


if __name__ == "__main__": main(*sys.argv[1:])
