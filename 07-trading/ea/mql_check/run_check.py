"""A651: runs the demo bots' own code over every 1-minute price and sets it beside the Python test: signals, orders, real wins, tiny wins, losers, dollars.
Usage: run_check.py FB_DIR M1_VOL.parquet FX_DIR OUTSIDE.csv MACRO.csv GVZ.csv WORK_DIR, where WORK_DIR already holds the files of research/gold_brain.py (one brain a year, each from earlier trades). Simulated. Research only: no server, no orders."""
from __future__ import annotations

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
R = HERE.parents[1] / "research"
sys.path[:0] = [str(R.parent), str(R), str(R / "validation")]
import all_asks as A  # noqa: E402
import fb_run as B  # noqa: E402
import fourteen_inputs as I  # noqa: E402

say = A.say
FREE = ["InpMaxDay=1000000", "InpOpenRiskCapPct=1e9", "InpPartLosers=1000000", "InpDayStopPct=1e9", "InpFixedLot=0.01"]          # no account limits: every signal shows
PARTS = {0: "Reel EA Forex LAB: break of Asian session", 1: "Reel EA Forex LAB: break of yesterday", 2: "Reel EA Forex LAB: break of last 24 hours", 3: "Reel PropLens: 30-minute range and sweeps, New York", 4: "Reel PropLens: 30-minute range and sweeps, New York", 5: "Reel Samir Varma: first 15-minute bar, New York",
         6: "Lower time frame: the H4 breakout on H1, with the H4 trend", 7: "Lower time frame: the H4 breakout on M15, with the H4 trend", 8: "Lower time frame: the H4 breakout on M5, with the H4 trend", 9: "Reel EMA channel, breakout", 10: "Reel EMA channel, pullback", 37: "Top bots: Asia drift", 38: "Top bots: Asian range", 39: "Top bots: Asian range FB", 40: "Top bots: Asian range TR", 41: "Top bots: London range", 42: "Top bots: Prior-day break",
         43: "Top bots: Intraday momentum", 44: "Initial balance breakout", 45: "Initial balance, Madonna", 46: "VWAP wave", 47: "Unger, world cup", 48: "Reel: CRT", 49: "Reel: market profile", 50: "Trade Father", 51: "Candle group", 52: "Fibonacci OTE", 53: "Valid FVG", 54: "Asian range, equal highs and lows", 55: "Three candles", 56: "Volatility wall of the day, fade", 57: "Volatility wall of the day, follow", 58: "Reel ATrain: 90% walls as drawn"}
PARTS |= {11 + i: f"Critical Trading: {n}" for i, n in enumerate(("connors-7day-low", "breakout-pullback", "five-bar-low", "ma-channel", "bollinger-trend", "twenty-pct", "elder-screen", "engulfing", "rsi2-adx", "harami-piercing", "williams-r", "calendar", "ma-cross"))} | {24 + i: f"Top bots: {n}" for i, n in enumerate(("GR2 1h 48", "GR2 1h 96", "GR2 4h 30", "GR2 1D 2", "GR2 1D 5", "GR2 1D 10", "GR2 1D 20", "GR 1h n3", "GR 1h n6", "GR 4h n3", "GR 4h n6", "GR 1D n2", "GR 1D n4"))}
BOTS = {"Formula": ("kalpa_gold4/KalpaGold4.mq5", []), "Grid": ("kalpa_gold4/KalpaGold4.mq5", ["InpMagicBase=770500", "InpGrid=5", "InpMaxDay=15"]), "Extra, the 61 added rules": ("kalpa_everything/KalpaExtra.mq5", []), "Free Extra": ("kalpa_everything/KalpaExtra.mq5", FREE)}


def inputs(m, sp, macro, gvz, out):
    """Prices and the daily gate file (real yields and the dollar against 20 values earlier, gold's volatility index), each value from the day it was public."""
    t = (m.index.values.astype("datetime64[s]").astype("int64")).astype(float); np.column_stack([t, m.open.values, m.high.values, m.low.values, m.close.values, sp, m.vol.values if "vol" in m else np.ones(len(m))]).astype("<f8").tofile(out / "m1.bin"); rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index()  # noqa: E731
    d, g = rd(macro), rd(gvz); days = pd.date_range(m.index[0].normalize(), m.index[-1].normalize()); known = lambda s, lag: s.dropna().set_axis(s.dropna().index + pd.Timedelta(days=lag)).reindex(days, method="ffill")  # noqa: E731
    a, b = known((d.ry.dropna() < d.ry.dropna().shift(20)).astype(float), 2).fillna(0), known((d.dxy.dropna() < d.dxy.dropna().shift(20)).astype(float), 5).fillna(0); v = known(pd.to_numeric(g.iloc[:, 0], errors="coerce"), 2).fillna(0)
    (out / "gate.csv").write_text("".join(f"{x:%Y.%m.%d};{int(p)};{int(q)};{z:.2f}\n" for x, p, q, z in zip(days, a, b, v)))


