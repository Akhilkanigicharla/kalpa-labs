"""A672: five trades of July to December 2026 ended at their stop on real ticks at or just after the broker's daily break. Does it help to take a trade that is in profit, and not covered yet, to entry plus costs (1) or to close it in profit (2) in the 15 minutes before the break? A trade at a loss is never closed.
Written after seeing July to December 2026, so those months don't count as proof: judge on 2013 to June 2026. Usage: break_guard.py PRICE EXT MACRO GVZ BOT_DIR. Simulated, about double costs. Research only: no server, no orders."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

import grid_gap as Q
import grid_safe as S

F = S.SETS["formula alone"]; J = {"formula as it is": F, **{f"{n} from {r}R": [*F, f"InpBreakGuard={g}", f"InpBreakAtR={r}"] for g, n in ((1, "stop to entry before the break"), (2, "closed in profit before the break")) for r in (0.1, 0.25)}}
SEEN = pd.Timestamp("2026-07-01").timestamp(); PER = {"2013 to 2021": (2013, 2021), "2018 to 2024": (2018, 2024), "2022 to 2024": (2022, 2024), "2025 to June 2026": (2025, 2026)}


def row(t): d = t.sort_values("t_out").usd; e = d.cumsum(); return [len(t), int((d < 0).sum()), round(float(d.sum())), round(float((e.cummax().clip(lower=0) - e).max())) if len(t) else 0]  # noqa: E731


def main(price, ext, macro, gvz, work):
    w = Path(work); rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index(); m = Q.K.B.prices(price); tp = Q.A.Test(m, rd(ext), rd(macro).ry); Q.K.inputs(m, tp.sp, macro, gvz, w)  # noqa: E731
    with ThreadPoolExecutor(4) as ex: R = dict(zip(J, ex.map(lambda z: S.dear(Q.bot(w, f"b{z[0]}", S.ONE, z[1], "9777", KALPA_FLAT="9777", KALPA_FINE="8")), enumerate(J.values()))))
    for k, t in R.items():
        y, old = pd.to_datetime(t.t_in, unit="s").dt.year, t.t_in < SEEN; Q.say(f"BREAK | {k} | orders, losers, dollars, worst drop", {**{n: row(t[y.between(*p) & old]) for n, p in PER.items()}, "July to 11 December 2026 (seen)": row(t[~old])})
        h = pd.to_datetime(t.t_out, unit="s").dt.hour; Q.say(f"BREAK | {k} | out in the hour after the break, before July 2026", row(t[(h == 1) & old])); Q.say(f"BREAK | {k} | dollars by year", t.usd.groupby(pd.to_datetime(t.t_out, unit="s").dt.year).sum().round().to_dict())


if __name__ == "__main__": main(*sys.argv[1:])
