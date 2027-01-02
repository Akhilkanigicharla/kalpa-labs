"""A642, part 2: Antigravity's formula GOLD_3S_RP_VT rebuilt from its written rules alone, with its costs and with ours, and the questions we wrote
down before the run (research/one-formula-2026-12-31.md). Usage: python3 research/gold3s.py M1_VOL.parquet OUTSIDE.csv MACRO.csv OUT.json, or: four M1_VOL.parquet OUTSIDE.csv MACRO.csv
Research only: no server, no orders. Simulated, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE / "validation")]
import fb_core as C  # noqa: E402
import fb_run as B  # noqa: E402
import fb_runners as X  # noqa: E402
import gq_sim as Q  # noqa: E402
import hedge90 as H  # noqa: E402
import one_formula as O  # noqa: E402
from learn.luckbar import luck_bar  # noqa: E402

T = pd.Timedelta; say = H.say; NAMES = ["ASIA", "H4", "MS"]; NONE = O.PLAIN


@Q.njit(cache=True)
def fill(o, h, l, sp, slip, a, x, s, dist, stop, v, goal):
    """One open trade a part. x: first minute at or after the exit time. stop: its price when finite, else dist from the entry. Spread of the minute itself. -> taken, r, exit, entry price, risk, best, safe bar"""
    m = len(a); n = len(o); ok = np.zeros(m, np.bool_); r = np.zeros(m); e = np.zeros(m, np.int64); en = np.zeros(m); rk = np.ones(m); pk = np.zeros(m); sf = np.zeros(m, np.int64); free = -1
    for j in range(m):
        i0 = a[j]
        if i0 <= free or i0 >= n - 1: continue
        sd = s[j]; ent = o[i0] + (sp[i0] if sd > 0 else 0.0) + sd * slip; st = stop[j] if stop[j] == stop[j] else ent - sd * dist[j]; R = sd * (ent - st)
        if R < 1.5: continue
        px = o[n - 1]; z = n - 1; best = 0.0; safe = -1; cur = st
        for i in range(i0, n):
            add = 0.0 if sd > 0 else sp[i]; oi = o[i] + add
            if i >= x[j] and x[j] > i0: px = oi - sd * slip; z = i; break
            adv = l[i] if sd > 0 else h[i] + add
            if sd * (adv - cur) <= 0: px = (oi if sd * (oi - cur) < 0 else cur) - sd * slip; z = i; break
            q = sd * ((h[i] if sd > 0 else l[i] + add) - ent) / R
            if q >= goal[j]: g = ent + sd * goal[j] * R; px = oi if sd * (oi - g) > 0 else g; z = i; best = goal[j]; break
            if q > best:
                best = q; w = -1e9
                for k in range(3):
                    if v[2 * k] == v[2 * k] and best >= v[2 * k]: w = max(w, v[2 * k + 1])
                if v[6] == v[6] and best >= v[6]: w = max(w, v[7] * best)
                if w > -1e8 and sd * (ent + sd * w * R - cur) > 0:
                    cur = ent + sd * w * R
                    if safe < 0: safe = i
        ok[j] = True; r[j] = sd * (px - ent) / R; e[j] = z; en[j] = ent; rk[j] = R; pk[j] = best; sf[j] = z if safe < 0 else safe; free = z
    return ok, r, e, en, rk, pk, sf


class G3:
    def __init__(self, m, ext, ry):
        self.m = m; self.o, self.h, self.l = (m[c].values.astype(float) for c in ("open", "high", "low")); self.ns = m.index.values.astype("datetime64[ns]"); self.last = len(m) - 1; day = m.index.normalize(); n = pd.Series(1, index=day).groupby(level=0).sum(); good = n.index[(n.index.weekday < 5) & (n >= 60)]
        self.days = good; self.k = k = m[day.isin(good)]; self.d = d = self.bar("1D"); pc = d.close.shift(); d["atr"] = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1).rolling(20).mean(); self.b4, self.m5 = self.bar("4h"), self.bar("5min"); self.ry, self.usd = ry.dropna(), ext.dxy.dropna()
        c = m.index.hour * 60 + m.index.minute; wd, dom = m.index.weekday, m.index.day; self.wide = (c >= 1410) | (c < 30) | (((c >= 928) & (c < 933)) & (((wd == 4) & (dom <= 7)) | ((wd == 2) & (dom >= 8) & (dom <= 14))))
        from winner_anatomy import utc_to_srv
        t = (C.EXE / "CMlGate_model.mqh").read_text(); t = t[t.index("MLG_NEWS_UTC[]"):]; ev = utc_to_srv(pd.DatetimeIndex(np.array([int(z) for z in t[t.index("{") + 1:t.index("}")].split(",")], np.int64).astype("datetime64[s]"))); fo = ev[ev.hour == 21].normalize(); self.wide |= ((c >= 1258) & (c < 1263)) & np.asarray(day.isin(fo)); say("FOMC days used for the wider spread", str(len(fo)))

    def bar(self, rule):
        b = self.k.resample(rule).agg(dict(open="first", high="max", low="min", close="last")).dropna(); b["end"] = b.index + T(rule); return b

    def at(self, w): return np.minimum(np.searchsorted(self.ns, np.asarray(w).astype("datetime64[ns]")), self.last)

    def asia(self, box=None, sma=20):
        d = self.d; tr = pd.Series(np.where(d.close > d.close.rolling(sma).mean(), 1, -1), index=d.index).where(d.close.rolling(sma).mean().notna()).shift(); rg = (d.high - d.low).shift(); w = self.k[self.k.index.hour < 8]; g = w.groupby(w.index.normalize()); hi, lo, n = g.high.max(), g.low.min(), g.size(); z = self.m5[(self.m5.index.hour >= 8) & (self.m5.index.hour < 16)]; dz = z.index.normalize()
        H_, L_ = hi.reindex(dz).values, lo.reindex(dz).values; ok = (n.reindex(dz).values >= 60) & (H_ - L_ >= 1.5); ok &= True if box is None else (H_ - L_) <= box * rg.reindex(dz).values; sg = np.where(ok & (z.close.values > H_), 1, np.where(ok & (z.close.values < L_), -1, 0)); k = np.flatnonzero(sg); k = k[~pd.Series(dz[k]).duplicated().values]; k = k[sg[k] == tr.reindex(dz[k]).values]
        return pd.DataFrame(dict(a=self.at(z.end.values[k]), s=sg[k], dist=np.nan, stop=np.where(sg[k] > 0, L_[k], H_[k]), x=self.at((dz[k] + T(hours=22)).values), name="ASIA"))

    def gate(self, w, shift_years=0):
        """Real yield down over 20 of its days, or the dollar down over 20 of its days. Read 2 and 5 days after the date they describe."""
        t = pd.DatetimeIndex(w).normalize() - pd.DateOffset(years=shift_years); f = lambda x, lag: (x - x.shift(20)).pipe(lambda q: q.set_axis(q.index + T(days=lag))).reindex(t, method="ffill").values < 0  # noqa: E731
        return f(self.ry, 2) | f(self.usd, 5)

    def h4(self, gated=True, shift_years=0):
        b = self.b4; pc = b.close.shift(); atr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1).rolling(20).mean().values; up, dn = (b.close > b.high.rolling(20).max().shift()).values, (b.close < b.low.rolling(20).min().shift()).values; xl, xs = (b.close < b.low.rolling(10).min().shift()).values, (b.close > b.high.rolling(10).max().shift()).values; end = self.at(b.end.values); i = np.flatnonzero((up | dn) & np.isfinite(atr)); s = np.where(up[i], 1, -1)
        if gated: k = (s < 0) | self.gate(b.end.values[i], shift_years); i, s = i[k], s[k]
        nx = lambda e, a: np.where(np.searchsorted(e, a, "right") < len(e), e[np.minimum(np.searchsorted(e, a, "right"), len(e) - 1)], self.last)  # noqa: E731
        return pd.DataFrame(dict(a=end[i], s=s, dist=2 * atr[i], stop=np.nan, x=np.where(s > 0, nx(end[xl], end[i]), nx(end[xs], end[i])), name="H4"))

    def month(self, first=1):
        d = self.d; rg = (d.high - d.low).shift().values; n = pd.Series(1, index=d.index).groupby([d.index.year, d.index.month]).cumsum().values; k = np.flatnonzero(((n == first) | (n == first + 1)) & (rg >= 1.5)); return pd.DataFrame(dict(a=self.at((d.index[k] + T(hours=8)).values), s=1, dist=rg[k], stop=np.nan, x=self.at((d.index[k] + T(hours=22)).values), name="MS"))

    def play(self, f, spread=.2, slip=.05, swap=.065, v=NONE, later=0, extra=0.0, wide=3.0):
        """swap: a year's share of the price on buys; None: the demo broker's logged fee on both sides."""
        f = f.sort_values("a", kind="stable").reset_index(drop=True); ok, r, e, en, rk, pk, sf = fill(self.o, self.h, self.l, np.where(self.wide, wide * spread, spread), slip, np.minimum(f.a.values + later, self.last), f.x.values.astype(np.int64), f.s.values.astype(np.int64), f.dist.values.astype(float), f.stop.values.astype(float), v, f.goal.fillna(np.inf).values if "goal" in f else np.full(len(f), np.inf))
        q = pd.DataFrame(dict(name=f.name.values, side=f.s.values, t_in=self.ns[np.minimum(f.a.values + later, self.last)], end=self.ns[e], risk_px=rk, r=r, peak=pk, safe=self.ns[sf]))[ok].reset_index(drop=True); nt = Q.nights(q.t_in, q.end); fee = nt * en[ok] * swap / 365 * (q.side > 0) if swap is not None else nt * np.where(q.side > 0, Q.SWAP_LONG, Q.SWAP_SHORT) / 100
        q["net"] = q.r - (fee + extra) / q.risk_px; q["noswap"] = q.r - extra / q.risk_px; q["day"] = pd.DatetimeIndex(q.end).normalize(); return q

    def five(self):
        """Our fourth part: the first touch beyond the last five days, stop 1.5 daily ATR, goal twice the risk."""
        d = self.d; o0 = self.at(d.index.values); day = np.searchsorted(o0, np.arange(len(self.o)), "right") - 1; ok = day >= 0; dd = np.maximum(day, 0); U, L, at = d.high.rolling(5).max().shift().values[dd], d.low.rolling(5).min().shift().values[dd], d.atr.shift().values[dd]; F = []
        for hit, s in ((self.h > U, 1), (self.l < L, -1)):
            k = np.flatnonzero(hit & ok); k = k[~pd.Series(day[k]).duplicated().values]; k = k[np.isfinite(at[k]) & (k < self.last - 1)]; F.append(pd.DataFrame(dict(a=k + 1, s=s, dist=1.5 * at[k], stop=np.nan, x=self.last, name="FIVE", goal=2.0)))
        return pd.concat(F)

    def all3(self, asia=None, h4=None, ms=None, **k):
        return pd.concat([self.play(f, **k) for f in (self.asia() if asia is None else asia, self.h4() if h4 is None else h4, self.month() if ms is None else ms)]).sort_values(["t_in", "name"], kind="stable").reset_index(drop=True)

    def weight(self, q):
        """Each January from 2010 up to then: one over spread of the daily results and shared movement; then today's volatility against its median."""
        P = q.pivot_table(index="day", columns="name", values="net", aggfunc="sum").reindex(columns=NAMES).reindex(self.days).fillna(0.0); W = {}
        for y in range(2013, 2027):
            p = P[(P.index.year >= 2010) & (P.index.year < y)]; c = np.maximum(p.corr().fillna(0).values.reshape(len(NAMES), -1), 0); raw = 1 / (p.std().values * c.sum(axis=1)); W[y] = raw * 3 / raw.sum() if len(NAMES) > 1 else np.ones(1)
        ap = (self.d.atr / self.d.close); med = {y: float(ap[(ap.index.year >= 2010) & (ap.index.year < y)].median()) for y in range(2013, 2027)}; prev = ap.shift().reindex(pd.DatetimeIndex(q.t_in).normalize(), method="ffill").values; yr = pd.DatetimeIndex(q.t_in).year.values
        w = np.array([W[y][NAMES.index(n)] * np.clip(med[y] / v, .5, 1.5) if y in W and np.isfinite(v) else 0.0 for y, n, v in zip(yr, q.name.values, prev)]); return w, W


