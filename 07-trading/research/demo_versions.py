"""A649: the versions that go on the demo, exactly as they go on it (0.01 lot for every order, one 2% limit over all of them), and the same bots inside the rules of three firms that sell challenge accounts.
Usage: demo_versions.py FB_DIR M1_VOL.parquet FX_DIR OUTSIDE.csv MACRO.csv GVZ.csv. Simulated, research only: no server, no orders, not investment advice."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE / "validation")]
import all_asks as A  # noqa: E402
import fb_run as B  # noqa: E402
import fourteen_inputs as I  # noqa: E402
import gq_sim as Q  # noqa: E402

say = A.say; EQ = 9777.0; PER = A.PERIODS
FIRMS = {"FXIFY Two Phase": ((.10, .05), .04, .10, True), "The5ers High Stakes": ((.10, .05), .05, .10, False), "E8 Pro": ((.08,), .025, .08, False)}      # goals of the steps, a day's limit, the whole limit, does the whole limit follow the best close up


def outcomes(tp, f, N, way=1):
    """Every signal by itself with N orders: the whole risk in dollars for 0.01 lot each, when it ends, when it carries no risk, and its orders one by one."""
    g = tp.g; f = f.sort_values("a", kind="stable").reset_index(drop=True); goal = f.goal.fillna(np.inf).values.astype(float) if "goal" in f else np.full(len(f), np.inf); px = f.px.values.astype(float) if "px" in f else np.full(len(f), np.nan)
    ok, gain, risk, e, sf, pk, used, en, LI, LE, LG, LR = A.run(g.o, g.h, g.l, tp.sp, A.SLIP, f.a.values.astype(np.int64), f.x.values.astype(np.int64), f.s.values.astype(np.int64), f.dist.values.astype(float), f.stop.values.astype(float), A.STEPS, goal, True, N, way, False, px); s = f.s.values; sw = np.where(s > 0, Q.SWAP_LONG, Q.SWAP_SHORT) / 100; R0 = LR[:, 0]; L = []
    for k in range(N):
        on = ok & (LR[:, k] > 0); fee = np.where(on, Q.nights(g.ns[LI[:, k]], g.ns[LE[:, k]]) * sw + A.EXTRA, 0.0); L.append(pd.DataFrame(dict(on=on, i=LI[:, k], e=LE[:, k], usd=LG[:, k] - fee, r=(LG[:, k] - fee) / np.where(on, LR[:, k], 1), ent=en + way * s * R0 * k / N)))
    whole = R0 * N if way > 0 else sum(np.maximum(R0 - R0 * k / N, 0) for k in range(N))
    return dict(ok=ok, a=f.a.values.astype(np.int64), s=s, risk=whole, end=e, safe=sf, legs=L)


def account(bots, lot=1.0, eq=EQ, most=15):
    """bots: {name: {part: [choices of orders, biggest first]}}. One limit of 2% over everything that is open, 1% day stop and `most` new orders a day for each bot; a part waits until its last signal is over."""
    S = [(c[0]["a"][j], b, p, j) for b, P in bots.items() for p, c in P.items() for j in np.flatnonzero(c[0]["ok"])]; S.sort(key=lambda z: (z[0], z[1], z[2])); busy = {}; live = []; took = []; day = {}; pnl = {}; closing = []; skip = dict(limit=0, busy=0, day=0); D = BD; import heapq  # noqa: E702
    for a, b, p, j in S:
        d = D[a]
        while closing and closing[0][0] <= a: e, bb, u = heapq.heappop(closing); pnl[bb, D[e]] = pnl.get((bb, D[e]), 0) + u
        if busy.get((b, p), -1) >= a: skip["busy"] += 1; continue
        if pnl.get((b, d), 0) <= -.01 * eq or day.get((b, d), 0) >= most: skip["day"] += 1; continue
        live = [z for z in live if z[0] > a]; room = .02 * eq - sum(z[1] for z in live); c = next((q for q in bots[b][p] if q["ok"][j] and q["risk"][j] * lot <= room), None)
        if c is None: skip["limit"] += 1; continue
        live.append((c["safe"][j], c["risk"][j] * lot)); busy[b, p] = c["end"][j]
        for q in c["legs"]:
            if q.on[j]: took.append((b, p, q.i[j], q.e[j], c["s"][j], q.ent[j], q.usd[j] * lot, q.r[j])); day[b, d] = day.get((b, d), 0) + 1; heapq.heappush(closing, (q.e[j], b, q.usd[j] * lot))
    return pd.DataFrame(took, columns=["bot", "part", "i", "e", "s", "ent", "usd", "r"]), skip


def table(g, t):
    out = {}; y = g.index[t.e.values].year; days = pd.bdate_range("2013-01-01", "2026-12-11")
    for a, b in PER: k = (y >= a) & (y <= b); z = t[k].sort_values("e", kind="stable"); c = np.r_[0, z.usd.cumsum()]; out[f"{a}-{b}"] = [int(k.sum()), int((z.r >= .25).sum()), int(((z.r > 0) & (z.r < .25)).sum()), int((z.r <= 0).sum()), round(float(z.usd.sum())), round(float((np.maximum.accumulate(c) - c).max())), round(float(k.sum() / ((days.year >= a) & (days.year <= b)).sum()), 2)]
    return out


def path(m, t, lot=1.0):
    """Equity minute by minute, open trades at their price of that minute, as one day's start, low and close."""
    c = m.close.values; n = len(c); real = np.zeros(n + 1); np.add.at(real, t.e.values, t.usd.values); real = real[:n].cumsum(); opn = np.zeros(n)
    for i, e, s, ent in zip(t.i.values, t.e.values, t.s.values, t.ent.values): opn[i:e] += s * (c[i:e] - ent) * lot
    q = pd.Series(real + opn, index=m.index); g = q.groupby(m.index.normalize()); return pd.DataFrame(dict(low=g.min(), close=g.last()))


