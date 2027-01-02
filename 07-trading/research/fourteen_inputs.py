"""A646, the inputs and the extra trades of the 14 rows. Plan first: research/fourteen-2027-01-01.md. Every number uses only minutes, hours and days that had closed before the entry.
Research only: no server, no orders."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

import fb_core as C
import fb_run as B

T = pd.Timedelta; V = Path(__file__).resolve().parent / "validation"; W5 = (5, 10, 20, 30, 60); FLOW0 = pd.Timestamp("2020-09-15")


def last(idx, ti):
    """Position of the last row whose time is before each entry, -1 if none."""
    return np.searchsorted(idx.values, pd.DatetimeIndex(ti).values, "left") - 1


def pick(S, k):
    a = np.asarray(S, float); return np.where(k >= 0, a[np.maximum(k, 0)], np.nan)


# ------------------------------------------------------------------ 6. price formulas of the public sets
def factors(o, h, l, c, v):
    """Alpha158 style, written from the published definitions, plus six of the 101 that need only one market. Names starting with s_ point up or down and get turned to the trade's side."""
    x = {}; r = (h - l).replace(0, np.nan); x["s_kmid"] = (c - o) / o; x["klen"] = (h - l) / o; x["s_kmid2"] = (c - o) / r; x["s_kshadow"] = (np.minimum(o, c) - l - h + np.maximum(o, c)) / r; x["s_ksft"] = (2 * c - h - l) / o; d = c.diff(); lc = c.shift(); up, dn = d.clip(lower=0), (-d).clip(lower=0); ret = (c / lc - 1); lv = np.log1p(v); dv = v.diff(); vu, vd = dv.clip(lower=0), (-dv).clip(lower=0)
    for n in W5:
        R = lambda z: z.rolling(n)  # noqa: E731,B023
        t = pd.Series(np.arange(len(c), dtype=float), index=c.index); mt, mc = R(t).mean(), R(c).mean(); cov = R(t * c).mean() - mt * mc; vt = (n * n - 1) / 12; b = cov / vt; rs = cov ** 2 / (vt * R(c).var(ddof=0)).replace(0, np.nan)
        x[f"s_roc{n}"] = c / c.shift(n) - 1; x[f"s_ma{n}"] = c / mc - 1; x[f"std{n}"] = R(c).std() / c; x[f"s_beta{n}"] = b / c; x[f"rsqr{n}"] = rs; x[f"s_resi{n}"] = (c - (mc + b * (n - 1) / 2)) / c; hh, ll = R(h).max(), R(l).min(); x[f"s_max{n}"] = hh / c - 1; x[f"s_min{n}"] = ll / c - 1
        x[f"s_qtlu{n}"] = R(c).quantile(.8) / c - 1; x[f"s_qtld{n}"] = R(c).quantile(.2) / c - 1; x[f"s_rank{n}"] = R(c).rank(pct=True) - .5; x[f"s_rsv{n}"] = (c - ll) / (hh - ll).replace(0, np.nan) - .5; x[f"s_cntd{n}"] = R((d > 0) * 1.0).mean() - R((d < 0) * 1.0).mean(); sd = (R(up).sum() + R(dn).sum()).replace(0, np.nan); x[f"s_sumd{n}"] = (R(up).sum() - R(dn).sum()) / sd
        x[f"s_corr{n}"] = R(c).corr(lv); x[f"s_cord{n}"] = R(ret).corr(np.log(v / v.shift()).replace([np.inf, -np.inf], np.nan)); x[f"vma{n}"] = R(v).mean() / v.replace(0, np.nan); x[f"vstd{n}"] = R(v).std() / v.replace(0, np.nan); aw = ret.abs() * v; x[f"wvma{n}"] = R(aw).std() / R(aw).mean().replace(0, np.nan); x[f"vsumd{n}"] = (R(vu).sum() - R(vd).sum()) / (R(vu).sum() + R(vd).sum()).replace(0, np.nan)
        ix = lambda q: q.rolling(n).apply(np.argmax, raw=True) / n  # noqa: E731,B023
        x[f"s_imxd{n}"] = ix(h) - ix(-l)
    x["s_a6"] = -o.rolling(10).corr(v); x["s_a12"] = np.sign(dv) * -d / c; x["s_a53"] = -(((c - l) - (h - c)) / (c - l).replace(0, np.nan)).diff(9); x["s_a54"] = -((l - c) * o ** 5) / ((l - h).replace(0, np.nan) * c ** 5); x["s_a101"] = (c - o) / (r + .001); x["s_a41"] = (np.sqrt(h * l) - (h + l + c) / 3) / c
    return pd.DataFrame(x, index=c.index).replace([np.inf, -np.inf], np.nan)


