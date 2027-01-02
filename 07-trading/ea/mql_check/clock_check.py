"""A662: the one bot on a broker whose clock changes on Europe's dates must make the trades it makes on the tests' clock (New York + 7 hours).
The same prices are played twice: as they are, and with every time put on Europe's clock. Usage: clock_check.py WORK_DIR (as one_check.py leaves it) [FROM_SECONDS]. Simulated. Research only: no server, no orders."""
from __future__ import annotations

import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import one_check as O
import pandas as pd


def skew(t):
    """Seconds between the two clocks for times on the tests' clock: an hour while New York has summer time and Europe has not."""
    x = pd.DatetimeIndex(pd.to_datetime(np.asarray(t, "int64"), unit="s")); ny = (x - pd.Timedelta(hours=7)).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward"); e = ny.tz_convert("Europe/Athens").tz_localize(None); return ((x - e) / pd.Timedelta(seconds=1)).to_numpy().round().astype("int64")


def main(work, start="0"):
    out = Path(work); eu = out / "europe"; eu.mkdir(exist_ok=True)
    for f in out.iterdir():
        if f.suffix in (".bin", ".csv", ".mqh") and not f.name.startswith(("one", "sep", "full", "state")): shutil.copy(f, eu / f.name)
    for f in ("m1", "EURUSD", "USDJPY", "XAGUSD"):
        p = eu / f"{f}.bin"
        if p.exists(): a = np.fromfile(p).reshape(-1, 7 if f == "m1" else 2); a[:, 0] -= skew(a[:, 0]); a.tofile(p)
    parts = {"formula": ["InpFormula"], "rules": ["InpRules"], "half hours": ["InpHalf"]}; ways = {"tests": "false", "Europe": "true", "Europe, not corrected": "false"}; jobs = [(n, w) for n in parts for w in ways]

    def one(j):
        n, way = j; d = out if way == "tests" else eu; a = ["InpMode=ONE_SWITCHES", *O.FREE, *[f"{x}=false" for x in O.OFF if x not in parts[n]], f"InpEuropeClock={ways[way]}"]; t = O.play(f"clock{n[0]}{len(way)}", "kalpa_one/KalpaOne.mq5", a, d, "1e8", start)[0]
        if d == eu: t["t_in"] += skew(t.t_in.to_numpy() + 3600)
        return t

    with ThreadPoolExecutor(4) as p: R = dict(zip(jobs, p.map(one, jobs)))
    k = ["magic", "t_in", "side"]
    for n in parts:
        a = R[n, "tests"]; w = a[skew(a.t_in) > 0]
        for way in list(ways)[1:]: b = R[n, way]; O.say(f"CLOCK | {n} | {way} | trades in the weeks apart, the same ones there; all trades, the same ones", [len(w), len(w.merge(b, on=k)), len(a), len(a.merge(b, on=k))])


if __name__ == "__main__":
    main(*sys.argv[1:])
