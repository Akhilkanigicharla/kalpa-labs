"""A669: a grid that is really a grid at $9,777. Plan, written first: real-grid-2027-01-02.md.
Usage: real_grid.py FB_DIR M1_VOL.parquet FX_DIR OUTSIDE.csv MACRO.csv GVZ.csv OUT_DIR. Simulated, research only: no server, no orders."""
from __future__ import annotations

import sys
from pathlib import Path

import gold_brain as G
import numpy as np
import pandas as pd

A, V, CORE, say = G.A, G.V, G.CORE, G.say; EQ = 9777.0; WAYS = {"1 three close together": (3, 1, False), "2 one risk at a time": (5, 1, True), "3 on the way to the stop": (3, -1, False)}


@A.Q.njit(cache=False)
def chain(o, h, l, sp, slip, a, x, s, dist, stop, v, goal, N, late=False):
    """Way 2: the next order goes in where the one before is half its risk ahead (its stop is then at entry plus costs), each with the first distance as its stop, while the one before is still open."""
    m = len(a); ok = np.zeros(m, np.bool_); en = np.zeros(m); LI = np.zeros((m, N), np.int64); LE = np.zeros((m, N), np.int64); LG = np.zeros((m, N)); LR = np.zeros((m, N)); P = np.zeros((m, N)); sf = np.zeros(m, np.int64)
    for j in range(m):
        i = a[j]; sd = s[j]
        if i >= len(o) - 2: continue
        ent = o[i] + (sp[i] if sd > 0 else 0.0) + sd * slip; R = sd * (ent - (stop[j] if stop[j] == stop[j] else ent - sd * dist[j]))
        if R < 1.5: continue
        ok[j] = True; en[j] = ent; price = ent
        for k in range(N):
            g = goal[j] - sd * (price - ent) / R if goal[j] < 1e6 else goal[j]
            if g <= 0: break
            r, z, b, q = A.leg(o, h, l, sp, slip, i, x[j], sd, price, R, v, g, True, k > 0 and not late); LI[j, k], LE[j, k], LG[j, k], LR[j, k], P[j, k] = i, z, r * R, R, price; sf[j] = max(sf[j], q); lv = price + sd * .5 * R; t = i if k == 0 else i + 1; hit = -1
            while t < z:
                if sd * ((h[t] if sd > 0 else l[t] + sp[t]) - lv) >= 0: hit = t; break      # the price the order before is closed at: that is what moves its stop
                t += 1
            if hit < 0: break
            i = hit; op = o[hit] if sd > 0 else o[hit] + sp[hit]; price = (op if sd * (op - lv) > 0 else lv) + sd * (sp[hit] + slip)      # a jump past the level is paid in full
            if late:                                                                      # the bot is slow: in at the next minute's open, if the order before is still there
                i = hit + 1; price = o[i] + (sp[i] if sd > 0 else 0.0) + sd * slip
                if i >= z: break
    return ok, en, LI, LE, LG, LR, P, sf


def grids(tp, f, N, way, one, cap, late=False):
    """The signals of a part as grids, in the form of demo_versions.outcomes. risk: what may be lost at 0.01 each; cap: the grid's own ceiling in dollars."""
    if not one: return V.outcomes(tp, f, N, way) | dict(cap=cap)
    g = tp.g; f = f.sort_values("a", kind="stable").reset_index(drop=True); goal = f.goal.fillna(np.inf).values.astype(float) if "goal" in f else np.full(len(f), np.inf); assert "px" not in f or f.px.isna().all(); a = f.a.values.astype(np.int64); s = f.s.values
    ok, en, LI, LE, LG, LR, P, sf = chain(g.o, g.h, g.l, tp.sp, A.SLIP, a, f.x.values.astype(np.int64), s.astype(np.int64), f.dist.values.astype(float), f.stop.values.astype(float), A.STEPS, goal, N, late); sw = np.where(s > 0, A.Q.SWAP_LONG, A.Q.SWAP_SHORT) / 100; L = []
    for k in range(N): on = ok & (LR[:, k] > 0); fee = np.where(on, A.Q.nights(g.ns[LI[:, k]], g.ns[LE[:, k]]) * sw + A.EXTRA, 0.0); L.append(pd.DataFrame(dict(on=on, i=LI[:, k], e=LE[:, k], usd=LG[:, k] - fee, r=(LG[:, k] - fee) / np.where(on, LR[:, k], 1), ent=P[:, k])))
    return dict(ok=ok, a=a, s=s, risk=LR[:, 0], end=LE.max(1), safe=sf, legs=L, cap=cap)