def factor_inputs(m, h1, ti, s):
    d = m.resample("1D").agg(dict(open="first", high="max", low="min", close="last", vol="sum")).dropna(); d = d[d.index.weekday < 5]; out = {}
    for tag, b, step in (("d", d, T("1D")), ("h", h1, T("1h"))):
        F = factors(b.open, b.high, b.low, b.close, b.vol); k = np.searchsorted((b.index + step).values, pd.DatetimeIndex(ti).values, "right") - 1
        for c in F: out[f"{tag}_{c}"] = pick(F[c], k) * (s if c.startswith("s_") else 1)
    return pd.DataFrame(out)


# ------------------------------------------------------------------ 7. the 24-hour forecast, year by year
def day_ahead(h1, years=range(2011, 2027)):
    """quant_daily.p_up_24h's own model and inputs; each year only hours whose 24-hour answer was known before the year began. -> chance at the close of each hour, its time, how often it was right"""
    import forecast_bench as FB
    import lightgbm as lgb
    X = FB.features(h1); c = h1.close.values; y = np.r_[c[24:] > c[:-24], np.zeros(24)].astype(float); end = h1.index + T("1h"); p = np.full(len(h1), np.nan); yr = h1.index.year.values; known = np.r_[h1.index.values[24:] + np.timedelta64(1, "h"), np.full(24, np.datetime64("2100-01-01"))]
    for a in years:
        tr = np.flatnonzero(known < np.datetime64(f"{a}-01-01")); tr = tr[tr >= 250][-60000:]; te = np.flatnonzero(yr == a)
        if len(tr) < 3000 or not len(te): continue
        g = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=300, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=0, deterministic=True, force_row_wise=True, verbose=-1); p[te] = g.fit(X.values[tr], y[tr].astype(int)).predict_proba(X.values[te])[:, 1]
    hit = {}
    for a, b in ((2013, 2017), (2018, 2024), (2025, 2026)): k = np.isfinite(p) & (yr >= a) & (yr <= b) & (known < np.datetime64("2099-01-01")); hit[f"{a}-{b}"] = dict(hours=int(k.sum()), right=round(float(((p[k] > .5) == (y[k] > 0)).mean()), 3) if k.any() else None, gold_rose=round(float(y[k].mean()), 3) if k.any() else None)
    return pd.Series(p, index=end), hit


