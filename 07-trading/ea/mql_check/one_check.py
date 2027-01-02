"""A659: proves KalpaOne equal to the separate bots, part by part: the bots' own code over the same 1-minute prices, every trade set beside the other's; then KalpaOne in full.
Usage: one_check.py WORK_DIR (m1.bin, gate.csv, slow.csv, years.csv, walk.mqh as run_check.py leaves them) [FROM_SECONDS]. Simulated. Research only: no server, no orders."""
from __future__ import annotations

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OFF = ["InpFormula", "InpGrid", "InpMartingale", "InpHedge", "InpRules", "InpHalf", "InpSetups"]
FREE = ["InpMaxDay=1000000", "InpPartLosers=1000000", "InpDayStopPct=1e9", "InpFixedLot=0.01"]                 # with $100 million: no account limit is ever reached, every signal shows
G4 = "kalpa_gold4/KalpaGold4.mq5"
PAIRS = {"Formula": (["InpFormula"], 0, G4, [], 770400), "Grid": (["InpGrid"], 10, G4, ["InpMagicBase=770500", "InpGrid=5", "InpMaxDay=15"], 770500), "Martingale": (["InpMartingale"], 20, G4, ["InpMagicBase=770550", "InpMartingale=true"], 770550), "Hedge": (["InpHedge"], 30, G4, ["InpMagicBase=770560", "InpHedge4=true", "InpMaxDay=15"], 770560),
         "Rules": (["InpRules"], 100, "kalpa_everything/KalpaExtra.mq5", ["InpDayStopOwn=true"], 770800), "Half": (["InpHalf"], 200, "kalpa_half/KalpaHalf.mq5", ["InpVega=false"], 770900)}


def say(k, v): print(f"{k} {v}", flush=True)


def play(name, src, args, out, money, start="0"):
    subprocess.run([sys.executable, str(HERE / "to_cpp.py"), str(HERE.parent / src), str(out / f"{name}.cpp"), str(out / "walk.mqh"), *args], check=True); subprocess.run(["g++", "-O2", "-std=c++17", "-w", f"-I{HERE}", "-o", str(out / name), str(out / f"{name}.cpp")], check=True)
    p = subprocess.run([str(out / name), str(out / "m1.bin"), str(out / "gate.csv"), str(out / f"{name}.csv"), money, str(out)], check=True, capture_output=True, text=True, env={**os.environ, "KALPA_FROM": start}); f = out / f"{name}.csv"
    t = pd.read_csv(f, names=["magic", "t_in", "t_out", "side", "entry", "stop", "exit", "usd", "how", "note", "lot"]) if f.stat().st_size else pd.DataFrame(columns=["magic", "t_in", "t_out", "side", "entry", "stop", "exit", "usd", "how", "note", "lot"]); return t, p.stdout


def same(a, b, cols):
    """How many trades are the same in every one of these columns, and how many each side has alone."""
    k = [tuple(x) for x in a[cols].round(2).itertuples(index=False)]; q = [tuple(x) for x in b[cols].round(2).itertuples(index=False)]; x = pd.Series(k).value_counts(); y = pd.Series(q).value_counts(); both = int(pd.concat([x, y], axis=1).fillna(0).min(axis=1).sum()); return dict(one_bot=len(k), separate=len(q), same=both, share=round(both / max(len(k), len(q), 1), 4))


def apart(a, b):
    """A668: what the trades are that are not the same to the cent: the same order at a slightly other price or minute, or one that only one side has."""
    key = ["part", "t_in", "side", "entry", "stop"]; f = lambda d: d.assign(n=d[key].round(2).groupby(key).cumcount(), **d[["entry", "stop"]].round(2))  # noqa: E731
    x, y = f(a), f(b); m = x[[*key, "n"]].merge(y[[*key, "n"]], how="outer", indicator=True); A, B = (d.merge(m[m._merge == s][[*key, "n"]]) for d, s in ((x, "left_only"), (y, "right_only"))); free = B.sort_values("t_in").to_dict("records"); z = dict(same_minute_price_differs=0, within_an_hour=0, only_in_the_one_bot=0); gap = []
    for r in A.sort_values("t_in").to_dict("records"):
        c = [q for q in free if q["part"] == r["part"] and q["side"] == r["side"] and abs(q["t_in"] - r["t_in"]) <= 3600]
        if not c: z["only_in_the_one_bot"] += 1; continue
        q = min(c, key=lambda q: abs(q["t_in"] - r["t_in"])); free.remove(q); z["same_minute_price_differs" if q["t_in"] == r["t_in"] else "within_an_hour"] += 1; gap.append((abs(q["entry"] - r["entry"]), abs(q["stop"] - r["stop"]), pd.Timestamp(r["t_in"], unit="s").year))
    return z | dict(only_in_the_separate_bot=len(free), entry_gap_middle_and_largest=[round(float(f([g[0] for g in gap])), 3) for f in (np.median, max)] if gap else 0, stop_gap_middle_and_largest=[round(float(f([g[1] for g in gap])), 3) for f in (np.median, max)] if gap else 0, years=pd.Series([g[2] for g in gap]).value_counts().sort_index().to_dict())


def table(t, years=((2013, 2017), (2018, 2024), (2025, 2026), (2013, 2021), (2022, 2024))):
    d = pd.to_datetime(t.t_out, unit="s"); r = t.usd / ((t.entry - t.stop).abs() * 100 * t.lot); z = {}
    for a, b in years: k = (d.dt.year >= a) & (d.dt.year <= b); c = t.usd[k].cumsum(); z[f"{a}-{b}"] = [int(k.sum()), int((r[k] >= .25).sum()), int(((r[k] > 0) & (r[k] < .25)).sum()), int((r[k] <= 0).sum()), round(float(t.usd[k].sum())), round(float((c.cummax().clip(lower=0) - c).max())) if k.any() else 0]
    return z