old = G.dynamic


def dynamic(c, j, budget, size, last=True):
    """A grid with its own ceiling: budget times the brain, 0.01 each at least when the whole grid stays under the ceiling, never over it; 0 = no order at all."""
    if "cap" not in c: return old(c, j, budget, size, last)
    return min(max(1, int(budget * size / (c["risk"][j] + .2) + 1e-9)), int(c["cap"] / max(c["risk"][j], 1e-9) + 1e-9), 10)


def whole(t, parts):
    """Which signal each filled order belongs to, so that a grid can be added up."""
    key = {}
    for p, (ways, _, _) in parts.items():
        for w, c in enumerate(ways):
            for q in c["legs"]:
                for j in np.flatnonzero(q.on.values): key.setdefault((p, q.i.values[j], q.e.values[j], round(float(q.ent.values[j]), 4)), (j, len(c["legs"])))
    z = [key[p, i, e, round(float(x), 4)] for p, i, e, x in zip(t.part, t.i, t.e, t.ent)]; return t.assign(sig=[a for a, _ in z])


def main(fb, price, fx, ext, macro, gvz, out):
    G.dynamic = dynamic; V.PER = ((2013, 2021), (2018, 2024), (2022, 2024), (2025, 2026)); Path(out).mkdir(parents=True, exist_ok=True); g = G.main(fb, price, fx, ext, macro, gvz, out, Path(out) / "lot.mqh", "parts"); m, tp, D, one, yr = g["m"], g["tp"], g["days"], g["one"], g["year"]
    share = {n: EQ * .005 * np.array([g["W"].get(int(u), {}).get(n, 0) for u in yr[one[n]["a"]]]) * g["scale"][one[n]["a"]] for n in CORE}; F = {n: ([one[n]], share[n], g["brain"][n]) for n in CORE}; say("FORMULA alone, the demo's day rules", V.table(m, G.account({"formula": F}, EQ, 15, D, live_rules=True)[0]))
    # the grid as it is now: 5, then 3, then 1 order
    now = {n: ([V.outcomes(tp, tp.F[n], 5), V.outcomes(tp, tp.F[n], 3), one[n]], share[n], g["brain"][n]) for n in CORE}
    for tag, live in (("as in the earlier test", False), ("with the demo's day rules", True)):
        t, skip = G.account({"grid": now}, EQ, 15, D, live_rules=live); say(f"NOW | {tag} | orders, real wins, tiny wins, losers, dollars, worst drop, a day", V.table(m, t) | dict(skipped=skip))
    n_of = {n: np.array([next((len(c["legs"]) for c in now[n][0] if c["ok"][j] and old(c, j, share[n][j], g["brain"][n][j], c is now[n][0][-1]) and c["risk"][j] <= .02 * EQ), 0) for j in range(len(one[n]["a"]))]) for n in CORE}
    for y in range(2013, 2027): say("NOW, signals of the year that get 5, 3, 1 orders, or none; middle distance of the stop in dollars", {y: [int(sum(((n_of[n] == k) & one[n]["ok"] & (yr[one[n]["a"]] == y)).sum() for n in CORE)) for k in (5, 3, 1, 0)] + [round(float(np.median(np.concatenate([one[n]["risk"][one[n]["ok"] & (yr[one[n]["a"]] == y)] for n in CORE]))), 1)]})
    t, _ = G.account({"grid": now}, EQ, 15, D); t = whole(t, now); k = np.array([n_of[p][j] for p, j in zip(t.part, t.sig)])
    for q in (5, 3, 1): say(f"NOW | what the signals with {q} order(s) made", V.table(m, t[k == q]))
    S = {}
    for cap in (.01, .015):
        for name, (N, way, chained) in WAYS.items():
            P = {n: ([grids(tp, tp.F[n], N, way, chained, cap * EQ)], share[n], g["brain"][n]) for n in CORE}; key = f"{name}, ceiling {cap * 100:.1f}%"
            t, skip = G.account({"grid": P}, EQ, 15, D, live_rules=True); S[key] = V.table(m, t); t = whole(t, P); z = t.groupby([t.part, "sig"]).agg(usd=("usd", "sum"), n=("usd", "size"), i=("i", "min"), lot=("lot", "first")); z["y"] = yr[z.i.values]; w = z.usd.idxmin(); sig = {y: int(sum((one[n]["ok"] & (yr[one[n]["a"]] == y)).sum() for n in CORE)) for y in range(2013, 2027)}
            say(f"GRID | {key} | orders, real wins, tiny wins, losers, dollars, worst drop, a day", S[key] | dict(skipped=skip)); say(f"SHAPE | {key}", dict(worst_grid_dollars=round(float(z.usd.min()), 1), worst_grid=[w[0], str(m.index[z.i[w]])[:16]], ceiling=round(cap * EQ, 1), grids_won_lost=[int((z.usd > 0).sum()), int((z.usd <= 0).sum())], filled={int(a): int(b) for a, b in z.n.value_counts().sort_index().items()}, lots={int(a): int(b) for a, b in z.lot.value_counts().sort_index().items()})); say(f"YEARS | {key} | signals, grids placed, with 2 or more orders filled, dollars", {y: [sig[y], int((z.y == y).sum()), int(((z.y == y) & (z.n >= 2)).sum()), round(float(z.usd[z.y == y].sum()))] for y in range(2013, 2027)}); say(f"PARTS | {key} | grids in 2026, dollars in 2026", {n: [int((z.loc[[n]].y == 2026).sum()), round(float(z.loc[[n]].usd[z.loc[[n]].y == 2026].sum()))] if n in z.index.get_level_values(0) else [0, 0] for n in CORE})
            b, sk = G.account({"formula": F, "grid": P}, EQ, 15, D, live_rules=True); mv = (lambda d: d.low - d.close.shift())(G.path(m, b)); say(f"BOTH | formula and {key} under one 2% limit | orders, real wins, tiny wins, losers, dollars, worst drop, a day", V.table(m, b) | dict(skipped=sk, worst_day=round(float(mv.min())))); say(f"BOTH, each | {key}", {x: V.table(m, q) for x, q in b.groupby("bot")})
            C = {n: ([dict(c, legs=[q.assign(usd=q.usd - .2 * q.on) for q in c["legs"]]) for c in ways], b0, s0) for n, (ways, b0, s0) in P.items()}; say(f"COSTS | {key} | $0.20 an ounce more", V.table(m, G.account({"grid": C}, EQ, 15, D, live_rules=True)[0]))
    for late, extra in ((True, 0.0), (True, .2)):                                         # the attack on way 2: a bot that is a minute late
        P = {n: ([grids(tp, tp.F[n], 5, 1, True, .01 * EQ, late)], share[n], g["brain"][n]) for n in CORE}; P = {n: ([dict(c, legs=[q.assign(usd=q.usd - extra * q.on) for q in c["legs"]]) for c in w], b0, s0) for n, (w, b0, s0) in P.items()}; t, _ = G.account({"grid": P}, EQ, 15, D, live_rules=True); say(f"LATE | 2 one risk at a time, ceiling 1.0%, each next order a minute late, ${extra:.2f} an ounce more", V.table(m, t))
    t, _ = G.account({"grid": {n: ([grids(tp, tp.F[n], 5, 1, True, .01 * EQ)], share[n], g["brain"][n]) for n in CORE}}, EQ, 15, D, live_rules=True); u = t.sort_values("usd", ascending=False); say("LATE | the same without its best 1% of orders", V.table(m, t.drop(u.index[:len(t) // 100]))); say("LATE | the same, one order a signal (the formula with the grid's ceiling)", V.table(m, G.account({"grid": {n: ([grids(tp, tp.F[n], 1, 1, True, .01 * EQ)], share[n], g["brain"][n]) for n in CORE}}, EQ, 15, D, live_rules=True)[0]))
    s = {k: round(v["2013-2021"][4] / max(v["2013-2021"][5], 1), 2) for k, v in S.items()}; say("PROFIT FOR EACH DOLLAR OF WORST DROP, 2013 to 2021", s); say("PICK", max(s, key=s.get))


if __name__ == "__main__": main(*sys.argv[1:])