# ------------------------------------------------------------------ 8. order flow, footprint and heatmap from real gold trades
def real_flow(folder, ti, s, min_oz=5.0):
    """Aggressor volume of tokenised gold (spot and perpetuals together, ounces). Everything in minutes before the entry."""
    ti = pd.DatetimeIndex(ti); n = len(ti); L = []; out = {c: np.full(n, np.nan) for c in ("rf_60", "rf_240", "rf_1440", "rf_rvol", "rf_div", "fp_ahead", "fp_behind", "hm_ahead", "hm_behind", "book")}; cover = {}
    for f in sorted(Path(folder).glob("*perp.parquet")) + [Path(folder) / "paxg.parquet"]:
        if f.exists(): d = pd.read_parquet(f); d["x"] = np.log(d.close); L.append(d); cover[f.stem] = [str(d.index[0]), str(d.index[-1])]
    if L:
        for j in np.flatnonzero((ti >= FLOW0)):
            t = ti[j].to_datetime64(); net = {60: 0., 240: 0., 1440: 0.}; tot = dict(net); base = 0.0; fa = fb = fta = ftb = ha = hb = 0.0; mv = 0.0
            for d in L:
                ix = d.index.values; k = np.searchsorted(ix, t, "left")
                if k < 60 or t - ix[k - 1] > np.timedelta64(3, "h"): continue
                v, b, x = d.vol.values, d.buy.values, d.x.values; i5 = np.searchsorted(ix, t - np.timedelta64(5, "D")); dl = 2 * b[i5:k] - v[i5:k]; vv = v[i5:k]; age = (t - ix[i5:k]) / np.timedelta64(1, "m"); rel = s[j] * (x[i5:k] - x[k - 1])
                for w in net: q = age <= w; net[w] += dl[q].sum(); tot[w] += vv[q].sum()
                base += vv.sum(); q = age <= 1440; A, Z = q & (rel > 0) & (rel <= .003), q & (rel <= 0) & (rel >= -.003); fa += dl[A].sum(); fta += vv[A].sum(); fb += dl[Z].sum(); ftb += vv[Z].sum(); ha += vv[(rel > 0) & (rel <= .005)].sum(); hb += vv[(rel <= 0) & (rel >= -.005)].sum(); mv = rel[np.searchsorted(-age, -240.0)] if len(rel) else 0.0
            for w in net: out[f"rf_{w}"][j] = s[j] * net[w] / tot[w] if tot[w] >= min_oz else np.nan
            if base > 0: out["rf_rvol"][j] = np.log((tot[60] + 1e-9) / (base / 120) + 1e-3); out["hm_ahead"][j], out["hm_behind"][j] = ha / base, hb / base
            if fta + ftb >= min_oz: out["fp_ahead"][j], out["fp_behind"][j] = s[j] * fa / (fta + 1e-9), s[j] * fb / (ftb + 1e-9)
            z = out["rf_240"][j]; out["rf_div"][j] = float(np.sign(z) * (1 if np.sign(z) == np.sign(-mv) else -1)) if np.isfinite(z) else np.nan      # + = the buyers and the price moved the same way, on the trade's side
    for f in sorted(Path(folder).glob("book_*.parquet")):
        d = pd.read_parquet(f); k = last(d.index, ti); ok = (k >= 0) & (ti.values - d.index.values[np.maximum(k, 0)] < np.timedelta64(60, "m")); v = s * pick((d.b - d.a) / (d.b + d.a), k); out["book"] = np.where(ok & ~np.isfinite(out["book"]), v, out["book"]); cover[f.stem] = [str(d.index[0]), str(d.index[-1]), int(ok.sum())]
    return pd.DataFrame(out), cover


# ------------------------------------------------------------------ 11, 12. Greeks;  13. parity;  14. no-arbitrage
def greeks(m, ext, ti, s, price, risk):
    d = m.close.resample("1D").last().dropna(); d = d[d.index.weekday < 5]; day = pd.DatetimeIndex(ti).normalize(); k = np.searchsorted(d.index.values, day.values, "left") - 1; at = lambda c, back=0: pick(ext[c].dropna(), np.searchsorted(ext[c].dropna().index.values, day.values, "left") - 1 - back)  # noqa: E731
    iv = at("gvz") / 100; r = at("us2") / 100; S0 = pick(d, k - 21); tt = 21 / 252; x = iv * np.sqrt(tt); d1 = (np.log(price / S0) + (r + iv ** 2 / 2) * tt) / x; lr = np.log(d).diff(); rv = pick(lr.rolling(5).apply(lambda z: np.sqrt((z ** 2).mean()), raw=True) * np.sqrt(252), k); sd1 = price * iv / np.sqrt(252); ret5 = pick(np.log(d / d.shift(5)), k); first = (.5 * risk + .5) / sd1
    return pd.DataFrame(dict(g_delta=s * (2 * norm.cdf(d1) - 1), g_gamma_at=norm.pdf(d1), g_vega=s * np.sign(ret5) * (at("gvz") - at("gvz", 5)), g_gamma_rent=(rv / iv) ** 2 - 1, g_theta_first=2 * (1 - norm.cdf(first)) - .5, g_risk_in_sd=risk / sd1, g_iv=iv, g_theta_day=-price * iv * norm.pdf(d1) / (2 * np.sqrt(tt)) / 252 / risk))


