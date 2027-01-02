"""A666: what the one bot does at its profit target: its own code over every 1-minute price, with no target, banking by closing the trades in profit, banking without closing, and the old way (stopped for good at the first target).
Usage: bank_check.py WORK_DIR [FROM_SECONDS [M1_VOL.parquet OUTSIDE.csv MACRO.csv GVZ.csv]]. Simulated. Research only: no server, no orders."""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import one_check as O
import pandas as pd

WAYS = {"no target": [], "banks, closes its trades in profit": ["InpTarget=10850.0"], "banks, closes nothing": ["InpTarget=10850.0", "InpTargetClose=false"], "banks when the balance less open losses is there": ["InpTarget=10850.0", "InpTargetNet=true"]}
SETS = {"formula": ["InpFormula"], "formula and grid": ["InpFormula", "InpGrid"]}


def main(work, start="0", *files):
    out = Path(work)
    if files:
        import run_check as K
        rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index(); m = K.B.prices(files[0]); tp = K.A.Test(m, rd(files[1]), rd(files[2]).ry); K.inputs(m, tp.sp, files[2], files[3], out)  # noqa: E731
    jobs = [(s, w, ["InpMode=ONE_SWITCHES", *[f"{x}=false" for x in O.OFF if x not in on], *extra]) for s, on in SETS.items() for w, extra in WAYS.items()]
    with ThreadPoolExecutor(3) as p: res = list(p.map(lambda j: O.play(f"bank{j[0]}", "kalpa_one/KalpaOne.mq5", j[1][2], out, "9777", start), enumerate(jobs)))
    for (s, w, _), (t, log) in zip(jobs, res):
        t = t.sort_values("t_out", kind="stable"); early = t[t.how != "stop"]; O.say(f"BANK | {s} | {w} | orders, real wins, tiny wins, losers, dollars, worst drop", O.table(t)); O.say(f"BANK | {s} | {w} | losers the bot closed itself, closed by the bot in profit, last trade, its words", [int((early.usd <= 0).sum()), len(early), str(pd.to_datetime(t.t_in.max(), unit="s"))[:10], log.replace("\n", " | ")[:700]])
        if w == "no target": hit = t.t_out[9777 + t.usd.cumsum() >= 10850]; b = t[t.t_in < hit.iloc[0]] if len(hit) else t; O.say(f"BANK | {s} | stopped for good at the first target ({str(pd.to_datetime(hit.iloc[0], unit='s'))[:10] if len(hit) else 'never reached'}) | orders, real wins, tiny wins, losers, dollars, worst drop", O.table(b))


if __name__ == "__main__": main(*sys.argv[1:])
