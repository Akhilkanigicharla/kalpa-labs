"""A644: the four-part gold formula with every one of Akhil's asks and materials added, one line for each, then all together. His exact rule on every
trade: +0.5R stop to entry plus costs, then +0.5R, +1.5R, then 60% of the best; only the stop closes a losing trade. Plan and marks first:
research/all-asks-2026-12-31.md. Usage: python3 research/all_asks.py FB_DIR M1_VOL.parquet FX_DIR OUTSIDE.csv MACRO.csv GVZ.csv OUT_DIR
Research only: no server, no orders. Simulated, not investment advice."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE / "validation")]
import fb_core as C  # noqa: E402
import fb_run as B  # noqa: E402
import fb_runners as X  # noqa: E402
import gold3s as G  # noqa: E402
import gq_inputs as GI  # noqa: E402
import gq_models as MD  # noqa: E402
import gq_sim as Q  # noqa: E402
import one_formula as O  # noqa: E402
from learn.luckbar import luck_bar  # noqa: E402

say = O.say; T = pd.Timedelta; STEPS = O.STEPS; CORE = ["ASIA", "H4", "MS", "FIVE"]; PERIODS = ((2013, 2017), (2018, 2024), (2025, 2026)); SP, SLIP, EXTRA = 0.20, 0.05, 0.20; V = HERE / "validation"; INF = np.inf; DAYS = pd.DatetimeIndex([]); ENTRY = []


@Q.njit(cache=True)
def leg(o, h, l, sp, slip, i0, x, sd, ent, R, v, goal, hold, touch):
    """One trade from its entry on. touch: filled inside minute i0 by a waiting order, so that minute's best price doesn't count. -> r, exit minute, best, minute from which it carries no risk"""
    n = len(o); st = ent - sd * R; cur = st; best = 0.0; safe = -1; held = False; low = (2 * SP + .1) / R
    for i in range(i0, n):
        add = 0.0 if sd > 0 else sp[i]; oi = o[i] + add; first = touch and i == i0
        need = .1 + sp[i] + slip
        if i >= x and i > i0 and not held:
            if not hold or sd * (oi - ent) >= need: return sd * (oi - sd * slip - ent) / R, i, best, (i if safe < 0 else safe)
            held = True                                                                   # in loss at its own exit: his rule leaves it to the stop, or to entry plus costs
        adv = l[i] if sd > 0 else h[i] + add
        if sd * (adv - cur) <= 0: return sd * ((oi if sd * (oi - cur) < 0 and not first else cur) - sd * slip - ent) / R, i, best, (i if safe < 0 else safe)
        if first: continue
        fav = h[i] if sd > 0 else l[i] + add
        if held:
            if sd * (fav - ent) >= need: return (need - slip) / R, i, best, (i if safe < 0 else safe)
            continue
        q = sd * (fav - ent) / R
        if q >= goal: g = ent + sd * goal * R; return sd * ((oi if sd * (oi - g) > 0 else g) - ent) / R, i, goal, (i if safe < 0 else safe)
        if q > best:
            best = q; w = -1e9
            for k in range(3):
                if v[2 * k] == v[2 * k] and best >= v[2 * k]: w = max(w, max(v[2 * k + 1], low) if k == 0 else v[2 * k + 1])
            if v[6] == v[6] and best >= v[6]: w = max(w, v[7] * best)
            if w > -1e8 and sd * (ent + sd * w * R - cur) > 0:
                cur = ent + sd * w * R
                if safe < 0: safe = i
    return sd * (o[n - 1] - ent) / R, n - 1, best, (n - 1 if safe < 0 else safe)


@Q.njit(cache=True)
def run(o, h, l, sp, slip, a, x, s, dist, stop, v, goal, hold, N, way, one, px):
    """N orders for each signal. way -1: waiting orders on the way to the stop, every one with the same stop price. +1: orders added as the price moves
    the right way, each with a stop of the first distance. All of them share one trade's risk. px: the price a waiting order of the setup itself was filled at inside
    minute a (the open of that minute came before anybody could know), nan = in at the open. -> taken, sums in dollars an ounce for each lot unit, ..."""
    m = len(a); n = len(o); ok = np.zeros(m, np.bool_); gain = np.zeros(m); risk = np.ones(m); e = np.zeros(m, np.int64); sf = np.zeros(m, np.int64); pk = np.zeros(m); used = np.zeros(m, np.int64); en = np.zeros(m); free = -1; LI = np.zeros((m, N), np.int64); LE = np.zeros((m, N), np.int64); LG = np.zeros((m, N)); LR = np.zeros((m, N))
    for j in range(m):
        i0 = a[j]
        if (one and i0 <= free) or i0 >= n - 2: continue
        sd = s[j]; wait = px[j] == px[j]; ent = (px[j] if wait else o[i0] + (sp[i0] if sd > 0 else 0.0)) + sd * slip; st = stop[j] if stop[j] == stop[j] else ent - sd * dist[j]; R = sd * (ent - st)
        if R < 1.5: continue
        r, z, b, q = leg(o, h, l, sp, slip, i0, x[j], sd, ent, R, v, goal[j], hold, wait); ok[j] = True; en[j] = ent; gain[j] = r * R; risk[j] = R; pk[j] = b; LI[j, 0], LE[j, 0], LG[j, 0], LR[j, 0] = i0, z, r * R, R; end = z; sfe = q; used[j] = 1; i = i0; z0 = z
        for k in range(1, N):
            step = R * k / N; Rk = R - step if way < 0 else R
            if Rk < 1.5: break
            risk[j] += Rk; lv = ent + sd * way * step; hit = -1
            while i < z0:
                p = (l[i] + sp[i] if sd > 0 else h[i]) if way < 0 else (h[i] + sp[i] if sd > 0 else l[i])
                if sd * way * (p - lv) >= 0: hit = i; break
                i += 1
            if hit < 0: continue                                                          # its risk stays reserved: nobody knows before that it won't fill
            g = (goal[j] * R + (-way) * step) / Rk if goal[j] < 1e6 else goal[j]
            if g <= 0: continue
            rk, z, b, q = leg(o, h, l, sp, slip, hit, x[j], sd, lv + (sd * slip if way > 0 else 0.0), Rk, v, g, hold, True)
            gain[j] += rk * Rk; LI[j, k], LE[j, k], LG[j, k], LR[j, k] = hit, z, rk * Rk, Rk; end = max(end, z); sfe = max(sfe, q); used[j] += 1
        e[j] = end; sf[j] = sfe; free = z0 if N == 1 else end
    return ok, gain, risk, e, sf, pk, used, en, LI, LE, LG, LR


class Test:
    def __init__(self, m, ext, ry):
        self.g = g = G.G3(m, ext, ry); self.m = m; self.sp = np.where(g.wide, 3 * SP, SP); self.years = np.arange(2013, 2027); ap = g.d.atr / g.d.close; self.ap = ap; self.med = {y: float(ap[(ap.index.year >= 2010) & (ap.index.year < y)].median()) for y in self.years}
        self.F = {"ASIA": g.asia(), "H4": g.h4(), "MS": g.month(), "FIVE": g.five()}

    def play(self, f, v=STEPS, hold=True, N=1, way=-1, one=True, name=None):
        """-> one row a signal. r and net in units of the whole risk; legs: how many of its orders were filled."""
        g = self.g; f = f.sort_values("a", kind="stable").reset_index(drop=True); goal = f.goal.fillna(INF).values.astype(float) if "goal" in f else np.full(len(f), INF); ok, gain, risk, e, sf, pk, used, en, LI, LE, LG, LR = run(g.o, g.h, g.l, self.sp, SLIP, f.a.values.astype(np.int64), f.x.values.astype(np.int64), f.s.values.astype(np.int64), f.dist.values.astype(float), f.stop.values.astype(float), v, goal, hold, N, way, one, f.px.values.astype(float) if "px" in f else np.full(len(f), np.nan))
        q = pd.DataFrame(dict(name=name or f.name.values, side=f.s.values, t_in=g.ns[f.a.values.astype(np.int64)], end=g.ns[e], risk_px=risk, r=gain / risk, peak=pk, safe=g.ns[sf], legs=used))[ok].reset_index(drop=True); LI, LE, LG, LR = (z[ok] for z in (LI, LE, LG, LR)); cost = np.zeros(len(q)); wins = np.zeros((len(q), 3), int); sw = np.where(q.side > 0, Q.SWAP_LONG, Q.SWAP_SHORT) / 100
        for k in range(N):
            on = LR[:, k] > 0; c = np.where(on, Q.nights(g.ns[LI[:, k]], g.ns[LE[:, k]]) * sw + EXTRA, 0.0); cost += c; rr = np.where(on, (LG[:, k] - c) / np.where(on, LR[:, k], 1), 0.0); wins[:, 0] += on & (rr >= .25); wins[:, 1] += on & (rr > 0) & (rr < .25); wins[:, 2] += on & (rr <= 0)
        q["net"] = q.r - cost / q.risk_px; q["day"] = pd.DatetimeIndex(q.end).normalize(); q["o_win"], q["o_tiny"], q["o_loss"] = wins.T; return q

    def book(self, L):
        return pd.concat(L).sort_values(["t_in", "name"], kind="stable").reset_index(drop=True)

    def size(self, q, names, total=3.0, monthly=False):
        """Each part's share, from results that had closed before the year (or the month): one over its swings and what it shares with the others. A part with fewer than 20 earlier trades waits."""
        days = self.g.days; P = q.pivot_table(index="day", columns="name", values="net", aggfunc="sum").reindex(columns=names).reindex(days).fillna(0.0); ti = pd.DatetimeIndex(q.t_in); key = ti.year.values * (100 if monthly else 1) + (ti.month.values if monthly else 0); mult = np.zeros(len(q)); nm = q.name.values; end = q.end.values.astype("datetime64[ns]"); v = self.ap.shift().reindex(ti.normalize(), method="ffill").values; W = {}
        for y in np.unique(key[ti.year.values >= 2013]):
            t0 = pd.Timestamp(year=int(y // 100 if monthly else y), month=int(y % 100 if monthly else 1), day=1); p = P[(P.index >= "2010-01-01") & (P.index < t0)]; seen = pd.Series(nm[end < np.datetime64(t0)]).value_counts(); live = [n for n in names if seen.get(n, 0) >= 20 and p[n].std() > 0]
            if not live: continue
            p = p[live]; c = np.maximum(np.atleast_2d(np.corrcoef(p.values.T)), 0) if len(live) > 1 else np.ones((1, 1)); raw = 1 / (p.std().values * c.sum(axis=1)); W[int(y)] = w = dict(zip(live, raw * total / raw.sum())); k = key == y; mult[k] = [w.get(n, 0.0) for n in nm[k]]
        med = np.array([self.med.get(y, np.nan) for y in ti.year.values]); return np.where(np.isfinite(v) & np.isfinite(med), mult * np.clip(med / np.maximum(v, 1e-9), .5, 1.5), 0.0), W


def judge(q, w, eq=10000.0, most=10):
    old = Q.MAX_DAY, Q.MAX_LOT; Q.MAX_DAY, Q.MAX_LOT = most, .10 * eq / 10000
    try: acc = G.money(q, w, eq)
    finally: Q.MAX_DAY, Q.MAX_LOT = old
    out = {}; yr = pd.DatetimeIndex(q.end).year.values
    for a, b in PERIODS:
        z = X.report(*acc, a, b); k = (yr >= a) & (yr <= b) & (w > 0); u = (q.net.values * w)[k][np.argsort(q.end.values[k], kind="stable")]; c = np.r_[0, u.cumsum()]
        out[f"{a}-{b}"] = {x: z.get(x, 0) for x in ("trades", "real_wins", "tiny_wins", "losers", "profit", "worst_drop", "pf", "good_years", "t", "without_best_1pct", "longest_days", "skipped")} | dict(per_drop=O.ratio(z), R=round(float(u.sum()), 1), R_drop=round(float((np.maximum.accumulate(c) - c).max()), 1), R_trades=int(k.sum()))
    d = acc[0]; legs = q.legs.values[np.flatnonzero(w > 0)] if "legs" in q else np.ones(len(d)); d = d.assign(legs=legs)[(d.why == "").values]; ti = pd.DatetimeIndex(d.t_in)
    for a, b in PERIODS:                                                                    # his "at least 5, at most 15 trades a day": every order that was opened counts
        k = (ti.year >= a) & (ti.year <= b); n = d[k].groupby(ti[k].normalize()).legs.sum(); days = max(1, int(((DAYS.year >= a) & (DAYS.year <= b)).sum())); out[f"{a}-{b}"] |= dict(orders=int(d.legs[k].sum()), a_day=round(float(n.sum() / days), 2), a_week=round(float(n.sum() / days * 5), 1), most_a_day=int(n.max()) if len(n) else 0, days_with_5=round(float((n >= 5).sum() / days), 3))
        g = d[k].groupby(pd.DatetimeIndex(d.t_out[k]).normalize()).usd.sum(); out[f"{a}-{b}"]["days_in_profit"] = round(float((g > 0).mean()), 3) if len(g) else 0
    return out


def ctx_for(q, fx_dir, macro_csv):
    """The brain's outside numbers at each entry, as fb_run works them out."""
    ti = pd.DatetimeIndex(q.t_in); c = np.full((len(q), C.CTX), np.nan); eu, jp, ag = (B.fx(fx_dir, n) for n in ("EURUSD", "USDJPY", "XAGUSD")); c[:, 1], c[:, 2], c[:, 3] = B.moves(eu, ti, 4), B.moves(eu, ti, 24), B.moves(jp, ti, 24); c[:, 4], c[:, 5] = B.moves(ag, ti, 4), B.moves(ag, ti, 24)
    mac, cot, nw = GI.ffill_at(GI.macro_frame(macro_csv), ti), GI.ffill_at(GI.cot_frame(V / "cot-gold-managed-money-2006-2026.csv"), ti), GI.ffill_at(GI.news_frame(V / "gold-news-tone-gdelt-2017-2026.csv"), ti)
    for i, v in ((6, mac.mac_vix_lvl), (7, mac.mac_vix_chg5), (8, mac.mac_us10_chg5), (9, mac.mac_ry_lvl), (10, mac.mac_ry_chg5), (11, cot.cot_net), (12, cot.cot_chg4), (13, nw.fn_tone)): c[:, i] = v.values
    c[:, 14], c[:, 15] = B.news_hours(ti); c[:, 16:20] = B.own(q, q.end, q.net.values); return c


def votes(q, F, plus, big_day):
    """+1 the ask agrees with the trade, -1 it disagrees, 0 no opinion. The meaning is the usual one for each idea; nothing is fitted. Inputs are already turned to the trade's side."""
    f = {c: F[c].values.astype(float) for c in F}; s = q.side.values; sg = lambda z: np.sign(np.nan_to_num(np.asarray(z, float)))  # noqa: E731
    maj = lambda *z: sg(sum(sg(v) for v in z)); yes = lambda k, no=-1: np.where(k, 1.0, float(no))  # noqa: E731
    A = {"Order flow": maj(f["of_15"], f["of_60"], f["of_240"]), "Volume profile (FVP), last 24 hours and 5 days": maj(f["vp1_poc"], f["vp5_poc"], f["vp1_va"]), "Order blocks": np.where(np.nan_to_num(f["ob_ahead"], nan=9) <= 1, -1.0, np.where(np.nan_to_num(f["ob_same"], nan=9) <= 2, 1.0, 0.0)), "Break of structure": sg(f["bos_side"]),
         "Fair value gaps (FVG)": maj(f["fvg_h1_net"], f["fvg_m15_net"]), "VWAP": maj(f["vw_dist"], f["vw_slope"], f["vw_5day"]), "VWAP with relative volume over 1.5": np.where(f["vw_dist"] < 0, -1.0, np.where((f["vw_dist"] > 0) & (f["of_rvol"] > np.log(1.5)), 1.0, 0.0)), "Top-down 4H, 1H, 15M, 5M": maj(f["ema_h4_dist"], f["ema_h1_dist"], f["ema_m15_dist"], f["ema_m5_dist"]),
         "EMA 9, 21, 50": maj(f["ema_h4_stack"], f["ema_h1_stack"], f["ema_m15_stack"]), "Liquidity sweeps, room to the next high or low": np.where(sg(f["lq_sweep"]) != 0, sg(f["lq_sweep"]), np.where(f["lq_room"] < .5, -1.0, np.where(f["lq_room"] >= 2, 1.0, 0.0))),
         "Candle patterns": sg(2 * f["cd_h1_engulf"] + f["cd_m15_engulf"] + (f["cd_h1_wick"] > .5) * 1.0 - (f["cd_h1_wick"] < -.5) * 1.0), "Opening and closing candle": maj(f["yesterday"], f["day_open"], f["london_hour"]), "Turtle 20 and 55 days": sg((np.nan_to_num(f["turtle20"], nan=.5) + np.nan_to_num(f["turtle55"], nan=.5)) / 2 - .5),
         "Asia, London and New York sessions": yes((f["hour"] >= 10) & (f["hour"] < 20)), "Psychology: lost trades before it, round numbers": yes(~((f["own_loss3"] >= 2) | (f["round50"] < .5))), "Pick what is winning at the moment": sg(f["own_setup20"]), "Live moves of dollar, yen and silver": maj(f["usd_eur24"], f["xag_24"], -f["usd_jpy24"]), "Yields": -sg(f["real_chg"]), "Fear index (VIX)": sg(s * f["vix_chg"]),
         "Big players' positions": sg(f["cot_chg"]), "World news tone": sg(f["news_tone"]), "Meetings, Fed and data dates": yes(~((f["news_until"] < 2) | (f["news_since"] < 1))), "Calm or wild market": yes(f["vol_wild"] < 1), "Trend or chop": yes(f["er_10day"] > .3), "Momentum": maj(f["mom_5day"], f["mom_20day"]), "Mean reversion": -sg(f["z_h1"]), "Big days follow big days (reel)": yes(~big_day)}
    if plus is not None:
        p = {c: plus[c].values.astype(float) for c in plus}; A |= {"Kelly (12 concepts)": sg(p["kelly_gold"]), "Random walk, first touch (12 concepts)": sg(p["gbm_first_touch"] - .5), "Black-Scholes, implied volatility (12 concepts)": sg(np.nan_to_num(p["implied_stay_above_stop"], nan=.84) - .84), "Gold beyond silver and dollar, alpha and beta (12 concepts)": sg(p["alpha_5d"]), "Real against implied volatility (12 concepts)": yes(~(p["real_to_implied_5d"] > 1))}
    return A


def more_parts(tp, fb, silver, vol):
    """Every setup, reel rule, pattern and course rule he sent, as one more part beside the four. name -> signals"""
    g = tp.g; P = {}; mk = lambda a, s, dist, x, goal=INF, stop=np.nan, px=np.nan: pd.DataFrame(dict(px=px, a=np.asarray(a, np.int64), s=np.asarray(s, np.int64), dist=np.asarray(dist, float), stop=stop, x=np.minimum(np.asarray(x, np.int64), g.last), goal=goal))  # noqa: E731

    def lists(t):
        t = t[(t.t_in >= tp.m.index[0]) & (t.t_in <= tp.m.index[-1]) & ((t.entry - t.stop).abs() >= 1.5)]; s = t.side.values if pd.api.types.is_numeric_dtype(t.side) else np.where(t.side == "buy", 1, -1); a = np.minimum(g.at(t.t_in.values), g.last); e = t.entry.values.astype(float); at_open = g.o[a] + np.where(s > 0, SP, 0.0)
        wait = np.abs(e - at_open) > .05; ENTRY.append([len(t), round(float(wait.mean()), 3), round(float((s * (e - at_open))[wait].mean()), 3) if wait.any() else 0.0]); return mk(a, s, (t.entry - t.stop).abs().values, np.maximum(g.at(t.t_out.values) + 1, a + 1), px=np.where(wait, e + np.where(s > 0, tp.sp[a] - SP, 0.0), np.nan))     # a setup that waits with an order is in at that order's price, never at the open of its minute
    def csv(n): return pd.read_csv(V / f"{n}.csv", parse_dates=["t_in", "t_out"])  # noqa: E704
    b = pd.read_parquet(Path(fb) / "fb_trades.parquet")
    for n, t in b.groupby("name"):
        if n != "Donchian H4": P[f"Setup: {n}"] = lists(t)                                 # H4 is already one of the four
    for nm, f in {"Asian range, equal highs and lows": "asia-eq-trades-2009-2026", "Candle group": "candle-group-trades-2009-2026", "Fibonacci OTE": "fib-ote-trades-2009-2026", "Initial balance breakout": "initial-balance-breakout-trades-2009-2026", "Initial balance, Madonna": "initial-balance-madonna-trades-2009-2026", "Reel: CRT": "reel-crt-trades-2009-2026",
                  "Reel: market profile": "reel-market-profile-trades-2009-2026", "Reel: OTE": "reel-ote-trades-2009-2026", "Reel: fair-value sniper": "reel-sniper-trades-2009-2026", "Reel: sniper order block": "reel-sniper-ob-trades-2009-2026", "Three candles": "three-candle-trades-2009-2026", "Trade Father": "tradefather-trades-2009-2026", "Valid FVG": "valid-fvg-trades-2009-2026",
                  "VWAP wave": "vwap-wave-twap-trades-2009-2026", "Unger, world cup": "world-cup-unger-trades-2009-2026"}.items(): P[nm] = lists(csv(f))
    P["14 chart patterns"] = lists(pd.concat([csv(f"fourteen-patterns-{i}-trades-2009-2026") for i in range(620, 634)])); gr = csv("gr-rebuild2-trades"); P["KalpaGRStyle"] = lists(gr[gr.name.isin(["GR2 1h 48", "GR2 4h 30"])])
    import reel_harmonic as RH
    import reel_patterns_ob as RP
    h1 = RP.h1_bars(tp.m); ev = RH.harmonic_events(h1)["any harmonic"].drop_duplicates("t"); at = h1.atr.reindex(pd.DatetimeIndex(ev.t) - T("1h"), method="ffill").values; k = np.isfinite(at); a = g.at(ev.t.values[k]); P["Harmonic patterns"] = mk(a, ev.s.values[k], np.maximum(1.5 * at[k], 1.5), g.at((pd.DatetimeIndex(ev.t[k]) + T("24h")).values))
    import a249_playlist as CT
    d = tp.m.resample("1D").agg(dict(open="first", high="max", low="min", close="last")).dropna(); d = d[d.index.weekday < 5]; atr = g.d.atr.reindex(d.index, method="ffill").values
    for nm, idea in CT.IDEAS.items():
        w = (idea["fn"](d, idea["grid"][0]).reindex(d.index).fillna(0.0).astype(float) > 0).values; i = np.flatnonzero(w[:-1] & ~np.r_[False, w[:-2]]); i = i[np.isfinite(atr[i]) & (i + 1 < len(d))]; off = np.flatnonzero(~w); z = np.searchsorted(off, i, "right"); j = np.where(z < len(off), off[np.minimum(z, len(off) - 1)] + 1, len(d) - 1); P[f"Critical Trading: {nm}"] = mk(g.at((d.index[i + 1] + T("2h")).values), np.ones(len(i)), 2 * atr[i], g.at((d.index[np.minimum(j, len(d) - 1)] + T("2h")).values))
    import reels_dec31 as Z1
    import reels_dec31b as Z2
    from learn import market as K
    km = K.Market(tp.m); ny = Z1.OPENS["New York 9:30"]; fr = lambda t, goal=INF: mk(t.a.values, t.side.values, t.risk.values, t.x.values, goal)  # noqa: E731
    rng = Z1.opening_range(km, *ny, 30, "4h", True, True, 5); sw = Z1.sweeps(km, *ny, 30, "4h"); P["Reel PropLens: 30-minute range and sweeps, New York"] = fr(Z1.table(km, rng + sw)); P["Reel PropLens: the same, goal 1 to 1"] = fr(Z1.table(km, rng + sw), 1.0); P["Reel Samir Varma: first 15-minute bar, New York"] = fr(Z1.table(km, Z1.opening_range(km, *ny, 15, "2h", False, False, 1)))
    for kind in ("Asian session", "yesterday", "last 24 hours"): P[f"Reel EA Forex LAB: break of {kind}"] = fr(Z1.table(km, [x[:4] for x in Z1.range_break(km, kind)]))
    P["Pairs, gold against silver"] = fr(Z1.table(km, Z1.pairs(km, Z1.silver_z(km, silver, 60))))
    for mode in ("fade", "follow"): P[f"Volatility wall of the day, {mode}"] = fr(Z1.table(km, Z1.walls(km, vol, "day", mode)))
    t = Z2.table(km, Z2.wall_turn(km, vol, "day", "middle")); P["Reel ATrain: 90% walls as drawn"] = mk(t.a, t.side, t.risk, t.x, (t.gain / t.risk).values); t = Z2.table(km, Z2.equal_time(km)); P["Reel Candle Analytics: 61.8% with twin lows"] = mk(t.a, t.side, t.risk, t.x, (t.gain / t.risk).values)
    import reels_evening as E
    bk = O.Book(tp.m); f = E.breakout(bk); P["Reel EMA channel, breakout"] = mk(f.a, f.s, f.dist, np.full(len(f), g.last)); f = E.pullback(bk); P["Reel EMA channel, pullback"] = mk(f.a, f.s, f.dist, np.full(len(f), g.last))
    for tf, nm in (("1h", "H1"), ("15min", "M15"), ("5min", "M5")): f = bk.h4(tf, with_trend=True); P[f"Lower time frame: the H4 breakout on {nm}, with the H4 trend"] = mk(f.a, f.s, f.dist, np.where(f.x < 0, g.last, f.x))
    quick = b[b.name.isin(["Pullback M5", "Pullback M15", "Donchian M30"])]
    for usd in (2.0, 3.0): f = lists(quick); f["goal"] = (usd + SP) / f.dist; P[f"Quick +${usd:.0f} trades"] = f
    return {n: f.assign(name=n) for n, f in P.items() if len(f)}


def chronos_vote(q, d):
    """Amazon's open Chronos model: does its forecast for the next day point the trade's way? Daily closes up to the day before."""
    import torch
    from chronos import BaseChronosPipeline
    v = np.log(d.close.values); day = pd.DatetimeIndex(q.t_in).normalize(); u = np.unique(day.values); k = np.searchsorted(d.index.values, u, "left"); pipe = BaseChronosPipeline.from_pretrained("amazon/chronos-bolt-small", device_map="cpu", torch_dtype=torch.float32); out = np.zeros(len(u))
    ix = np.flatnonzero(k >= 200)
    for i in range(0, len(ix), 64): j = ix[i:i + 64]; cx = [torch.tensor(v[max(0, k[z] - 512):k[z]], dtype=torch.float32) for z in j]; out[j] = pipe.predict_quantiles(cx, prediction_length=1, quantile_levels=[.5])[0][:, 0, 0].numpy() - np.array([c[-1].item() for c in cx])
    return np.sign(out[np.searchsorted(u, day.values)]) * q.side.values


def main(fb, price, fx_dir, ext_csv, macro, vol, out):
    t0 = time.time(); out = Path(out); out.mkdir(parents=True, exist_ok=True); m = B.prices(price); rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index()  # noqa: E731
    global DAYS
    tp = Test(m, rd(ext_csv), rd(macro).ry); LINES = {}; g = tp.g; DAYS = g.days

    def line(kind, name, q, w, eq=10000.0, most=10, part=None):
        z = judge(q, w, eq, most); a, b = z["2013-2017"], z["2018-2024"]; z["kind"], z["name"] = kind, name
        if part is not None: k = (q.name == part).values; z["own"] = {f"{y0}-{y1}": [int(kk.sum()), int((q.net[kk] >= .25).sum()), int(((q.net[kk] > 0) & (q.net[kk] < .25)).sum()), int((q.net[kk] <= 0).sum()), round(float(q.net[kk].sum()), 1)] for y0, y1 in PERIODS for kk in [k & (w > 0) & (pd.DatetimeIndex(q.end).year >= y0) & (pd.DatetimeIndex(q.end).year <= y1)]}
        if "FORMULA" in LINES: f = LINES["FORMULA"]; z["helps_first"], z["helps_after"] = a["per_drop"] > f["2013-2017"]["per_drop"], b["per_drop"] > f["2018-2024"]["per_drop"]; z["adds"] = b["profit"] - f["2018-2024"]["profit"]
        LINES[name] = z; say(f"LINE {kind} | {name}", z); return z
    base = tp.book([tp.play(tp.F[n], name=n) for n in CORE]); w0, W = tp.size(base, CORE); line("formula", "FORMULA", base, w0); say("SIZES", {y: W[y] for y in (2013, 2018, 2026) if y in W})
    old = tp.book([tp.play(tp.F[n], name=n, hold=False) for n in CORE]); line("exits", "As shown before: some losing trades closed by the bot at the end of the day", old, tp.size(old, CORE)[0])
    q = tp.book([tp.play(tp.F[n], v=O.PLAIN, name=n, hold=False) for n in CORE]); line("exits", "No trailing stop", q, tp.size(q, CORE)[0]); q = tp.book([tp.play(tp.F[n], v=np.array(B.WIDE, float), name=n) for n in CORE]); line("exits", "Wider trailing steps (the second step size the brain can pick)", q, tp.size(q, CORE)[0]); wide = q
    # the grid
    for way, wn in ((-1, "orders waiting on the way to the stop"), (1, "orders added as the price moves the right way")):
        for N in (3, 5, 15):
            q = tp.book([tp.play(tp.F[n], name=n, N=N, way=way) for n in CORE]); w = tp.size(q, CORE)[0]; z = line("grid", f"Grid of {N}, {wn}", q, w); yr = pd.DatetimeIndex(q.end).year; k = (w > 0) & (yr >= 2018) & (yr <= 2024); say(f"GRID ORDERS {N} {wn}", dict(signals=int(k.sum()), orders=int(q.legs[k].sum()), wins=int(q.o_win[k].sum()), tiny=int(q.o_tiny[k].sum()), losers=int(q.o_loss[k].sum()), all_filled=round(float((q.legs[k] == N).mean()), 3)))
            q2 = q.copy(); z2 = judge(q2, w, 100000.0); say(f"GRID ON $100,000 {N} {wn}", z2); z["at_100000"] = z2
    # every idea as an opinion on the size of each trade: agree 1.5x, disagree 0.5x, never skipped
    h1 = C.hourly(m); P = more_parts(tp, fb, fx_dir, vol); say("PARTS", {n: len(f) for n, f in P.items()}); say("ENTRY_CHECK signals, share filled by a waiting order, dollars an ounce worse than the open of that minute", ENTRY); play = {n: tp.play(f, name=n) for n, f in P.items()}; big = g.d.high - g.d.low; big = (big >= 1.5 * big.rolling(20).mean().shift()).shift(fill_value=False)
    def read(q, plus=True):  # noqa: E306
        c = ctx_for(q, fx_dir, macro); F = C.inputs(m, h1, q.t_in, q.side.values, q.risk_px.values, c); A = None; ti = pd.DatetimeIndex(q.t_in)
        if plus:
            import fb_quant12 as Q12
            ent = g.o[g.at(ti.values)]; A, _ = Q12.inputs(m, ti, q.side.values.astype(float), ent, ent - q.side.values * q.risk_px.values, fx_dir, vol)
        return c, F, votes(q, F, A, big.astype(bool).reindex(ti.normalize()).fillna(False).values)
    c0, F0, VO = read(base); say("SECONDS", round(time.time() - t0)); rng = np.random.default_rng(3); bad = 0
    for j in rng.choice(np.flatnonzero(F0.side.notna().values), 25, replace=False):                # nothing from the entry minute on may change an input
        ti = pd.Timestamp(base.t_in[j]); z = m[(m.index >= ti - T("140D")) & (m.index < ti + T("2D"))].copy(); k = z.index >= ti; z.loc[k] = z.loc[k].values * rng.uniform(.8, 1.2, (int(k.sum()), 5)); y = C.inputs(z, C.hourly(z), pd.DatetimeIndex([ti]), base.side.values[[j]], base.risk_px.values[[j]], c0[[j]]); d = np.abs(np.nan_to_num(y.values[0], nan=-9) - np.nan_to_num(F0.values[j], nan=-9)); bad += int((d > 1e-6 * (1 + np.abs(np.nan_to_num(F0.values[j])))).sum())
    say("LOOKAHEAD_TEST 25 trades, inputs changed by later prices", bad); assert bad == 0
    try: VO["Big AI model's forecast (Chronos)"] = chronos_vote(base, g.d)
    except Exception as x: say("CHRONOS not run", str(x)[:200])
    for n, v in VO.items(): z = line("opinion", n, base, w0 * (1 + .5 * v)); yr = pd.DatetimeIndex(base.end).year; say(f"OPINION {n}", {f"{y0}-{y1}": dict(agree=[int(a.sum()), round(float(base.net[a].mean()), 3) if a.any() else None], against=[int(b.sum()), round(float(base.net[b].mean()), 3) if b.any() else None]) for y0, y1 in PERIODS for k in [(w0 > 0) & (yr >= y0) & (yr <= y1)] for a, b in [(k & (v > 0), k & (v < 0))]})
    # the sizes, the learning and the brain
    line("size", "Shares worked out again every month (the brain updates itself)", base, tp.size(base, CORE, monthly=True)[0]); recent = np.zeros(len(base)); e = base.end.values.astype("datetime64[ns]")
    for n in CORE:
        i = np.flatnonzero((base.name == n).values)
        for j in i: k = i[e[i] < base.t_in.values[j].astype("datetime64[ns]")][-40:]; recent[j] = base.net.values[k].sum() if len(k) >= 20 else 0
    line("size", "Learn from its mistakes: half size while a part's last 40 trades lost", base, w0 * np.where(recent < 0, .5, 1.0)); line("size", "Every trade the same size", base, (w0 > 0) * .75)
    ti0 = pd.DatetimeIndex(base.t_in); fbt, fbF, fbz = B.load(fb); ok = fbz["ok"]; big_x = pd.concat([F0, fbF[ok]], ignore_index=True)[list(F0.columns)].values.astype(float); y = np.r_[base.net.values, fbz["Y"][ok, 0]]; tin = np.r_[ti0.values.astype("datetime64[ns]"), fbt.t_in.values.astype("datetime64[ns]")[ok]]; ten = np.r_[e, fbz["end"][ok].astype("datetime64[ns]")]; nb = len(base); S = {}
    for nm, only in (("all", False), ("winners", True)):
        p = np.full(len(y), np.nan)
        for _, tr, te in MD.folds(tin, ten, range(2012, 2027)):
            tr = tr[np.isfinite(y[tr]) & ((y[tr] > 0) | (not only))]
            if len(tr) >= 300: p[te] = B.fit(big_x[tr], y[tr]).predict(big_x[te])
        S[nm] = p[:nb]; assert np.nanstd(S[nm]) > 1e-6, "the brain gives every trade the same score"
    yr0 = ti0.year.values
    def tiers(p, big):  # noqa: E306
        s = np.ones(nb)
        for yy in range(2013, 2027):
            ref = p[np.isfinite(p) & (yr0 >= yy - 2) & (yr0 < yy)]; k = np.isfinite(p) & (yr0 == yy)
            if len(ref) >= 100 and k.any(): s[k] = B.tier(p[k], ref, big)[0]
        return s
    k = np.isfinite(S["all"]); say("BRAIN rank correlation with the result", {f"{a}-{b}": round(float(pd.Series(S["all"][z]).corr(pd.Series(base.net.values[z]), method="spearman")), 3) for a, b in PERIODS for z in [k & (yr0 >= a) & (yr0 <= b)]}); s1 = tiers(S["all"], False)
    line("brain", "ML brain picks the lot of each trade, 0.5x to 1.5x", base, w0 * s1); line("brain", "2x and 3x size on its best 5% and 1%", base, w0 * tiers(S["all"], True)); line("brain", "ML brain must approve: its weakest third is not taken", base, w0 * (s1 > .5)); line("brain", "ML brain trained only on winning trades", base, w0 * tiers(S["winners"], False))
    # what the demo's losses taught (A645): half the lot against the trend, half the lot outside London and New York hours
    def lessons(F): return np.where((F.ema_h4_stack < 0) & (F.mom_5day < 0), .5, 1.0) * np.where((F.hour >= 10) & (F.hour < 20), 1.0, .5)  # noqa: E704
    line("demo lesson", "Both rules from the demo's losses: half size against the trend, half size outside London and New York hours", base, w0 * lessons(F0))
    # every setup, reel and course rule as one more part, total risk unchanged
    for n, q in play.items(): z = tp.book([base, q]); line("part", n, z, tp.size(z, [*CORE, n])[0], part=n)
    b5 = pd.concat([q for n, q in play.items() if n.startswith("Setup: ")]).sort_values("t_in", kind="stable"); cnt = pd.Series(ti0[w0 > 0].normalize()).value_counts().to_dict(); day_in = {}; keep = []; bt = {d: np.sort(v.values) for d, v in pd.Series(ti0[w0 > 0], index=ti0[w0 > 0].normalize()).groupby(level=0)}
    for t in pd.DatetimeIndex(b5.t_in): d = t.normalize(); had = int(np.searchsorted(bt.get(d, np.array([], "datetime64[ns]")), t.to_datetime64(), "right")) + day_in.get(d, 0); take = had < 5; keep.append(take); day_in[d] = day_in.get(d, 0) + take
    five = b5[keep].assign(name="Fill to 5"); z = tp.book([base, five]); w = tp.size(z, CORE)[0]; w[(z.name == "Fill to 5").values & (pd.DatetimeIndex(z.t_in).year >= 2013)] = .25; line("part", "At least 5 trades a day, up to 15: filled up with the bot's own setups at the smallest size", z, w, most=15, part="Fill to 5"); del cnt
    # everything together
    def together(tag, parts, asks, brain, grid, taught=False):  # noqa: E306
        src = {n: (tp.play({**tp.F, **P}[n], name=n, N=grid, way=-1) if grid > 1 else (base[base.name == n] if n in CORE else play[n])) for n in [*CORE, *parts]}; z = tp.book(list(src.values())); w = tp.size(z, [*CORE, *parts], total=.75 * (4 + len(parts)))[0]; mult = np.ones(len(z))
        if asks or taught:
            _, F, A = read(z); A = {n: v for n, v in A.items() if n in asks}
            if "Big AI model's forecast (Chronos)" in asks and "Big AI model's forecast (Chronos)" in VO: A["Big AI model's forecast (Chronos)"] = chronos_vote(z, g.d)
            mult = np.clip(1 + 1.5 * np.mean(list(A.values()), axis=0), .5, 1.5) if A else mult; mult = mult * lessons(F) if taught else mult
        r = line("together", tag, z, w * mult, most=15); r["at_100000"] = judge(z, w * mult, 100000.0, 15); say(f"TOGETHER ON $100,000 {tag}", r["at_100000"]); return z, w * mult
    ops, prt = list(VO), list(P); together("Everything: all setups, all opinions", prt, ops, True, 1); together("Everything with a grid of 3 on every signal", prt, ops, True, 3)
    low = [n for n in prt if n.startswith("Lower time frame")]; together("The four parts and the lower time frames, no grid", low, [], True, 1); together("The four parts and the lower time frames, grid of 3", low, [], True, 3); together("The four parts with all opinions", [], ops, True, 1)
    good = lambda kind: [n for n, z in LINES.items() if z["kind"] == kind and z.get("helps_first") and n in (*VO, *P)]  # noqa: E731
    go, gp = good("opinion"), good("part"); say("CHOSEN on 2013-2017 only", dict(opinions=go, parts=gp)); z, w = together("Only what helped in 2013 to 2017", gp, go, True, 1); together("Only what helped in 2013 to 2017, with both rules from the demo's losses", gp, go, True, 1, True); together("Only what helped in 2013 to 2017, with a grid of 3", gp, go, True, 3); z.assign(w=w).to_csv(out / "together-trades.csv", index=False); base.assign(w=w0).to_csv(out / "formula-trades.csv", index=False); tries = len(LINES); lt = luck_bar(223 + tries, tries)["best_t_by_luck"]
    for n, r in LINES.items():
        c = r["2018-2024"]; why = [s for bad, s in ((c["profit"] <= 0, "loses after costs"), ((c["pf"] or 0) < 1.1, "wins too small for its losses"), (c["good_years"] < 5, "too many losing years"), (c["worst_drop"] >= 1500, "drop too deep"), (c["t"] < lt, f"could be luck (t {c['t']}, needs {lt})")) if bad]; r["missed"] = why
    say("TRIES", dict(here=tries, all=223 + tries, luck=lt)); (out / "all_asks.json").write_text(json.dumps(LINES, indent=1, default=str))
    for n, r in sorted(LINES.items(), key=lambda i: -i[1]["2018-2024"]["per_drop"]): a, b, c = (r[p] for p in ("2013-2017", "2018-2024", "2025-2026")); say(f"TABLE {r['kind']} | {n}", [a["trades"], a["profit"], a["worst_drop"], b["trades"], b["real_wins"], b["tiny_wins"], b["losers"], b["profit"], b["worst_drop"], b["pf"], b["good_years"], b["t"], b["a_day"], b["a_week"], b["days_with_5"], b["most_a_day"], c["trades"], c["profit"], b["R"], b["R_drop"], r["missed"]])
    say("SECONDS", round(time.time() - t0))


if __name__ == "__main__":
    main(*sys.argv[1:])