def parity_gap(m, gc_daily, ti, s):
    """Forward (gold future at its settlement, 13:30 New York = 20:30 on this clock) against spot in that minute, and how far it stands from its own last 20 days."""
    g = gc_daily.close.dropna(); t = g.index + T("20h29min"); k = m.index.get_indexer(t, method="ffill"); ok = (k >= 0) & (np.abs(t.values - m.index.values[np.maximum(k, 0)]) < np.timedelta64(30, "m")); b = pd.Series(np.log(g.values[ok] / m.close.values[k[ok]]), index=(t[ok] + T("31min"))); b = b[b.abs() < .03]; z = (b - b.rolling(20).median().shift()) / (b.rolling(60).std().shift() + 1e-6); j = last(b.index, ti); fresh = (j >= 0) & (pd.DatetimeIndex(ti).values - b.index.values[np.maximum(j, 0)] < np.timedelta64(5, "D"))
    return pd.DataFrame(dict(p_gap=s * np.where(fresh, pick(b, j), np.nan), p_z=s * np.where(fresh, pick(z, j), np.nan))), dict(days=len(b), first=str(b.index[0]), median_gap_pct=round(float(b.median() * 100), 3), usual_swing_pct=round(float(b.std() * 100), 3))


def cross(h1, fx_dir):
    """Gold in dollars against gold in euros, pounds and yen times the exchange rate, on the same hourly closes."""
    c = h1.close.copy(); c.index = c.index + T("1h"); G = {}
    for a, f, mul in (("XAUEUR", "EURUSD", True), ("XAUGBP", "GBPUSD", True), ("XAUJPY", "USDJPY", False)):
        try: x, y = B.fx(fx_dir, a), B.fx(fx_dir, f)
        except ValueError: continue
        z = pd.concat([x, y], axis=1, join="inner").dropna(); v = z.iloc[:, 0] * z.iloc[:, 1] if mul else z.iloc[:, 0] / z.iloc[:, 1]; v.index = v.index + T("1h"); G[a] = np.log(c / v.reindex(c.index))
    gap = pd.DataFrame(G, index=c.index).median(axis=1).where(lambda q: q.abs() < .01); sd = gap.rolling(240, min_periods=60).std().shift(); return gap, (gap - gap.rolling(240, min_periods=60).median().shift()) / sd


def arb_trades(tp, gap, z, lim=3.0):
    """Trade back to the fair price: gap over 3 swings and over $0.60 an ounce. In at the next minute, stop 1.5 hourly ranges, out after 4 hours if in profit."""
    h = C.hourly(tp.m); tr = pd.concat([h.high - h.low, (h.high - h.close.shift()).abs(), (h.low - h.close.shift()).abs()], axis=1).max(axis=1).rolling(14).mean(); tr.index = tr.index + T("1h"); k = (z.abs() > lim) & (z.abs().shift() <= lim) & ((gap * h.close.values).abs() > .6); t = z.index[k.fillna(False).values]; g = tp.g; a = np.minimum(g.at(t.values), g.last); d = np.maximum(1.5 * tr.reindex(t).values, 1.5); ok = np.isfinite(d) & (a < g.last - 300)
    return pd.DataFrame(dict(a=a, s=-np.sign(z[t].values).astype(int), dist=d, stop=np.nan, x=np.minimum(g.at((t + T("4h")).values), g.last)))[ok]