def line(g, q, w, y0, y1, col="net"):
    y = pd.DatetimeIndex(q.end).year; k = (y >= y0) & (y <= y1) & (w > 0); z = q[k].assign(wr=q[col][k] * w[k]); d = z.groupby("day").wr.sum().reindex(g.days[(g.days.year >= y0) & (g.days.year <= y1)]).fillna(0.0); c = np.r_[0, z.sort_values("end").wr.cumsum().values]; yy = pd.DatetimeIndex(z.end).year; a = z.wr.groupby(yy).sum()
    b5 = z.wr.groupby(yy).nlargest(5).sum(); wk = d.resample("W").sum(); return dict(n=len(z), win=round(100 * float((z[col] > 0).mean()), 2), real=round(100 * float((z[col] >= .25).mean()), 2), losers=int((z[col] <= 0).sum()), sum_wr=round(float(z.wr.sum()), 2), drop=round(float((np.maximum.accumulate(c) - c).max()), 2), sharpe=round(float(d.mean() / d.std() * np.sqrt(252)), 2), t=round(float(wk.mean() / wk.std() * np.sqrt(len(wk))), 2), good_years=int((a > 0).sum()), years=len(a), without_best5=round(float(z.wr.sum() - b5), 2), by_part={n: [len(p), round(float(p.wr.sum()), 1), round(float(p[col].mean() / p[col].std() * np.sqrt(len(p))), 2)] for n, p in z.groupby("name")})