def challenge(d, size, rule, months=12, one=False):
    """Started on every Monday since 2013: passed, broken by the day's limit, broken by the whole limit, or still running after a year."""
    goals, dl, ml, trail = rule; low, close = d.low.values, d.close.values; st = np.flatnonzero((d.index.weekday == 0) & (d.index >= "2013-01-01") & (d.index < d.index[-1] - pd.Timedelta(f"{31 * months}D"))); out = dict(passed=0, day_limit=0, whole_limit=0, running=0); took = []
    for s in ([1] if one else st):
        base = close[s - 1]; step = 0; top = 0.0; last = np.searchsorted(d.index, d.index[s] + pd.Timedelta(f"{30.4 * months:.0f}D")); prev = 0.0; res = "running"
        for k in range(s, min(last, len(d))):
            lo, cl = low[k] - base, close[k] - base
            if lo <= prev - dl * size: res = "day_limit"; break
            if lo <= (top if trail else 0) - ml * size: res = "whole_limit"; break
            prev = cl; top = max(top, cl)
            if cl >= goals[step] * size:
                step += 1
                if step == len(goals): res = "passed"; took.append(k - s + 1); break
                base = close[k]; prev = top = 0.0
        out[res] += 1
    if one: return took[0] if took else None                                                     # only the first day of d: how many days it took to pass
    n = len(st); return {k: round(v / n, 3) for k, v in out.items()} | dict(starts=n, trading_days_to_pass=int(np.median(took)) if took else None)


def main(fb, price, fx_dir, ext, macro, vol):
    global BD
    rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index()  # noqa: E731
    m = B.prices(price); tp = A.Test(m, rd(ext), rd(macro).ry); A.DAYS = tp.g.days; BD = m.index.values.astype("datetime64[D]").astype(int); F = tp.F
    formula = {n: [outcomes(tp, F[n], 1)] for n in A.CORE}; grid = {n: [outcomes(tp, F[n], k) for k in (5, 3, 1)] for n in A.CORE}; P = A.more_parts(tp, fb, fx_dir, vol); own = [n for n in P if n.startswith("Setup: ")]
    P |= {n: I.as_part(tp, t) for n, t in I.msnr_signals(tp).items()} | I.top_bots(tp); P = {n: f for n, f in P.items() if len(f) >= 20}; every = formula | {n: [outcomes(tp, f, 1)] for n, f in P.items()}; today = {n: every[n] for n in own}; say("PARTS in the everything version", len(every)); W = {}
    for name, bots in {"Formula alone": dict(formula=formula), "Grid alone (5 orders, 3 or 1 when they don't fit)": dict(grid=grid), "Everything alone": dict(everything=every), "The running bot's own setups alone, 0.01 lot": dict(today=today), "Formula and grid": dict(formula=formula, grid=grid), "All four together under one 2% limit": dict(formula=formula, grid=grid, everything=every, today=today)}.items():
        t, skip = account(bots); W[name] = t; say(f"DEMO VERSION {name} | orders, real wins, tiny wins, losers, dollars, worst drop, orders a day", table(m, t) | dict(skipped=skip)); last = m.index[t.e.values] >= pd.Timestamp("2026-06-01")
        if len(bots) > 1: say(f"EACH BOT in {name}", {b: table(m, z) for b, z in t.groupby("bot")})
        d = path(m, t); move = d.low - d.close.shift(); say(f"WORST DAYS {name}", dict(worst_day=round(float(move.min())), days_over_2_5pct_of_10000=int((move <= -250).sum()), over_4pct=int((move <= -400).sum()), over_5pct=int((move <= -500).sum()), since_june_2026=[int(last.sum()), round(float(t.usd[last].sum()))]))
    for lot in (1.0, 2.0, 3.0):
        for name, bots in {"Formula": dict(formula=formula), "Grid": dict(grid=grid), "Everything": dict(everything=every), "The running bot's own setups": dict(today=today)}.items():
            t, skip = account(bots, lot, 10000.0); d = path(m, t, lot); z = table(m, t)["2018-2024"]
            for firm, rule in FIRMS.items(): say(f"CHALLENGE $10,000 {firm} | {name} | {lot / 100:.2f} lot", challenge(d, 10000.0, rule) | dict(orders_2018_24=z[0], dollars_2018_24=z[4]))


if __name__ == "__main__":
    main(*sys.argv[1:])