def whole(t):
    """A669: every grid as one thing: how many orders it got, what the worst one lost, and the most orders that stood at risk together. An order is at risk until the next one of its grid goes in: the bot only adds when the one before is covered."""
    t = t.sort_values(["part", "t_in", "t_out"]).assign(no=t.note.str.extract(r" L(\d+)$")[0].fillna(1).astype(int)); t["grid"] = t.groupby("part").no.transform(lambda s: (s == 1).cumsum()); g = t.groupby(["part", "grid"]); u = g.usd.sum(); n = g.no.max(); k = u.idxmin(); first = pd.to_datetime(g.t_in.min(), unit="s").dt.year
    hurt = t[t.usd < -.25 * (t.entry - t.stop).abs() * 100 * t.lot].groupby(["part", "grid"]).size()
    return dict(grids=len(u), by_orders_filled=n.value_counts().sort_index().to_dict(), won=int((u > 0).sum()), lost=int((u <= 0).sum()), worst=[round(float(u.min()), 1), str(pd.to_datetime(g.t_in.min()[k], unit="s").date())], most_full_losers_in_one_grid=int(hurt.max()) if len(hurt) else 0, grids_by_year=first.value_counts().sort_index().to_dict(), with_2_or_more=first[n > 1].value_counts().sort_index().to_dict())


def pair(item):
    name, (on, off, src, args, base), out, start = item; one = ["InpMode=ONE_SWITCHES", *[f"{x}=false" for x in OFF if x not in on]]; res = {}
    jobs = [(tag, extra, money) for tag, extra, money in (("no limits", FREE, "1e8"), ("with the limits", [], "9777"))]
    mine = lambda j: (lambda tag, extra, money: play(f"one{name}{tag[:2]}", "kalpa_one/KalpaOne.mq5", one + extra, out, money, start)[0])(*j)  # noqa: E731
    his = lambda j: (lambda tag, extra, money: play(f"sep{name}{tag[:2]}", src, [y for y in args if y.split("=")[0] not in [x.split("=")[0] for x in extra]] + [x for x in extra if not (src == G4 and x.startswith("InpPartLosers"))], out, money, start)[0])(*j)  # noqa: E731
    with ThreadPoolExecutor(4) as p: A, B = [p.submit(mine, j) for j in jobs], [p.submit(his, j) for j in jobs]
    for (tag, _, _), a, b in zip(jobs, [x.result() for x in A], [x.result() for x in B]):
        a["part"], b["part"] = a.magic - 771000 - off, b.magic - base; res[tag] = same(a, b, ["part", "t_in", "side", "entry", "stop"]), same(a, b, ["part", "t_in", "t_out", "side", "entry", "stop", "exit", "lot"]), int(((a.usd <= 0) & (a.how != "stop")).sum()), a, b
    return name, res


def main(work, start="0", *files):
    """With files (M1_VOL.parquet OUTSIDE.csv MACRO.csv GVZ.csv) the prices and the gate are written first, as run_check.py does."""
    out = Path(work)
    if files:
        import run_check as K
        rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index(); m = K.B.prices(files[0]); tp = K.A.Test(m, rd(files[1]), rd(files[2]).ry); K.inputs(m, tp.sp, files[2], files[3], out)  # noqa: E731
    only = os.environ.get("ONLY", "")                # one part, or "full": the free machines do them side by side
    for name, res in ThreadPoolExecutor(3).map(pair, [(k, v, out, start) for k, v in PAIRS.items() if only in ("", k)]):
        for tag, (x, y, bad, a, b) in res.items():
            say(f"EQUAL | {name} | {tag} | entries; entries, exits and lots; losers the one bot closed itself", [x, y, bad]); say(f"TABLE | {name} | {tag} | one bot; separate", [table(a), table(b)]); say(f"APART | {name} | {tag}", apart(a, b))
            if name == "Grid": say(f"GRIDS | {tag} | the one bot", whole(a)); say(f"GRIDS | {tag} | the separate bot", whole(b))
    if only not in ("", "full"): return
    sw = lambda *on: ["InpMode=ONE_SWITCHES", *[f"{x}=false" for x in OFF if x not in on]]  # noqa: E731
    say("FULL", "the one bot with these parts sharing one account of $9,777 and one 2% limit. Half hours are left out: the file's brain learned from these same years. Setups can't run here: MetaTrader's tester does them")
    runs = {"formula": sw("InpFormula"), "formula and grid": sw("InpFormula", "InpGrid"), "formula, grid, martingale, hedge and rules": sw("InpFormula", "InpGrid", "InpMartingale", "InpHedge", "InpRules"), "formula, as the E8 settings": sw("InpFormula") + ["InpMaxDay=10", "InpNoOpposite=true", "InpFirmFloor=9200.0", "InpFirmDayPct=2.5"]}
    for (tag, _), (t, log) in zip(runs.items(), ThreadPoolExecutor(3).map(lambda x: play(f"full{x[0]}", "kalpa_one/KalpaOne.mq5", x[1][1], out, "10000" if "E8" in x[1][0] else "9777", start), enumerate(runs.items()))):
        d = pd.to_datetime(t.t_in, unit="s").dt.normalize(); say(f"FULL | {tag} | orders, real wins, tiny wins, losers, dollars, worst drop", table(t)); say(f"FULL | {tag} | busiest day, losers the bot closed itself, its words", [int(d.value_counts().max()) if len(d) else 0, int(((t.usd <= 0) & (t.how != "stop")).sum()), log.replace("\n", " | ")[:900]])


if __name__ == "__main__":
    main(*sys.argv[1:])