def money(q, w, eq, double=0.0):
    """The bot's own limits, 0.5% x size a trade."""
    t = q.assign(r=q.net, w0=2 * w)[w > 0].reset_index(drop=True); z = dict(zip(("SWAP_LONG", "SWAP_SHORT"), (Q.SWAP_LONG, Q.SWAP_SHORT))); Q.SWAP_LONG = Q.SWAP_SHORT = 0.0                                                     # fees are in `net` already
    try: return O.money(t.drop(columns=["w0"]), t.w0.values, eq, False)
    finally: Q.SWAP_LONG, Q.SWAP_SHORT = z["SWAP_LONG"], z["SWAP_SHORT"]


def four(price, ext_csv, macro):
    """The last mix: Antigravity's three parts and our five-day break, total risk unchanged."""
    global NAMES
    m = B.prices(price); rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index()  # noqa: E731
    g = G3(m, rd(ext_csv), rd(macro).ry); lt = luck_bar(221, 7)["best_t_by_luck"]; say("LUCK line for 221 tries", str(lt)); OUR = dict(swap=None, extra=.2)
    for ex, v in (("plain", NONE), ("Akhil's exact steps", O.STEPS)):
        R = {}
        for nm, parts in (("three parts", ["ASIA", "H4", "MS"]), ("four parts", ["ASIA", "H4", "MS", "FIVE"]), ("five-day break alone", ["FIVE"])):
            NAMES = parts; q = pd.concat([g.play({"ASIA": g.asia, "H4": g.h4, "MS": g.month, "FIVE": g.five}[n](), v=v, **OUR) for n in parts]).sort_values(["t_in", "name"], kind="stable").reset_index(drop=True); w, W = g.weight(q)
            if len(parts) == 1: w = (w > 0) * 1.0
            for eq in (10000.0, 5000.0):
                for a, b in ((2013, 2017), (2018, 2024), (2025, 2026)): z = X.report(*money(q, w, eq), a, b); R[(nm, eq, a)] = z; say(f"FOUR {nm} | {ex} | ${eq:,.0f} | {a}-{b}", {c: z.get(c) for c in (*O.KEEP, "without_best_1pct", "losing_run", "skipped", "by_year")} | {"profit_per_drop": O.ratio(z)})
            say(f"FOUR in R | {nm} | {ex}", {f"{a}-{b}": line(g, q, w, a, b) for a, b in ((2013, 2024), (2018, 2024), (2025, 2026))}); say("FOUR sizes", {y: dict(zip(NAMES, x.round(2))) for y, x in W.items() if y in (2013, 2018, 2026)})
        x, y = R[("four parts", 1e4, 2013)], R[("four parts", 1e4, 2018)]; better = O.ratio(x) > O.ratio(R[("three parts", 1e4, 2013)]) and O.ratio(y) > O.ratio(R[("three parts", 1e4, 2018)])
        why = [t for bad, t in ((y["profit"] <= 0, "loses after costs"), ((y["pf"] or 0) < 1.1, "wins too small for its losses"), (y["good_years"] < 5, "too many losing years"), (y["worst_drop"] >= 1500, "drop too deep"), (y["t"] < lt, f"could be luck (t {y['t']}, needs {lt})")) if bad]; say(f"VERDICT four parts | {ex}:", ("better than three in both periods; " if better else "not better than three in both periods; ") + ("PASSED" if not why else "marks missed: " + "; ".join(why)))