def run(name, out):
    src, args = BOTS[name]; n = name.split(",")[0].replace(" ", ""); subprocess.run([sys.executable, str(HERE / "to_cpp.py"), str(HERE.parent / src), str(out / f"{n}.cpp"), str(out / "walk.mqh"), *args], check=True); subprocess.run(["g++", "-O2", "-std=c++17", "-w", f"-I{HERE}", "-o", str(out / n), str(out / f"{n}.cpp")], check=True)
    p = subprocess.run([str(out / n), str(out / "m1.bin"), str(out / "gate.csv"), str(out / f"{n}.csv"), "1e8" if name.startswith("Free") else "9777", str(out)], check=True, capture_output=True, text=True); say(f"BOT {name}", p.stdout.replace("\n", " | ")); t = pd.read_csv(out / f"{n}.csv", names=["magic", "t_in", "t_out", "side", "entry", "stop", "exit", "usd", "how", "note", "lot"])
    for c in ("t_in", "t_out"): t[c] = pd.to_datetime(t[c], unit="s")
    t["r"] = t.usd / ((t.entry - t.stop).abs() * 100 * t.lot); return t


def table(t):
    y = t.t_out.dt.year; out = {}
    for a, b in A.PERIODS: z = t[(y >= a) & (y <= b)].sort_values("t_out"); c = np.r_[0, z.usd.cumsum()]; out[f"{a}-{b}"] = [len(z), int((z.r >= .25).sum()), int(((z.r > 0) & (z.r < .25)).sum()), int((z.r <= 0).sum()), round(float(z.usd.sum())), round(float((np.maximum.accumulate(c) - c).max()))]
    return out


def main(fb, price, fx, ext, macro, gvz, work):
    out = Path(work); out.mkdir(parents=True, exist_ok=True); rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index(); m = B.prices(price); tp = A.Test(m, rd(ext), rd(macro).ry); inputs(m, tp.sp, macro, gvz, out)  # noqa: E731
    say("COLUMNS", "orders, real wins, tiny wins, losers, dollars, worst drop"); T = dict(zip(BOTS, ThreadPoolExecutor(4).map(lambda n: run(n, out), BOTS))); names = ["ASIA", "H4", "MS", "FIVE"]
    for n in ("Formula", "Grid"):
        t = T[n]; say(f"ALL {n}", table(t)); say(f"LOTS {n}", {str(k): int(v) for k, v in t.lot.round(2).value_counts().sort_index().items()}); say(f"LOSERS NOT CLOSED BY THE STOP {n}", int(((t.usd <= 0) & (t.how != "stop")).sum()))
        for k, g in t.groupby(t.magic % 100): say(f"PART {n} {names[k]}", table(g))
    for p in A.CORE: f = tp.F[p]; k = pd.DatetimeIndex(tp.m.index[f.a.values]).year; say(f"PYTHON signals {p}", {f"{a}-{b}": int(((k >= a) & (k <= b)).sum()) for a, b in A.PERIODS})
    t = T["Extra, the 61 added rules"]; say("ALL Extra", table(t)); say("LOSERS NOT CLOSED BY THE STOP Extra", int(((t.usd <= 0) & (t.how != "stop")).sum()))
    for k, g in t.groupby("magic"): say(f"RULE {k - 770800} {g.note.iloc[0]}", table(g))

    A.DAYS = tp.g.days; P = A.more_parts(tp, fb, fx, gvz) | I.top_bots(tp); F = T["Free Extra"]; say("SAME AS PYTHON?", "the bot's entries with no account limits | share with a Python signal of the same side within 3 minutes | Python's signals in the same years | share of those the bot has")
    for k, n in PARTS.items():
        g = F[F.magic == 770800 + k]; f = P.get(n)
        if f is None or not len(g): say(f"SAME {k} {n}", dict(bot=len(g), python=0 if f is None else len(f))); continue
        t = m.index.values[f.a.values.astype(np.int64)].astype("datetime64[s]").astype("int64"); lo, hi = max(t.min(), g.t_in.min().timestamp()), min(t.max(), g.t_in.max().timestamp()); w = g.t_in.values.astype("datetime64[s]").astype("int64"); w, s = w[(w >= lo) & (w <= hi)], g.side.values[(w >= lo) & (w <= hi)]; tt, ss = t[(t >= lo) & (t <= hi)], f.s.values[(t >= lo) & (t <= hi)]
        near = lambda a, sa, b, sb: np.mean([np.any(np.abs(np.sort(b[sb == q])[np.clip(np.searchsorted(np.sort(b[sb == q]), x) + np.array([-1, 0]), 0, max((sb == q).sum() - 1, 0))] - x) <= 180) if (sb == q).any() else False for x, q in zip(a, sa)]) if len(a) else 0.0  # noqa: E731
        say(f"SAME {k} {n}", [len(w), round(float(near(w, s, tt, ss)), 2), len(tt), round(float(near(tt, ss, w, s)), 2)])


if __name__ == "__main__":
    main(*sys.argv[1:])
