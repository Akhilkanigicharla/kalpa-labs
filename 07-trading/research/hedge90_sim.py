"""The two loops behind hedge90.py: one trade with its exits, and the reel's hedge as drawn. Research only: no server, no orders."""
from __future__ import annotations

import numpy as np

import gq_sim as Q


@Q.njit(cache=True)
def go(o, h, l, slip, a, s, risk, goal, trig, lock, back, spread):
    """In at the bar's open. Out only at the stop, the goal, or the stop once it has been moved up to `lock` and then `back` behind the best price.
    All in $ an ounce; goal or trig = inf switches that part off. Stop and goal in one minute: the stop counts. A minute's high moves the stop only for the next minute.
    -> result in risks (spread and slip in, fees not), exit bar, best result seen, kind (0 goal, 1 stop, 2 moved stop, 5 prices ended), bar where the stop first covered the entry"""
    m = len(a); last = len(o) - 1; r = np.empty(m); e = np.empty(m, np.int64); p = np.empty(m); kd = np.empty(m, np.int64); sf = np.empty(m, np.int64)
    for j in range(m):
        sd = s[j]; add = 0.0 if sd > 0 else spread; ent = o[a[j]] + (spread if sd > 0 else 0.0); st = ent - sd * risk[j]; first = st; best = 0.0; z = last; k = 5; px = o[last] + add; safe = -1
        for i in range(a[j], last + 1):
            oi = o[i] + add; adv = l[i] if sd > 0 else h[i] + spread; fav = h[i] if sd > 0 else l[i] + spread
            if sd * (adv - st) <= 0:
                px = (oi if sd * (oi - st) < 0 else st) - sd * slip[i]; z = i; k = 1 if st == first else 2; break
            g = sd * (fav - ent)
            if g >= goal[j]:
                px = oi if sd * (oi - ent) > goal[j] else ent + sd * goal[j]; z = i; k = 0; best = max(best, goal[j]); break
            if g > best:
                best = g
                if best >= trig[j]:
                    w = ent + sd * max(lock[j], best - back[j])
                    if sd * (w - st) > 0: st = w
                    if safe < 0: safe = i
        r[j] = sd * (px - ent) / risk[j]; e[j] = z; p[j] = best / risk[j]; kd[j] = k; sf[j] = z if safe < 0 else safe
    return r, e, p, kd, sf


@Q.njit(cache=True)
def reel(o, h, l, night, i0, i1, start, scale, lots, add, near, far, goal, cap, spread, extra, sl, ss, maxr):
    """The reel's basket, minute by minute from bar i0: pair at the open, winner closed `near` dollars up, `add` more on the losing side `far` dollars from its entry, the open legs closed at +goal.
    cap > 0: the whole basket closes when it stands `cap` dollars down. scale: the dollar distances are for gold at 3630 and follow the price when > 0. twin = the same net position
    held as a plain trade from the moment the winner closes. -> cash, twin cash, rounds, winning rounds, worst open loss, bar where the account was empty (-1 never), rounds' results"""
    cash = start; twin = start; n = wins = 0; worst = 0.0; res = np.zeros(maxr); i = i0
    while i < i1 - 1 and n < maxr:
        f = o[i] / 3630.0 if scale > 0 else 1.0; g1, g2 = near * f, far * f; G2 = goal * f; ask = o[i] + spread; bid = o[i]; c0 = cash; fee = 0.0; tw = 0.0
        j = i; side = 0
        while j < i1 - 1 and side == 0:
            if night[j] > 0: fee += night[j] * (sl + ss) * lots
            if h[j] - ask >= g1: side = -1                                          # the buy won, the sell stays
            elif bid - (l[j] + spread) >= g1: side = 1
            else: j += 1
        if side == 0: break
        cash += g1 * lots * 100 - extra * lots * 100; ent = bid if side < 0 else ask; now = ask + g1 if side < 0 else bid - g1                 # `now`: where the same net position could be opened instead (bid for a sell, ask for a buy)
        q1, q2, e2 = lots, 0.0, 0.0; tfee = 0.0; out = 0.0; done = False; k = j + 1
        while k < i1 - 1:
            if night[k] > 0: x = night[k] * (sl if side > 0 else ss) * (q1 + q2); fee += x; tfee += x
            bad = h[k] + spread if side < 0 else l[k]; good = l[k] + spread if side < 0 else h[k]
            if q2 == 0 and side * (bad - ent) <= -g2: q2 = add; e2 = ent - side * g2
            op = side * (bad - ent) * q1 * 100 + (side * (bad - e2) * q2 * 100 if q2 > 0 else 0.0)
            if op < worst: worst = op
            if cap > 0 and op <= -cap: out = -cap; done = True; break
            if cash + op - fee <= 0: return 0.0, twin, n, wins, worst, k, res[:n]
            up = side * (good - ent) * q1 * 100 + (side * (good - e2) * q2 * 100 if q2 > 0 else 0.0)
            if up >= G2 * lots / 0.02 * 1.0 and op > -1e17: out = G2 * lots / 0.02; done = True; break
            k += 1
        if not done: break
        c2 = extra * (q1 + q2) * 100; cash += out - fee - c2; twin += out + side * (ent - now) * q1 * 100 - tfee - c2; x = cash - c0; res[n] = x; n += 1; wins += x > 0; i = k + 1
    return cash, twin, n, wins, worst, -1, res[:n]