def main(price, ext_csv, macro, out):
    m = B.prices(price); rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index()  # noqa: E731
    g = G3(m, rd(ext_csv), rd(macro).ry); res = {}; P = ((2013, 2024), (2018, 2024), (2025, 2026)); lt = luck_bar(214, 12)["best_t_by_luck"]; say("LUCK line for 214 tries", str(lt))
    for nm, kw in (("its costs, spread 0.20", {}), ("its costs, spread 0.40", dict(spread=.4)), ("our costs", dict(spread=.2, slip=.05, swap=None, extra=.2)), ("its costs doubled", dict(spread=.4, slip=.1, swap=.13)), ("one minute later", dict(later=1)), ("five minutes later", dict(later=5)), ("Akhil's exact steps, its costs", dict(v=O.STEPS)), ("Akhil's exact steps, our costs", dict(v=O.STEPS, swap=None, extra=.2))):
        q = g.all3(**kw); w, W = g.weight(q); v = {f"{a}-{b}": line(g, q, w, a, b) for a, b in P}; say(f"GOLD3S {nm}", v); res[nm] = v
        if not kw:
            base, bw = q, w; say("GOLD3S sizes", {y: dict(zip(NAMES, x.round(2))) for y, x in W.items()}); say("GOLD3S without fees at night 2013-2024", line(g, q, w, 2013, 2024, "noswap")); yy = pd.DatetimeIndex(q.end).year; say("GOLD3S years", {int(y): [int(((yy == y) & (w > 0)).sum()), round(float((q.net * w)[yy == y].sum()), 2)] for y in range(2013, 2027)})
            say("GOLD3S same size for every part 2013-2024", line(g, q, (w > 0) * 1.0, 2013, 2024))
        if nm in ("its costs, spread 0.20", "our costs", "Akhil's exact steps, our costs"):
            for eq in (10000.0, 5000.0, 2000.0):
                for a, b in (P[1], P[2]): z = X.report(*money(q, w, eq), a, b); say(f"GOLD3S ACCOUNT ${eq:,.0f} | {nm} | {a}-{b}", {c: z.get(c) for c in (*O.KEEP, "without_best_1pct", "losing_run", "skipped")}); res[f"account {eq:.0f} {nm} {a}"] = z
    # question 2: every other pair of trading days in the month
    r = {}
    for f in range(1, 21, 2):
        q = g.play(g.month(f)); y = pd.DatetimeIndex(q.end).year; r[f"{f} and {f + 1}"] = {f"{a}-{b}": [int(k.sum()), round(float(q.net[k].sum()), 1), round(float(q.net[k].mean() / q.net[k].std() * np.sqrt(k.sum())), 2)] for a, b in ((2010, 2012), (2013, 2017), (2018, 2024), (2025, 2026)) for k in [(y >= a) & (y <= b)]}
    say("MONTH pairs of trading days, buys 08:00 to 22:00", r); res["month"] = r
    # question 3: the gates
    r = {}
    for nm, f in [("no gate", g.h4(False)), ("its gate", g.h4())] + [(f"gate from {k} years before", g.h4(True, k)) for k in range(1, 11)]:
        q = g.play(f); y = pd.DatetimeIndex(q.end).year; k = (y >= 2013) & (y <= 2024); L = k & (q.side > 0); r[nm] = dict(trades=int(k.sum()), sum_r=round(float(q.net[k].sum()), 1), t=round(float(q.net[k].mean() / q.net[k].std() * np.sqrt(k.sum())), 2), buys=int(L.sum()), buys_r=round(float(q.net[L].sum()), 1), per_buy=round(float(q.net[L].mean()), 3))
    say("GATE on the H4 buys 2013-2024", r); res["gate"] = r
    # random days: same part, side, stop size, minute and length
    y = pd.DatetimeIndex(base.t_in).year.values; k = np.flatnonzero((bw > 0) & (y >= 2013) & (y <= 2024)); q = base.iloc[k]; rng = np.random.default_rng(11); mi = (pd.DatetimeIndex(q.t_in) - pd.DatetimeIndex(q.t_in).normalize()).values; hold = (q.end.values - q.t_in.values); dy = g.days.year.values; real = float((q.net * bw[k]).sum()); beat = 0; R = []
    for _ in range(300):
        a = g.at(np.array([rng.choice(g.days.values[dy == z]) for z in y[k]]).astype("datetime64[ns]") + mi); f = pd.DataFrame(dict(a=a, s=q.side.values, dist=q.risk_px.values, stop=np.nan, x=np.maximum(g.at(g.ns[a] + hold), a + 1), w=bw[k])); z = 0.0
        for n in NAMES:                                                                     # each trade on its own, so none is dropped for overlapping
            u = f[q.name.values == n]
            for part in np.array_split(np.arange(len(u)), 1): c = u.iloc[part]; ok, rr, e, en, rk, _, _ = one(g, c); nt = Q.nights(g.ns[c.a.values], g.ns[e]); z += float(((rr - nt * en * .065 / 365 * (c.s.values > 0) / rk) * c.w.values * ok).sum())
        R.append(z); beat += z < real
    say("GOLD3S random days, 300 copies, 2013-2024", dict(beats=beat, of=300, real=round(real, 1), copies_average=round(float(np.mean(R)), 1), best_copy=round(max(R), 1)))
    for b in (None, .35, .45, .55): q = g.play(g.asia(b)); yy = pd.DatetimeIndex(q.end).year; say(f"ASIA box limit {b}", {f"{a}-{c}": [int(kk.sum()), round(float(q.net[kk].sum()), 1), round(float(q.net[kk].mean() / q.net[kk].std() * np.sqrt(kk.sum())), 2)] for a, c in ((2010, 2012), (2013, 2017), (2018, 2024), (2025, 2026)) for kk in [(yy >= a) & (yy <= c)]})
    Path(out).write_text(json.dumps(res, indent=1, default=str))