# ------------------------------------------------------------------ 1. MSNR;  9. top bots;  4. the hedge
def msnr_signals(tp):
    """Every MSNR setup that the demo does not run, filled the way the bot fills it."""
    import best_combo_gold as BC
    import ea_order as EO
    import live_gates as LG
    import msnr_gold_robust as MR
    m1 = tp.m[["open", "high", "low", "close"]]; gs, ge = LG.gates(m1, extended=True); demo = {("fresh_v", "long", t) for t in ("1h", "2h", "4h")} | {("fresh_v", "short", "2h"), ("qm", "long", "1h"), ("qm", "long", "4h"), ("qm", "short", "1h")}; out = {}; old = EO.zones

    def zones(d, setup, *a, **k):
        if setup != "eq_sweep": return old(d, setup, *a, **k)
        z = MR.filt(BC.SETUPS[setup](d, k=2, storyline_on=False), d, d, True, None); z = sorted({q.known_at: q for q in z}.values(), key=lambda q: q.known_at); return np.array([q.known_at for q in z], np.int64), np.array([q.top for q in z], float), np.array([q.stop for q in z], float)
    EO.zones = zones
    try:
        for setup, tfs in (("fresh_v", ("15min", "1h", "2h", "4h", "6h", "12h", "1D")), ("qm", ("15min", "1h", "2h", "4h", "6h", "12h", "1D")), ("eq_sweep", ("1h", "2h", "4h"))):
            for side in ("long", "short"):
                for tf in tfs:
                    if (setup, side, tf) in demo: continue
                    try: t = LG.run(m1, gs, ge, setup, side, tf, spread=LG.SPREAD, cost=0.0)
                    except (ValueError, IndexError) as x: print("MSNR", setup, side, tf, "no trades:", x, flush=True); continue
                    if len(t): out[f"MSNR {setup} {'buys' if side == 'long' else 'sells'} {tf}"] = t.assign(hold=EO.PARAMS[tf][1] * T(tf))
    finally: EO.zones = old
    return out


def as_part(tp, t, spread=.2):
    """Trade list -> signals for the engine: in at the order's own price, stop where the list has it."""
    g = tp.g; t = t[(t.t_in >= tp.m.index[0]) & (t.t_in <= tp.m.index[-1]) & ((t.entry - t.stop).abs() >= 1.5)]; s = t.side.values if pd.api.types.is_numeric_dtype(t.side) else np.where(t.side == "buy", 1, -1); a = np.minimum(g.at(t.t_in.values), g.last); e = t.entry.values.astype(float); opn = g.o[a] + np.where(s > 0, spread, 0.0); wait = np.abs(e - opn) > .05; x = g.at((t.t_in + t.hold).values) if "hold" in t else np.maximum(g.at(t.t_out.values) + 1, a + 1)
    return pd.DataFrame(dict(a=a, s=s.astype(int), dist=np.abs(t.entry - t.stop).values.astype(float), stop=np.nan, x=np.minimum(np.maximum(x, a + 1), g.last), px=np.where(wait, e + np.where(s > 0, tp.sp[a] - spread, 0.0), np.nan)))


def top_bots(tp):
    rd = lambda n: pd.read_csv(V / f"{n}.csv", parse_dates=["t_in", "t_out"])  # noqa: E731
    return {f"Top bots: {n}": as_part(tp, q) for f in ("gr-rebuild2-trades", "gr-style-walkforward-trades", "best-bots-ideas-walkforward-trades") for n, q in rd(f).groupby("name")}


def first_half_risk(g, sp, a, ent, R):
    """First minute in which gold has moved half a risk either way from the entry (buy side pays the spread). -> minute, +1 up or -1 down (0: never)"""
    hit = np.full(len(a), -1, np.int64); w = np.zeros(len(a), np.int64)
    for j in range(len(a)):
        i = a[j]
        while i < g.last:
            e = min(i + 600, g.last); u = np.flatnonzero(g.h[i:e] + sp[i:e] >= ent[j] + .5 * R[j]); d = np.flatnonzero(g.l[i:e] <= ent[j] - .5 * R[j]); k = [x for x in ((u[0], 1) if len(u) else None, (d[0], -1) if len(d) else None) if x]
            if k: (q, w[j]) = min(k); hit[j] = i + q; break
            i = e
    return hit, w
