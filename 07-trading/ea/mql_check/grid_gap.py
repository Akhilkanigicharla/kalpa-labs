"""A669: why the bot's own code and the Python test give the real grid different dollars: every grid of both, set beside each other order by order.
Usage: grid_gap.py FB PRICE FX EXT MACRO GVZ OUT BOT_DIR (walk.mqh, years.csv from the brain run). Simulated. Research only: no server, no orders."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "research"))
import one_check as O  # noqa: E402
import real_grid as Z  # noqa: E402
import run_check as K  # noqa: E402

say, CORE, A, G, V = O.say, Z.CORE, Z.A, Z.G, Z.V; G4 = O.G4; OLD = os.environ.get("OLD_EA", ""); GRID = ["InpMagicBase=770500", "InpGrid=5", "InpMaxDay=15"]; ONE = ["InpMode=ONE_SWITCHES", *[f"{x}=false" for x in O.OFF if x not in ("InpFormula", "InpGrid")]]
PER = ((2013, 2017), (2018, 2024), (2022, 2024), (2025, 2026)); day = lambda s: str(pd.to_datetime(s, unit="s"))[:16]  # noqa: E731


def bot(out, name, src, args, money, **env):
    exe = out / name; subprocess.run([sys.executable, str(O.HERE / "to_cpp.py"), str(O.HERE.parent / src), f"{exe}.cpp", str(out / "walk.mqh"), *args], check=True); subprocess.run(["g++", "-O2", "-std=c++17", "-w", f"-I{O.HERE}", "-o", str(exe), f"{exe}.cpp"], check=True)
    p = subprocess.run([str(exe), str(out / "m1.bin"), str(out / "gate.csv"), f"{exe}.csv", money, str(out)], check=True, capture_output=True, text=True, env={**os.environ, **env}); t = pd.read_csv(f"{exe}.csv", names=["magic", "t_in", "t_out", "side", "entry", "stop", "exit", "usd", "how", "note", "lot"])
    t = t[t.magic % 100 < 20].reset_index(drop=True); t["part"] = t.magic % 10; t["no"] = t.note.str.extract(r" L(\d+)$")[0].fillna(1).astype(int); t["bot"] = np.where(t.note.str.contains("grid") | (t.magic // 100 == 7705), "grid", "formula"); t["end"] = p.stdout.splitlines()[0]; return t


def python_grids(m, tp, late=False):
    """Every signal as the Python test plays it, 0.01 each, one grid of a part at a time, no account limits, without the extra $0.20."""
    sec = m.index.values.astype("datetime64[s]").astype("int64"); R = []
    for p, n in enumerate(CORE):
        c = Z.grids(tp, tp.F[n], 5, 1, True, 1e9, late); free = -1
        for j in np.flatnonzero(c["ok"]):
            if c["a"][j] <= free: continue
            free = c["end"][j]
            for k, q in enumerate(c["legs"]):
                if q.on.values[j]: R.append((p, j, k + 1, int(sec[q.i.values[j]]), int(sec[q.e.values[j]]), int(c["s"][j]), q.ent.values[j], c["risk"][j], q.usd.values[j] + A.EXTRA))
    return pd.DataFrame(R, columns=["part", "grid", "no", "t_in", "t_out", "side", "entry", "R", "usd"])


def beside(a, b, tag):
    """a: Python, b: the bot, both at 0.01."""
    b = b.sort_values(["part", "t_in", "t_out"]).copy(); b["grid"] = (b.no == 1).groupby(b.part).cumsum(); f1, f2 = (d[d.no == 1][["part", "grid", "t_in", "side"]].sort_values("t_in") for d in (a, b)); k = pd.merge_asof(f1, f2.rename(columns={"grid": "bgrid", "t_in": "bt"}), left_on="t_in", right_on="bt", by=["part", "side"], direction="nearest", tolerance=360).dropna().drop_duplicates(["part", "bgrid"])
    x = a.merge(k[["part", "grid", "bgrid"]], on=["part", "grid"]); y = b.rename(columns={"grid": "bgrid"}).merge(k[["part", "bgrid", "grid"]], on=["part", "bgrid"]); z = x.merge(y[["part", "grid", "no", "t_in", "t_out", "entry", "exit", "usd", "how"]], on=["part", "grid", "no"], how="outer", suffixes=("", "_b"), indicator=True); z["y"] = pd.to_datetime(z.t_in.fillna(z.t_in_b), unit="s").dt.year
    only_a = a.merge(k[["part", "grid"]], on=["part", "grid"], how="left", indicator="w"); only_a = only_a[only_a.w == "left_only"]; only_b = b.merge(k[["part", "bgrid"]].rename(columns={"bgrid": "grid"}), on=["part", "grid"], how="left", indicator="w"); only_b = only_b[only_b.w == "left_only"]; yr = lambda d: pd.to_datetime(d.t_in, unit="s").dt.year  # noqa: E731
    for lo, hi in PER:
        q = z[(z.y >= lo) & (z.y <= hi)]; r = {}
        for no in range(1, 6):
            u = q[q.no == no]; w = u[u._merge == "both"]; worse = w.side * (w.entry_b - w.entry); out = (w.t_out_b - w.t_out).abs() > 120
            r[no] = dict(both=len(w), python_usd=round(w.usd.sum()), bot_usd=round(w.usd_b.sum()), bot_pays_more_an_ounce=[round(float(worse.mean()), 3), round(float(worse.median()), 3)] if len(w) else 0, same_exit_minute=int((~out).sum()), same_exit_usd=[round(w.usd[~out].sum()), round(w.usd_b[~out].sum())], other_exit_usd=[round(w.usd[out].sum()), round(w.usd_b[out].sum())], only_python=[int((u._merge == "left_only").sum()), round(u.usd[u._merge == "left_only"].sum())], only_bot=[int((u._merge == "right_only").sum()), round(u.usd_b[u._merge == "right_only"].sum())])
        say(f"GAP | {tag} | {lo}-{hi} | by order number", r); pa, pb = only_a[(yr(only_a) >= lo) & (yr(only_a) <= hi)], only_b[(yr(only_b) >= lo) & (yr(only_b) <= hi)]
        say(f"GAP | {tag} | {lo}-{hi} | grids only one side has: Python [orders, dollars] by part; bot", [{CORE[p]: [len(d), round(d.usd.sum())] for p, d in s.groupby("part")} for s in (pa, pb)]); say(f"GAP | {tag} | {lo}-{hi} | all, by part: Python, bot", {CORE[p]: [round(a.usd[(a.part == p) & (yr(a) >= lo) & (yr(a) <= hi)].sum()), round(b.usd[(b.part == p) & (yr(b) >= lo) & (yr(b) <= hi)].sum())] for p in range(4)})
    return z


def main(fb, price, fx, ext, macro, gvz, out, work):
    out, w = Path(out), Path(work); out.mkdir(parents=True, exist_ok=True); V.PER = PER; g = G.main(fb, price, fx, ext, macro, gvz, str(out), out / "lot.mqh", "parts"); m, tp, D, one, yr = g["m"], g["tp"], g["days"], g["one"], g["year"]; K.inputs(m, tp.sp, macro, gvz, w); free = [*GRID[:2], *[x for x in O.FREE if "PartLosers" not in x]]
    J = {"fixed": ("gfix1", G4, free, "1e8", {}), "fixed, small steps": ("gfix8", G4, free, "1e8", {"KALPA_FINE": "8"}), "flat": ("gflat1", G4, GRID, "9777", {"KALPA_FLAT": "9777"}), "flat, small steps": ("gflat8", G4, GRID, "9777", {"KALPA_FLAT": "9777", "KALPA_FINE": "8"}), "formula flat": ("fflat1", G4, [], "9777", {"KALPA_FLAT": "9777"}), "formula flat, small steps": ("fflat8", G4, [], "9777", {"KALPA_FLAT": "9777", "KALPA_FINE": "8"}), "both flat": ("bflat1", "kalpa_one/KalpaOne.mq5", ONE, "9777", {"KALPA_FLAT": "9777"}), "both flat, small steps": ("bflat8", "kalpa_one/KalpaOne.mq5", ONE, "9777", {"KALPA_FLAT": "9777", "KALPA_FINE": "8"}), "both, growing": ("bgrow8", "kalpa_one/KalpaOne.mq5", ONE, "9777", {"KALPA_FINE": "8"}),
         "the demo's grid as it runs now, flat, small steps": ("old8", OLD + "kalpa_one/KalpaOne.mq5", ONE, "9777", {"KALPA_FLAT": "9777", "KALPA_FINE": "8"})}
    with ThreadPoolExecutor(4) as ex: R = dict(zip(J, ex.map(lambda v: bot(w, *v[:4], **v[4]), J.values())))
    for k, t in R.items(): say(f"BOT | {k} | orders, real wins, tiny wins, losers, dollars, worst drop", O.table(t, PER)); say(f"BOT | {k} | end", t.end.iloc[0] if len(t) else "")
    for k in [k for k in R if k.startswith(("both", "the demo"))]: say(f"BOT, each | {k}", {b: O.table(d, PER) for b, d in R[k].groupby("bot")})
    Z.G.dynamic = Z.dynamic; share = {n: Z.EQ * .005 * np.array([g["W"].get(int(u), {}).get(n, 0) for u in yr[one[n]["a"]]]) * g["scale"][one[n]["a"]] for n in CORE}; more = lambda c: dict(c, legs=[q.assign(usd=q.usd + A.EXTRA * q.on) for q in c["legs"]])  # noqa: E731
    F = {n: ([more(one[n])], share[n], g["brain"][n]) for n in CORE}; P = {n: ([more(Z.grids(tp, tp.F[n], 5, 1, True, .01 * Z.EQ))], share[n], g["brain"][n]) for n in CORE}
    for k, b in (("formula", {"formula": F}), ("grid", {"grid": P}), ("both", {"formula": F, "grid": P})): say(f"PYTHON | {k}, flat, without the extra $0.20", V.table(m, G.account(b, Z.EQ, 15, D, live_rules=True)[0]))
    a = python_grids(m, tp); z = beside(a, R["fixed"], "fixed"); z8 = beside(a, R["fixed, small steps"], "fixed, small steps")
    d = z8.assign(gap=z8.usd_b.fillna(0) - z8.usd.fillna(0)); d["q"] = pd.to_datetime(d.t_in.fillna(d.t_in_b), unit="s").dt.to_period("Q").astype(str); s = d.groupby("q").gap.sum(); say("QUARTERS | bot minus Python, small steps", s.round().to_dict())
    for name in ("2019Q3", s[s.index >= "2018"].idxmin()):
        for (p, n), x in d[d.q == name].groupby(["part", "grid"]): say(f"QUARTER {name} | {CORE[int(p)]}", " || ".join(f"L{int(r.no)} py {day(r.t_in) if r.t_in == r.t_in else '-'} {r.entry:.2f} -> {day(r.t_out) if r.t_out == r.t_out else '-'} {r.usd:.2f} | bot {day(r.t_in_b) if r.t_in_b == r.t_in_b else '-'} {r.entry_b:.2f} -> {day(r.t_out_b) if r.t_out_b == r.t_out_b else '-'} {r.usd_b:.2f} {r.how}" for r in x.itertuples()))


if __name__ == "__main__": main(*sys.argv[1:])