def one(g, c):
    """Every trade by itself (no 'one open a part' rule)."""
    return solo(g.o, g.h, g.l, np.where(g.wide, .6, .2), .05, c.a.values, c.x.values.astype(np.int64), c.s.values.astype(np.int64), c.dist.values)


@Q.njit(cache=True)
def solo(o, h, l, sp, slip, a, x, s, dist):
    m = len(a); n = len(o); ok = np.ones(m, np.bool_); r = np.zeros(m); e = np.zeros(m, np.int64); en = np.zeros(m); z0 = np.zeros(m)
    for j in range(m):
        i0 = a[j]; sd = s[j]; ent = o[i0] + (sp[i0] if sd > 0 else 0.0) + sd * slip; st = ent - sd * dist[j]; px = o[n - 1]; z = n - 1
        for i in range(i0, n):
            add = 0.0 if sd > 0 else sp[i]; oi = o[i] + add
            if i >= x[j] and i > i0: px = oi - sd * slip; z = i; break
            if sd * ((l[i] if sd > 0 else h[i] + add) - st) <= 0: px = (oi if sd * (oi - st) < 0 else st) - sd * slip; z = i; break
        r[j] = sd * (px - ent) / dist[j]; e[j] = z; en[j] = ent
    return ok, r, e, en, dist, z0, e


if __name__ == "__main__":
    four(*sys.argv[2:]) if sys.argv[1] == "four" else main(*sys.argv[1:])
