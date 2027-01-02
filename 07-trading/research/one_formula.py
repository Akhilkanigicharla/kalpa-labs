"""A642: one gold formula made of several small ones, against each part alone, today's bot and random mixes. Plan and marks written first:
research/one-formula-2026-12-31.md. Also the check of Antigravity's numbers, with its own rules.
  python3 research/one_formula.py M1_VOL.parquet OUTSIDE.csv FX_DIR FB_DIR OUT.json
Research only: no server, no orders. Simulated, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE / "validation")]
import fb_run as B  # noqa: E402
import fb_runners as X  # noqa: E402
import gq_inputs as G  # noqa: E402
import gq_sim as Q  # noqa: E402
import hedge90 as H  # noqa: E402
from learn.luckbar import luck_bar  # noqa: E402

T = pd.Timedelta; CHOOSE, CHECK, LAST = (2013, 2017), (2018, 2024), (2025, 2026); TRIES = 124; PARTS = ["H4 breakout", "Daily range", "Quiet Asia", "Five-day break", "Long trend", "Time of day"]
STEPS = np.array(Q.EXITS["A"], float); STEPS[1] = STEPS[1] if __import__("os").environ.get("KALPA_FIRST_STEP") == "old" else 0.0      # A669: the bots lock entry plus $0.50 at the first step, as he said; these tests locked 5% of the risk where that was more
PLAIN = np.array(Q.EXITS["O"], float); say = H.say


@Q.njit(cache=True)
def walk(o, h, l, slip, a, x, s, dist, goal, v, spread, xprofit, one):
    """Trades in time order. x: bar whose open closes the trade, also in loss (-1 never); xprofit: bars from here on close at the first of `opens` in profit (handled by the caller through x).
    dist: first stop in $; goal in risks (inf off); v: steps (NaN off). one: no new trade while one is open. Stop first when both fall in a minute. -> taken, r, exit bar, peak, bar the stop covers the entry"""
    m = len(a); n = len(o); r = np.zeros(m); e = np.zeros(m, np.int64); p = np.zeros(m); sf = np.zeros(m, np.int64); ok = np.zeros(m, np.bool_); free = -1
    for j in range(m):
        if one and a[j] <= free: continue
        sd = s[j]; add = 0.0 if sd > 0 else spread; ent = o[a[j]] + (spread if sd > 0 else 0.0); R = dist[j]; cur = ent - sd * R; best = 0.0; z = n - 1; px = o[n - 1] + add; safe = -1; g = ent + sd * goal[j] * R; end = x[j] if x[j] > a[j] else n - 1
        for i in range(a[j], end + 1):
            oi = o[i] + add
            if i == end and x[j] > a[j]:
                px = oi - sd * slip[i]; z = i; break
            if xprofit[i] and i > a[j] and sd * (oi - ent) > 0 and goal[j] < 0:
                px = oi - sd * slip[i]; z = i; break
            adv = l[i] if sd > 0 else h[i] + spread; fav = h[i] if sd > 0 else l[i] + spread
            if sd * (adv - cur) <= 0:
                px = (oi if sd * (oi - cur) < 0 else cur) - sd * slip[i]; z = i; break
            if goal[j] > 0 and sd * (fav - g) >= 0:
                px = oi if sd * (oi - g) > 0 else g; z = i; best = max(best, goal[j]); break
            q = sd * (fav - ent) / R
            if q > best:
                best = q; w = -1e9
                for k in range(3):
                    if v[2 * k] == v[2 * k] and best >= v[2 * k]: w = max(w, max(v[2 * k + 1], (2 * spread + .1) / R) if k == 0 else v[2 * k + 1])       # the first step locks the entry plus costs ($0.50), as in all_asks.leg and the bots
                if v[6] == v[6] and best >= v[6]: w = max(w, v[7] * best)
                if w > -1e8 and sd * (ent + sd * w * R - cur) > 0:
                    cur = ent + sd * w * R
                    if safe < 0: safe = i
        ok[j] = True; r[j] = sd * (px - ent) / R; e[j] = z; p[j] = best; sf[j] = z if safe < 0 else safe; free = z
    return ok, r, e, p, sf


def bars(m, rule):
    b = m.resample(rule).agg(dict(open="first", high="max", low="min", close="last")).dropna(); pc = b.close.shift(); tr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1); b["atr20"] = tr.rolling(20).mean(); b["end"] = b.index + T(rule); return b


class Book:
    def __init__(self, m):
        self.tp = tp = H.Tape(m); self.m = m; self.o, self.h, self.l, self.slip, self.ns = tp.o, tp.h, tp.l, tp.slip, tp.ns; self.last = len(self.o) - 1; self.B = {k: bars(m, k) for k in ("4h", "1h", "15min", "5min", "1D")}
        self.at0 = lambda w: np.searchsorted(self.ns, np.asarray(w).astype("datetime64[ns]")); d = self.B["1D"]; self.dopen = self.at0(d.index.values); self.isopen = np.zeros(len(self.o), bool); self.isopen[self.dopen] = True

    def don(self, k):
        b = self.B[k]; up = (b.close > b.high.rolling(20).max().shift()).values; dn = (b.close < b.low.rolling(20).min().shift()).values; xl = (b.close < b.low.rolling(10).min().shift()).values; xs = (b.close > b.high.rolling(10).max().shift()).values; end = self.at0(b.end.values)
        return b, up, dn, end, end[xl], end[xs]

    @staticmethod
    def nxt(ex, a):
        k = np.searchsorted(ex, a, "right"); return np.where(k < len(ex), ex[np.minimum(k, len(ex) - 1)], -1)

    def frame(self, a, s, dist, x, goal=np.inf, name=""):
        f = pd.DataFrame(dict(a=np.asarray(a, np.int64), s=np.asarray(s, np.int64), dist=np.asarray(dist, float), x=np.minimum(np.asarray(x, np.int64), self.last))); f["goal"] = goal; f["name"] = name; f = f[(f.a < self.last - 1) & (f.dist >= 1.5)]; return f.sort_values("a", kind="stable").reset_index(drop=True)

    def h4(self, k="4h", with_trend=False):
        b, up, dn, end, xl, xs = self.don(k); i, j = np.flatnonzero(up), np.flatnonzero(dn); a = np.r_[end[i], end[j]]; s = np.r_[np.ones(len(i)), -np.ones(len(j))]; at = np.r_[b.atr20.values[i], b.atr20.values[j]]; ok = np.isfinite(at)
        if with_trend: ok &= self.trend(a) == s
        return self.frame(a[ok], s[ok], 2 * at[ok], np.where(s > 0, self.nxt(xl, a), self.nxt(xs, a))[ok])

    def trend(self, a):
        """State of the H4 trend at each minute: +1, -1 or 0, and where it ends."""
        if not hasattr(self, "_tr"):
            b, up, dn, end, xl, xs = self.don("4h"); q = np.zeros(len(b)); c = 0; el, es = np.isin(end, xl), np.isin(end, xs)
            for i in range(len(b)):
                if up[i]: c = 1
                elif dn[i]: c = -1
                elif (c == 1 and el[i]) or (c == -1 and es[i]): c = 0
                q[i] = c
            self._tr = (end, q)
        end, q = self._tr; k = np.searchsorted(end, a, "right") - 1; return np.where(k >= 0, q[np.maximum(k, 0)], 0)

    def pull(self, k):
        b = self.B[k]; mid, sd = b.close.rolling(20).mean(), b.close.rolling(20).std(ddof=0); a = self.at0(b.end.values); tr = self.trend(a); end, q = (self.trend(np.array([0])), self._tr)[1]; lo, hi = (b.close < mid - 2 * sd).values & (tr == 1), (b.close > mid + 2 * sd).values & (tr == -1); i = np.flatnonzero(lo | hi)
        off = {1: end[q != 1], -1: end[q != -1]}; s = np.where(lo[i], 1, -1); return self.frame(a[i], s, 2 * b.atr20.values[i], np.where(s > 0, self.nxt(off[1], a[i]), self.nxt(off[-1], a[i])))

    def daily(self):
        d = self.B["1D"]; rg = (d.high - d.low).shift().values; op = d.open.values; day = np.searchsorted(self.dopen, np.arange(len(self.o)), "right") - 1; U, L = (op + .5 * rg)[day], (op - .5 * rg)[day]; up, dn = self.h >= U, self.l <= L; k = np.flatnonzero(up | dn); dk = day[k]; k = k[np.r_[True, dk[1:] != dk[:-1]]]; k = k[~(up[k] & dn[k])]; dk = day[k]
        x = np.where(dk + 7 < len(self.dopen), self.dopen[np.minimum(dk + 7, len(self.dopen) - 1)], -1); return self.frame(k + 1, np.where(up[k], 1, -1), .5 * rg[dk], x, -1.0)         # goal -1: out at the first later day's open in profit

    def quiet(self, box=.45, sma=20, h0=8, h1=16):
        d = self.B["1D"]; rg = (d.high - d.low).shift(); tr = np.sign(d.close - d.close.rolling(sma).mean()).shift(); m5 = self.B["5min"]; hr = m5.index.hour; day = m5.index.normalize(); w = m5[hr < h0]; g = w.groupby(w.index.normalize()); hi, lo = g.high.max(), g.low.min(); z = m5[(hr >= h0) & (hr < h1)]; dz = z.index.normalize(); H_, L_ = hi.reindex(dz).values, lo.reindex(dz).values; t = tr.reindex(dz).values
        ok = (H_ - L_) <= box * rg.reindex(dz).values; sig = np.where(ok & (z.close.values > H_) & (t > 0), 1, np.where(ok & (z.close.values < L_) & (t < 0), -1, 0)); k = np.flatnonzero(sig); k = k[~pd.Series(dz[k]).duplicated().values]; a = self.at0(z.end.values[k]); s = sig[k]; a = np.minimum(a, self.last); ent = self.o[a] + np.where(s > 0, Q.SPREAD, 0)
        return self.frame(a, s, np.where(s > 0, ent - L_[k], H_[k] - ent), self.at0((dz[k] + T(hours=22)).values))

    def five(self):
        d = self.B["1D"]; day = np.searchsorted(self.dopen, np.arange(len(self.o)), "right") - 1; U, L = d.high.rolling(5).max().shift().values[day], d.low.rolling(5).min().shift().values[day]; atr = self.tp.day.atr.reindex(d.index).values[day]; F = []
        for hit, s in ((self.h > U, 1), (self.l < L, -1)):
            k = np.flatnonzero(hit); k = k[np.r_[True, day[k][1:] != day[k][:-1]]]; k = k[np.isfinite(atr[k])]; F.append(self.frame(k + 1, np.full(len(k), s), 1.5 * atr[k], np.full(len(k), -1), 2.0))
        return pd.concat(F).sort_values("a", kind="stable").reset_index(drop=True)

    def long(self):
        d = self.B["1D"]; c = d.close; v = np.sign(np.sign(c - c.shift(21)) + np.sign(c - c.shift(63)) + np.sign(c - c.shift(252))).shift(); atr = self.tp.day.atr.reindex(d.index).values; a = self.at0((d.index + T(hours=2)).values); F = []
        for s in (1, -1):
            i = np.flatnonzero((v.values == s) & np.isfinite(atr)); off = a[(v.values != s)]; F.append(self.frame(a[i], np.full(len(i), s), 3 * atr[i], self.nxt(off, a[i])))
        return pd.concat(F).sort_values("a", kind="stable").reset_index(drop=True)

    def hours(self):
        d = self.B["1D"]; atr = self.tp.day.atr.reindex(d.index).values; F = {}
        for h0 in range(0, 24, 3):
            w = (d.index + T(hours=h0 + (1 if h0 == 0 else 0))).values; a, x = self.at0(w), self.at0((d.index + T(hours=h0 + 3) - T(minutes=2 if h0 == 21 else 0)).values); ok = np.isfinite(atr) & (x - a > 60) & (a < self.last) & ((self.ns[np.minimum(a, self.last)] - w) < np.timedelta64(10, "m"))
            for s in (1, -1): F[(h0, s)] = self.frame(a[ok], np.full(int(ok.sum()), s), atr[ok], x[ok])
        return F

    def play(self, f, v, spread=Q.SPREAD, slip=True, double=True, fees=True, later=0, more=0.0, one=True, flip=None, slip_x=1.0):
        a = np.minimum(f.a.values + later, self.last - 1); s = f.s.values if flip is None else f.s.values * flip; ok, r, e, p, sf = walk(self.o, self.h, self.l, self.slip * slip_x if slip else np.zeros(len(self.o)), a, f.x.values, s, f.dist.values, f.goal.values.astype(float), v, spread, self.isopen, one)
        q = f[ok].copy(); q["side"] = s[ok]; q["t_in"] = self.ns[a[ok]]; q["end"] = self.ns[e[ok]]; q["r"] = r[ok]; q["peak"] = p[ok]; q["safe"] = self.ns[sf[ok]]; q["risk_px"] = q.dist; q["r"] = q.r - more / q.risk_px
        q["net"] = Q.net_r(q.r.values, q.risk_px.values, q.side.values, q.t_in.values, q.end.values, double) if fees else q.r; return q.reset_index(drop=True)


def row(q, y0, y1):
    """The columns Antigravity used, in units of the first stop."""
    y = pd.DatetimeIndex(q.t_in).year; u = q.sort_values("end")[((y >= y0) & (y <= y1))[q.sort_values("end").index]].net.values if len(q) else np.array([]); n = len(u)
    if n < 2: return dict(n=n)
    c = np.r_[0, u.cumsum()]; run = most = 0
    for z in u: run = run + 1 if z <= 0 else 0; most = max(most, run)
    top = np.sort(u)[::-1][:max(1, int(np.ceil(n / 100)))].sum(); return dict(n=n, win=round(100 * float((u > 0).mean()), 2), real=round(100 * float((u >= .25).mean()), 2), avg_win=round(float(u[u > 0].mean()), 2), avg_loss=round(float(u[u <= 0].mean()), 2), sum_r=round(float(u.sum()), 2), drop_r=round(float((np.maximum.accumulate(c) - c).max()), 2), losing_run=most, best_1pct=round(float(100 * top / u.sum()), 1) if u.sum() > 0 else None, t=round(float(u.mean() / u.std() * np.sqrt(n)), 2))


def google(b, res):
    """Antigravity's five setups and its own idea: no night fees, no slippage, its two spreads. B runs on A's entries, as its table shows (same number of trades)."""
    S = {"S1 H4 breakout": b.h4(), "S2 H1 breakout": b.h4("1h", True), "S3 M15 pullback": b.pull("15min"), "S4 M5 pullback": b.pull("5min"), "S5 daily range": b.daily(), "V3 quiet Asia": b.quiet()}; V = STEPS.copy(); V[1] = .05
    for sp in (.2, .4):
        A = {}; Z = {}
        for k, f in S.items():
            A[k] = b.play(f, PLAIN, sp, False, False, False); g = A[k][["a", "s", "dist", "x", "goal", "name"]]; Z[k] = b.play(g, V, sp, False, False, False, one=False)
        for ex, D in (("A plain", A), ("B his steps", Z)):
            five = pd.concat([D[k] for k in list(S)[:5]]).sort_values("t_in", kind="stable").reset_index(drop=True)
            for nm, q in [("ALL FIVE", five), *D.items()]:
                v = {f"{y0}-{y1}": row(q, y0, y1) for y0, y1 in ((2010, 2017), CHECK, LAST, (2010, 2026))}; say(f"GOOGLE {nm} | {ex} | spread {sp}", v); res.setdefault("google", {})[f"{nm} | {ex} | {sp}"] = v


def sleeves(b, v, **k):
    """All six parts under one exit. Time of day: each year only the windows whose earlier years had t >= 2 after double costs."""
    F = {"H4 breakout": b.h4(), "Daily range": b.daily(), "Quiet Asia": b.quiet(), "Five-day break": b.five(), "Long trend": b.long()}; P = {n: b.play(f, v, **k) for n, f in F.items()}; L = []; used = {}
    for w, f in b.hours().items():
        q0 = b.play(f, v); y0 = pd.DatetimeIndex(q0.t_in).year.values; q = b.play(f, v, **k) if k else q0; y = pd.DatetimeIndex(q.t_in).year.values
        for yy in range(2013, 2027):
            u = q0.net.values[y0 < yy]
            if len(u) > 200 and u.mean() / u.std() * np.sqrt(len(u)) >= 2: L.append(q[y == yy]); used.setdefault(yy, []).append(f"{w[0]:02d}:00 {'buy' if w[1] > 0 else 'sell'}")
    P["Time of day"] = pd.concat(L).sort_values("t_in", kind="stable").reset_index(drop=True) if L else P["H4 breakout"].iloc[:0].copy(); t = pd.concat([q.assign(name=n) for n, q in P.items()]).sort_values(["t_in", "name"], kind="stable").reset_index(drop=True); t["year"] = pd.DatetimeIndex(t.t_in).year; return t, used


def weekly(t):
    return t.pivot_table(index=pd.DatetimeIndex(t.end).to_period("W"), columns="name", values="net", aggfunc="sum").reindex(columns=PARTS).fillna(0.0)


def sizes(t, how):
    """Risk of each part in each year, from trades closed before that year. The average over the parts in use is 2 (0.5% of the account a trade)."""
    W = weekly(t); out = {}
    for y in range(2013, 2027):
        w = W[W.index.year < y]; n = (w != 0).sum().values; use = n >= 25
        if how == "same" or use.sum() < 2: z = np.ones(len(PARTS))
        else:
            c = np.cov(w.values.T) + 1e-9 * np.eye(len(PARTS)); d = np.diag(np.diag(c)); c = .5 * c + .5 * d; i = np.flatnonzero(use); mu = np.ones(len(i))
            if how == "past": x = w.values[:, i].mean(axis=0); mu = np.maximum(.5 * x + .5 * x.mean(), 0) * (x > 0); mu = mu if mu.sum() > 0 else np.ones(len(i))
            else: mu = np.sqrt(np.diag(c))[i]                                    # equal reward for equal risk
            q = np.maximum(np.linalg.solve(c[np.ix_(i, i)], mu), 0); z = np.zeros(len(PARTS)); z[i] = q / max(q.max(), 1e-12); z[~use] = z[i].mean() if len(i) else 1
        k = z > 0; out[y] = dict(zip(PARTS, np.minimum(z * 2 / z[k].mean(), 4.0)))
    return out


def inputs(b, t, ext, eu, cot):
    ti = pd.DatetimeIndex(t.t_in); f = H.outside(b.m, b.tp.day, ti, t.side.values, eu, ext, cot); f["hour"] = ti.hour; f["wday"] = ti.weekday; f["part"] = t.name.map({n: i for i, n in enumerate(PARTS)}).values; f["side"] = t.side.values; f["stop"] = t.risk_px.values / b.tp.day.atr.reindex(ti.normalize(), method="ffill").values; e = np.zeros(len(t))
    for n in PARTS:
        w = np.flatnonzero((t.name == n).values); en, nt, st = t.end.values[w], t.net.values[w], t.t_in.values[w]; o = np.argsort(en)
        for j in range(len(w)): k = np.searchsorted(en[o], st[j], "left"); e[w[j]] = nt[o][max(0, k - 10):k].mean() if k else 0
    f["last10"] = e; return f


def skip(t, F):
    """False for the third of trades the brain expects least from. The cut-off is the lower third of its own past scores."""
    import lightgbm as lgb
    p = np.full(len(t), np.nan); keep = np.ones(len(t), bool); y = t.year.values; end = t.end.values.astype("datetime64[ns]")
    for yy in range(2012, 2027):
        tr = end < np.datetime64(f"{yy}-01-01") - np.timedelta64(10, "D"); te = y == yy
        if tr.sum() < 400 or not te.any(): continue
        p[te] = lgb.LGBMRegressor(n_estimators=120, learning_rate=.03, num_leaves=7, min_child_samples=60, colsample_bytree=.5, subsample=.7, subsample_freq=1, reg_lambda=10, random_state=0, verbose=-1).fit(F.values[tr], np.clip(t.net.values[tr], -1.5, 4)).predict(F.values[te]); ref = p[np.isfinite(p) & (y < yy)]
        if len(ref) >= 150: keep[te] = p[te] >= np.quantile(ref, 1 / 3)
    k = np.isfinite(p); say("SKIP brain, rank correlation with the result", {f"{a}-{c}": round(float(pd.Series(p[k & (y >= a) & (y <= c)]).corr(pd.Series(t.net.values[k & (y >= a) & (y <= c)]), method="spearman")), 3) for a, c in (CHOOSE, CHECK)}); return keep


def money(t, w, eq=10000.0, double=True):
    """The bot's own account rules. w: risk of each trade in quarters of a percent."""
    old = (Q.EQ, Q.OPEN_CAP, Q.DAY_STOP); Q.EQ, Q.OPEN_CAP, Q.DAY_STOP = eq, eq * .02, eq * .01; k = np.flatnonzero(w > 0); q = t.iloc[k].reset_index(drop=True).assign(w=w[k]); acc = Q.account(q, q.r.values, q.end.values, q.safe.values, np.ones(len(q)), True, double); acc["risk_px"] = q.risk_px.values; Q.EQ, Q.OPEN_CAP, Q.DAY_STOP = old; return acc, q.peak.values


