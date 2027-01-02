"""A669: the smallest change to the demo's grid chart: InpGridFit=false in its settings, the same bot file. Does it log and leave a signal out when the whole grid doesn't fit, and never place a lone order?
Usage: grid_skip.py PRICE EXT MACRO GVZ BOT_DIR, OLD_EA = the ea folder of the build on the demo. Simulated. Research only: no server, no orders."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

import grid_gap as Q

PER = ((2013, 2021), (2018, 2024), (2022, 2024), (2025, 2026), (2026, 2026)); SET = ["InpMagicBase=770500", "InpGrid=5", "InpGridWay=1", "InpMaxDay=15"]; SRC = Q.OLD + "kalpa_gold4/KalpaGold4.mq5"
J = {"the demo's grid now": ["InpGridFit=true"], "the same, left out when 5 don't fit": ["InpGridFit=false"], "3 orders, left out when 3 don't fit": ["InpGridFit=false", "InpGrid=3"]}


def main(price, ext, macro, gvz, work):
    w = Path(work); rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index(); m = Q.K.B.prices(price); tp = Q.A.Test(m, rd(ext), rd(macro).ry); Q.K.inputs(m, tp.sp, macro, gvz, w)  # noqa: E731
    with ThreadPoolExecutor(3) as ex: R = dict(zip(J, ex.map(lambda z: Q.bot(w, f"s{z[0]}", SRC, [*[x for x in SET if not (x.startswith("InpGrid=") and any(y.startswith("InpGrid=") for y in z[1]))], *z[1]], "9777", KALPA_FLAT="9777", KALPA_FINE="8"), enumerate(J.values()))))
    for k, t in R.items():
        Q.say(f"SKIP | {k} | orders, real wins, tiny wins, losers, dollars, worst drop", Q.O.table(t, PER)); y = pd.to_datetime(t.t_in, unit="s").dt.year; one = t[t.no == 1].groupby(y).size().to_dict(); Q.say(f"SKIP | {k} | signals traded by year; orders that filled by year", [one, t.groupby(y).size().to_dict()])


if __name__ == "__main__": main(*sys.argv[1:])
