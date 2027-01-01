"""A659: the formula bot in MetaTrader's own tester (broker's 1-minute prices) beside the same bot's code over our prices, both without a gate file and with the brain compiled in. Simulated, both of them.
Both brains learned from these same years, so the dollars are not a fair past result; the question here is only whether the two testers agree. Usage: mt5_compare.py M1_VOL.parquet OUTSIDE.csv MACRO.csv GVZ.csv WORK_DIR [MT5_DEALS.csv]"""
import sys
from pathlib import Path

import numpy as np
import one_check as O
import pandas as pd
import run_check as K

PART = ["ASIA", "H4", "MS", "FIVE"]
num = lambda s: pd.to_numeric(s.astype(str).map(lambda v: "".join(v.split())), errors="coerce").fillna(0)  # noqa: E731


def mt5(path):
    """Entries with their part, and each closed trade: an 'out' closes the open trade of the other side with the same lot whose stop or end it is, oldest first."""
    d = pd.read_csv(path); d = d[d.Type.isin(["buy", "sell"])].copy(); d["t"] = pd.to_datetime(d.Time, format="%Y.%m.%d %H:%M:%S"); d["usd"] = num(d.Profit) + num(d.Swap) + num(d.Commission); d["price"] = num(d.Price); d["raw"] = num(d.Profit); op, out = [], []
    for r in d.itertuples():
        s = 1 if r.Type == "buy" else -1
        if r.Direction == "in": op.append(dict(t_in=r.t, side=s, entry=r.price, lot=r.Volume, part=str(r.Comment).replace("G4 ", "").split()[0])); continue
        k = [i for i, q in enumerate(op) if q["side"] == -s and abs(q["lot"] - r.Volume) < 1e-9 and abs((r.price - q["entry"]) * q["side"] * 100 * q["lot"] - r.raw) < .6 * 100 * q["lot"] * .02 + .02]; k = k or [i for i, q in enumerate(op) if q["side"] == -s and abs(q["lot"] - r.Volume) < 1e-9]
        if k: q = op.pop(k[0]); out.append(q | dict(t_out=r.t, exit=r.price, usd=r.usd, how=str(r.Comment)))
    return pd.DataFrame(out)


def years(t): return {str(y): [len(g), int((g.usd > 0).sum()), int((g.usd <= 0).sum()), round(float(g.usd.sum()))] for y, g in t.groupby(t.t_out.dt.year)}


def main(price, ext, macro, gvz, work, deals=str(K.R / "validation/mt5-tester-formula-2022-2026.csv")):
    out = Path(work); out.mkdir(parents=True, exist_ok=True); rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index(); m = K.B.prices(price); tp = K.A.Test(m, rd(ext), rd(macro).ry); K.inputs(m, tp.sp, macro, gvz, out); (out / "gate.csv").write_text("")  # noqa: E731
    import subprocess; n = out / "mt5like"; subprocess.run([sys.executable, str(O.HERE / "to_cpp.py"), str(O.HERE.parent / O.G4), str(n) + ".cpp", ""], check=True); subprocess.run(["g++", "-O2", "-std=c++17", "-w", f"-I{O.HERE}", "-o", str(n), str(n) + ".cpp"], check=True)
    import os; p = subprocess.run([str(n), str(out / "m1.bin"), str(out / "gate.csv"), str(out / "ours.csv"), "9777"], check=True, capture_output=True, text=True, env={**os.environ, "KALPA_FROM": str(int(pd.Timestamp("2022-01-01").timestamp()))})
    a = pd.read_csv(out / "ours.csv", names=["magic", "t_in", "t_out", "side", "entry", "stop", "exit", "usd", "how", "note", "lot"]); a["part"] = [PART[i % 10] for i in a.magic - 770400]; a["t_in"], a["t_out"] = pd.to_datetime(a.t_in, unit="s"), pd.to_datetime(a.t_out, unit="s"); b = mt5(deals); b = b[b.t_in <= m.index[-1]]
    O.say("MT5 TESTER | trades, won, lost, dollars by the year they closed", years(b)); O.say("OUR TEST, the same code | trades, won, lost, dollars by the year they closed", years(a)); O.say("OUR WORDS", p.stdout.replace("\n", " | ")[:600])
    used, rows = set(), []
    for r in a.itertuples():
        k = b.index[(b.part == r.part) & (b.side == r.side) & ((b.t_in - r.t_in).abs() <= pd.Timedelta("30min"))]; k = [i for i in k if i not in used]
        if k: j = min(k, key=lambda i: abs(b.t_in[i] - r.t_in)); used.add(j); rows.append((r.part, r.usd, b.usd[j], r.lot, b.lot[j], r.entry - b.entry[j], (b.t_out[j] - r.t_out).total_seconds() / 60))
    x = pd.DataFrame(rows, columns=["part", "ours", "mt5", "lot", "lot5", "d_entry", "d_out"]); O.say("SAME TRADE IN BOTH (part, side, entry within 30 minutes)", dict(ours=len(a), mt5=len(b), both=len(x), same_lot=round(float((x.lot == x.lot5).mean()), 3), both_won_or_both_lost=round(float(((x.ours > 0) == (x.mt5 > 0)).mean()), 3), entry_gap_dollars=[round(float(x.d_entry.abs().quantile(q)), 2) for q in (.5, .95)], dollars_for_0_01_lot=[round(float((x.ours / x.lot / 100).sum())), round(float((x.mt5 / x.lot5 / 100).sum()))]))
    for q, g in x.groupby("part"): O.say(f"SAME | {q}", dict(ours=int((a.part == q).sum()), mt5=int((b.part == q).sum()), both=len(g), won_or_lost_alike=round(float(((g.ours > 0) == (g.mt5 > 0)).mean()), 3), ours_dollars=round(float(a.usd[a.part == q].sum())), mt5_dollars=round(float(b.usd[b.part == q].sum()))))
    O.say("ONLY OURS, first ten", a[~a.index.isin([])].loc[[i for i, r in a.iterrows() if not ((b.part == r.part) & (b.side == r.side) & ((b.t_in - r.t_in).abs() <= pd.Timedelta("30min"))).any()][:10], ["part", "t_in", "side", "entry"]].astype(str).values.tolist()); O.say("ONLY MT5, first ten", b.loc[[i for i in b.index if i not in used][:10], ["part", "t_in", "side", "entry"]].astype(str).values.tolist())


if __name__ == "__main__":
    main(*sys.argv[1:])