def weights(t, sz):
    return np.array([sz.get(y, {}).get(n, 0.0) for y, n in zip(t.year.values, t.name.values)])


KEEP = ("trades", "real_win_rate", "tiny_wins", "losers", "profit", "worst_drop", "pf", "good_years", "t")


def ratio(v): return round(v["profit"] / max(abs(v["worst_drop"]), 1), 2) if v["trades"] else 0.0


def main(price, ext_csv, fxd, fb, out):
    m = B.prices(price); b = Book(m); res = {}; google(b, res); ext = pd.read_csv(ext_csv, parse_dates=["date"]).set_index("date").sort_index(); eu = B.fx(fxd, "EURUSD"); cot = G.cot_frame(B.V / "cot-gold-managed-money-2006-2026.csv"); lt = luck_bar(TRIES, 7)["best_t_by_luck"]; say("LUCK line for 124 tries", str(lt)); D = {}; best = None; rows = {}
    for ex, v in (("plain", PLAIN), ("his steps", STEPS)):
        t, used = sleeves(b, v); say(f"WINDOWS used | {ex}", used); keep = {"no skip": np.ones(len(t), bool), "brain skips a third": skip(t, inputs(b, t, ext, eu, cot))}; W = weekly(t); y = W.index.year; say(f"TOGETHER? weekly correlation 2010-2017 | {ex}", W[(y >= 2010) & (y <= 2017)].corr().round(2).to_dict())
        for n in PARTS:
            q = t[t.name == n].reset_index(drop=True); acc = money(q, np.full(len(q), 2.0)); a = {f"{y0}-{y1}": X.report(*acc, y0, y1) for y0, y1 in (CHOOSE, CHECK)}; say(f"PART {n} | {ex}", {k: {c: z[c] for c in KEEP if c in z} | {"r": row(q, *map(int, k.split("-")))} for k, z in a.items()}); rows[("part", n, ex)] = a["2018-2024"]
        for how in ("same", "risk", "past"):
            sz = sizes(t, how)
            for sk, kp in keep.items():
                w = weights(t, sz) * kp; z = X.report(*money(t, w), *CHOOSE); D[(how, sk, ex)] = (t, w, sz); say(f"CHOOSE mix | {how} | {sk} | {ex}", {c: z.get(c, 0) for c in KEEP})
                if z["trades"] >= 100 and z["profit"] > 0 and (best is None or z["t"] > best[0]): best = (z["t"], how, sk, ex)
    if best is None: best = (0, "risk", "no skip", "plain"); say("CHOSEN mix", "none earned in the choosing years; the plain risk mix is shown and counts as failed")
    _, how, sk, ex = best; t, w, sz = D[(how, sk, ex)]; say("CHOSEN mix", dict(sizes=how, skip=sk, exits=ex, t=best[0], sizes_2018=sz[2018], sizes_2024=sz[2024])); c = X.report(*money(t, w), *CHECK); say("CHECK mix | 2018-2024 double", c); say("CHECK mix | 2018-2024 normal", {k: v for k, v in X.report(*money(t, w, double=False), *CHECK).items() if k in KEEP})
    for (h2, s2, e2), (t2, w2, _) in D.items(): z = X.report(*money(t2, w2), *CHECK); say(f"OTHERS after the choice | {h2} | {s2} | {e2} | 2018-2024", {k: z.get(k, 0) for k in KEEP}); res.setdefault("others", {})[f"{h2} | {s2} | {e2}"] = z
    # must beat: random days, random sizes, each part, today's bot
    v = PLAIN if ex == "plain" else STEPS; k = np.flatnonzero((w > 0) & (t.year.values >= CHECK[0]) & (t.year.values <= CHECK[1])); q = t.iloc[k]; days = pd.DatetimeIndex(m.index.normalize().unique()); days = days[days.weekday < 5]; dy = days.year.values; ti = pd.DatetimeIndex(q.t_in); mi = (ti - ti.normalize()).values; rng = np.random.default_rng(11); hit = mix = 0; hold = np.where(q.x.values > 0, np.maximum(q.x.values - q.a.values, 1), -1)
    for _ in range(100):
        a = b.tp.at(np.array([rng.choice(days.values[dy == y]) for y in q.year.values]).astype("datetime64[ns]") + mi); f = pd.DataFrame(dict(a=a, s=q.side.values, dist=q.dist.values, x=np.where(hold > 0, np.minimum(a + hold, b.last), -1), goal=q.goal.values, name=q.name.values, w0=w[k])).sort_values("a", kind="stable").reset_index(drop=True); z = b.play(f, v, one=False); hit += X.report(*money(z, z.w0.values), *CHECK)["profit"] < c["profit"]
        rz = {y: dict(zip(PARTS, x * 2 / x.mean())) for y in range(2013, 2027) for x in [rng.dirichlet(np.ones(len(PARTS)))]}; mix += ratio(X.report(*money(t, weights(t, rz)), *CHECK)) < ratio(c)
    try:
        g, _, _ = B.load(fb); g = g[g.t_in.values.astype("datetime64[ns]") <= b.ns[-1]].reset_index(drop=True); a = b.tp.at(g.t_in.values); x = np.minimum(b.at0(g.t_out.values), b.last); r, e, pk, _, sf = Q.manage_all(b.o, b.h, b.l, b.slip, np.zeros(len(b.o), bool), a, x, g.side.values.astype(np.int64), g.entry.values, g.stop.values, STEPS, Q.SPREAD, Q.BUF, False); acc = Q.account(g, r, b.ns[e], b.ns[sf], np.ones(len(g)), True, True); acc["risk_px"] = g.risk_px.values; bot = X.report(acc, pk, *CHECK)
    except FileNotFoundError: bot = dict(trades=0, profit=0, worst_drop=0)
    say("TODAY'S BOT list, normal lots, his steps | 2018-2024", {k: bot.get(k) for k in KEEP}); parts = {f"{n} | {e}": ratio(z) for (_, n, e), z in rows.items()}; say("PROFIT FOR EACH DOLLAR OF WORST DROP, 2018-2024", dict(mix=ratio(c), bot=ratio(bot), **parts))
    why = [x for bad, x in ((c["trades"] < 100, "too few trades"), (c["profit"] <= 0, "loses after costs"), ((c["pf"] or 0) < 1.10, "wins too small for its losses"), (c["good_years"] < 5, "too many losing years"), (abs(c["worst_drop"]) >= 1500, "drop too deep"), (hit < 95, f"beats only {hit} of 100 copies on random days"), (c["t"] < lt, f"could be luck (t {c['t']}, needs {lt})"), (ratio(c) <= max(parts.values()), "one part alone does better"), (ratio(c) <= ratio(bot), "today's bot does better"), (mix < 95, f"beats only {mix} of 100 random mixes")) if bad]
    say(f"VERDICT one formula: random days {hit} of 100, random mixes {mix} of 100;", "PASSED" if not why else "failed: " + "; ".join(why)); res["verdict"] = dict(chosen=best, check=c, why=why, random_days=hit, random_mixes=mix)
    # the harder test, for the chosen mix whatever the verdict
    for nm, kw in (("one minute later", dict(later=1)), ("$0.30 more a trade", dict(more=.3)), ("double slippage", dict(slip_x=2.0))): t2, _ = sleeves(b, v, **kw); z = X.report(*money(t2, weights(t2, sz)), *CHECK); say(f"HARDER {nm}, no skip | 2018-2024", {k: z.get(k) for k in KEEP})
    fl = []
    for s in range(20): z = b.play(q.drop(columns=["side"]).assign(s=q.side.values, w0=w[k]).reset_index(drop=True), v, one=False, flip=np.random.default_rng(s).choice([-1, 1], len(q))); fl.append(X.report(*money(z, z.w0.values), *CHECK)["profit"])
    say("HARDER shuffled direction, 20 times", dict(average=round(float(np.mean(fl))), best=max(fl), real=c["profit"]))
    for eq in (10000.0, 5000.0, 2000.0): z = X.report(*money(t, w, eq), *CHECK); say(f"ACCOUNT ${eq:,.0f} | 2018-2024", {c_: z.get(c_) for c_ in (*KEEP, "skipped")})
    for kw in [dict(box=x) for x in (.35, .4, .45, .5, .55)] + [dict(sma=x) for x in (10, 30, 50)] + [dict(h0=7), dict(h0=9), dict(h1=14), dict(h1=18)]: q2 = b.play(b.quiet(**kw), PLAIN); say(f"NEIGHBOUR quiet Asia {kw}, all costs", {f"{y0}-{y1}": {c_: row(q2, y0, y1).get(c_) for c_ in ("n", "win", "sum_r", "drop_r", "t")} for y0, y1 in ((2010, 2017), CHECK, LAST)})
    for n, f in (("H4 breakout", b.h4()), ("Quiet Asia", b.quiet())):
        for ex2, v2 in (("plain", PLAIN), ("his steps", STEPS)): q2 = b.play(f, v2); say(f"ALONE {n} | {ex2} | all costs", {f"{y0}-{y1}": row(q2, y0, y1) for y0, y1 in ((2010, 2017), CHECK, LAST)}); yy = pd.DatetimeIndex(q2.t_in).year; say(f"YEARS {n} | {ex2}", q2.net.groupby(yy).sum().round(1).to_dict())
    if not why: say("LAST mix | 2025-2026 double, seen before", X.report(*money(t, w), *LAST))
    Path(out).write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main(*sys.argv[1:])
