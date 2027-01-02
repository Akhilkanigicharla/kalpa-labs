"""A646: the 14 left-out rows, each beside the four-part formula with Akhil's exact stop steps, then one brain trained again with all of them. Plan and marks first: research/fourteen-2027-01-01.md.
Usage: fourteen.py prep FB_DIR M1_VOL.parquet FX_DIR OUTSIDE.csv MACRO.csv GC_DAILY.csv FLOW_DIR KRONOS.csv OUT | tabicl PREP OUT | test (the same arguments as prep) TABICL.npz MODEL.csv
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
import all_asks as A  # noqa: E402
import fb_core as C  # noqa: E402
import fb_run as B  # noqa: E402
import fourteen_inputs as I  # noqa: E402
import gq_models as MD  # noqa: E402
from learn.luckbar import luck_bar  # noqa: E402

say = A.say; CORE = A.CORE; PER = A.PERIODS; BEFORE = 344; RELEASE = pd.Timestamp("2025-09-09"); YEARS = range(2012, 2027); rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index()  # noqa: E731
GROUPS = {"forecasts (rows 2 and 7)": ("k_", "f24"), "real order flow (8)": ("rf_", "fp_", "hm_", "book"), "Greeks (11, 12)": ("g_",), "parity and no-arbitrage (13, 14)": ("p_", "a_"), "price formulas (6)": ("d_", "h_")}


class World:
    def __init__(self, fb, price, fx_dir, ext, macro, gc, flow, kron):
        m = B.prices(price); self.ext = rd(ext); self.tp = A.Test(m, self.ext, rd(macro).ry); A.DAYS = self.tp.g.days; self.m, self.fx, self.macro, self.fb, self.flow = m, fx_dir, macro, fb, flow; self.h1 = C.hourly(m); self.F24, hit = I.day_ahead(self.h1); say("DAY-AHEAD forecast, each year trained on earlier hours", hit)
        self.k = rd(kron) if Path(kron).exists() else None; self.gc = rd(gc); self.gap, self.gz = I.cross(self.h1, fx_dir); g = self.gap.dropna(); usd = (g * self.h1.close.values[-len(self.gap):][self.gap.notna().values]).abs(); say("NO-ARBITRAGE gap, dollars against the other currencies", dict(hours=len(g), middle_dollars=round(float(usd.median()), 2), over_60_cents=round(float((usd > .6).mean()), 4), over_2_dollars=round(float((usd > 2).mean()), 4)))

    def new(self, ti, s, price, risk, tell=False):
        """Every new input at each entry, turned to the trade's side."""
        ti = pd.DatetimeIndex(ti); s = np.asarray(s, float); N = {}; day = ti.normalize()
        if self.k is not None: j = self.k.index.get_indexer(day); N["k_up"] = np.where(j >= 0, s * (self.k.p.values[np.maximum(j, 0)] - .5), np.nan); N["k_move"] = np.where(j >= 0, s * self.k.move.values[np.maximum(j, 0)], np.nan)
        k = np.searchsorted(self.F24.index.values, ti.values, "right") - 1; N["f24"] = s * (I.pick(self.F24, k) - .5); R, cover = I.real_flow(self.flow, ti, s); P, info = I.parity_gap(self.m, self.gc, ti, s); j = np.searchsorted(self.gap.index.values, ti.values, "right") - 1; N["a_gap"], N["a_z"] = s * I.pick(self.gap, j), s * I.pick(self.gz, j)
        if tell: say("REAL FLOW files", cover); say("PARITY future against spot", info)
        return pd.concat([pd.DataFrame(N), R, P, I.greeks(self.m, self.ext, ti, s, np.asarray(price, float), np.asarray(risk, float)), I.factor_inputs(self.m, self.h1, ti, s)], axis=1).replace([np.inf, -np.inf], np.nan).astype(float)

    def read(self, q, tell=False):
        c = A.ctx_for(q, self.fx, self.macro); F = C.inputs(self.m, self.h1, q.t_in, q.side.values, q.risk_px.values, c); return F, self.new(q.t_in, q.side.values, self.tp.g.o[self.tp.g.at(pd.DatetimeIndex(q.t_in).values)], q.risk_px.values, tell)


def prep(*a):
    *a, out = a; out = Path(out); out.mkdir(parents=True, exist_ok=True); w = World(*a); tp = w.tp; base = tp.book([tp.play(tp.F[n], name=n) for n in CORE]); base["w0"], _ = tp.size(base, CORE); F, N = w.read(base, True); rng = np.random.default_rng(5); bad = 0; real = w.m
    for j in rng.choice(np.flatnonzero((base.t_in >= "2021-03-01") & (base.w0 > 0)), 12, replace=False):             # nothing from the entry minute on may change a new input
        ti = pd.Timestamp(base.t_in[j]); z = real[(real.index >= ti - pd.Timedelta("400D")) & (real.index < ti + pd.Timedelta("2D"))].copy(); k = z.index >= ti; z.loc[k] = z.loc[k].values * rng.uniform(.8, 1.2, (int(k.sum()), 5)); h = C.hourly(z); pr = [w.tp.g.o[w.tp.g.at(np.array([ti.to_datetime64()]))[0]]]; y = pd.concat([I.greeks(z, w.ext, [ti], base.side.values[[j]], np.array(pr), base.risk_px.values[[j]]), I.factor_inputs(z, h, [ti], base.side.values[[j]])], axis=1); bad += int(sum(abs(np.nan_to_num(y[c][0], nan=-9) - np.nan_to_num(N[c][j], nan=-9)) > 1e-4 * (1 + abs(np.nan_to_num(N[c][j]))) for c in y))
    say("LOOKAHEAD_TEST 12 trades, new inputs changed by later prices", bad); assert bad == 0
    t, fF, z = B.load(w.fb); ok = z["ok"]; t = t[ok].reset_index(drop=True); fN = w.new(t.t_in, t.side.values, t.entry.values, t.risk_px.values); cols = list(F.columns); base.to_parquet(out / "base.parquet"); pd.concat([F, N], axis=1).to_parquet(out / "inputs.parquet"); pd.concat([fF[ok].reset_index(drop=True)[cols], fN], axis=1).to_parquet(out / "train.parquet")
    np.savez(out / "y.npz", y=np.r_[base.net.values, z["Y"][ok, 0]], tin=np.r_[base.t_in.values.astype("datetime64[ns]"), t.t_in.values.astype("datetime64[ns]")], end=np.r_[base.end.values.astype("datetime64[ns]"), z["end"][ok].astype("datetime64[ns]")]); say("PREP", dict(formula_trades=len(base), training_trades=len(t), old_inputs=len(cols), new_inputs=len(N.columns), filled={c: round(float(N[c].notna().mean()), 2) for c in N if not c.startswith(("d_", "h_"))}))


def rows(pr):
    pr = Path(pr); q, X, T, z = pd.read_parquet(pr / "base.parquet"), pd.read_parquet(pr / "inputs.parquet"), pd.read_parquet(pr / "train.parquet"), np.load(pr / "y.npz"); return q, X, pd.concat([X, T], ignore_index=True), z["y"], z["tin"], z["end"]


def tabicl(pr, out):
    """TabICL in the brain's place: every year the last 6,000 trades that had closed are its examples."""
    q, X, All, y, tin, end = rows(pr); nb = len(q); cols = [c for c in All if not c.startswith(("d_", "h_"))]; V = All[cols].values.astype(float); p = np.full(nb, np.nan); t0 = time.time(); Yc = np.clip(y, *MD.CLIP)[:, None]
    for yy, tr, te in MD.folds(tin, end, YEARS):
        te = te[te < nb]; tr = tr[np.isfinite(y[tr])]; tr = tr[np.argsort(tin[tr], kind="stable")]
        if len(tr) < 300 or not len(te): continue
        p[te] = MD.tabicl(V, Yc, None, tr, te, None, cap=6000)[:, 0]; Path(out).mkdir(parents=True, exist_ok=True); np.savez(Path(out) / "tabicl.npz", p=p); print("TABICL year", yy, round(time.time() - t0), "s", flush=True)


def test(*a):
    *a, pr, out, tab, mod = a; out = Path(out); out.mkdir(parents=True, exist_ok=True); t0 = time.time(); w = World(*a); tp, g = w.tp, w.tp.g; q, X, All, y, tin, tend = rows(pr); nb = len(q); base = q.drop(columns="w0"); w0 = q.w0.values; yr = pd.DatetimeIndex(q.end).year.values; ti = pd.DatetimeIndex(q.t_in); LINES = {}

    def line(row, name, z, wt, part=None, ref="FORMULA", first="2013-2017", after="2018-2024", most=10):
        r = A.judge(z, wt, most=most); r["row"], r["name"] = row, name; zy = pd.DatetimeIndex(z.end).year
        if part is not None: k = np.isin(z.name.values, part); r["own"] = {f"{a}-{b}": [int(u.sum()), int((z.net[u] >= .25).sum()), int(((z.net[u] > 0) & (z.net[u] < .25)).sum()), int((z.net[u] <= 0).sum()), round(float(z.net[u].sum()), 1)] for a, b in PER for u in [k & (wt > 0) & (zy >= a) & (zy <= b)]}
        if ref in LINES: f = LINES[ref]; r["helps"] = [r[first]["per_drop"] > f[first]["per_drop"], r[after]["per_drop"] > f[after]["per_drop"]]; r["adds"] = [round(r[p]["profit"] - f[p]["profit"]) for p in (first, after)]; r["periods"] = [first, after]
        r["at_100000"] = {p: [v[c] for c in ("trades", "real_wins", "tiny_wins", "losers", "profit", "worst_drop")] for p, v in A.judge(z, wt, 100000.0, most).items()}; LINES[name] = r; say(f"LINE {row} | {name}", r); return r

    def opinion(row, name, v, since=None):
        v = np.sign(np.nan_to_num(np.asarray(v, float))); k0 = w0 > 0; say(f"OPINION {row} | {name}", {f"{a}-{b}": dict(agree=[int(u.sum()), int((q.net[u] >= .25).sum()), int((q.net[u] <= 0).sum()), round(float(q.net[u].mean()), 3) if u.any() else None], against=[int(x.sum()), int((q.net[x] >= .25).sum()), int((q.net[x] <= 0).sum()), round(float(q.net[x].mean()), 3) if x.any() else None]) for a, b in PER for k in [k0 & (yr >= a) & (yr <= b)] for u, x in [(k & (v > 0), k & (v < 0))]})
        if since is None: return line(row, name, base, w0 * (1 + .5 * v))
        f = f"FORMULA since {since:%b %Y}"; on = np.asarray(ti >= since)
        if f not in LINES: line(0, f, base, w0 * on)
        return line(row, name, base, w0 * on * (1 + .5 * v), ref=f, first="2018-2024", after="2025-2026")
    line(0, "FORMULA", base, w0); line(0, "The formula from 9 September 2025 (Kronos' clean test)", base, w0 * (ti >= RELEASE))
    # 1, 9 and 14: more parts
    P = {n: I.as_part(tp, t).assign(name=n) for n, t in I.msnr_signals(tp).items()} | {n: f.assign(name=n) for n, f in I.top_bots(tp).items()}; P["No-arbitrage: back to the fair price"] = I.arb_trades(tp, w.gap, w.gz).assign(name="No-arbitrage: back to the fair price"); P = {n: f for n, f in P.items() if len(f) >= 20}; say("PARTS", {n: len(f) for n, f in P.items()}); play = {n: tp.play(f, name=n) for n, f in P.items()}; rowof = lambda n: 1 if n.startswith("MSNR") else 9 if n.startswith("Top") else 14  # noqa: E731
    for n, z in play.items(): b = tp.book([base, z]); line(rowof(n), n, b, tp.size(b, [*CORE, n])[0], part=[n])
    for r, n in ((1, "MSNR, all of them as one part"), (9, "Top bots, all of them as one part")): z = pd.concat([v for k, v in play.items() if rowof(k) == r]).assign(name=n); b = tp.book([base, z]); line(r, n, b, tp.size(b, [*CORE, n])[0], part=[n], most=15)
    # 2, 7, 8, 11 to 14: opinions
    v = lambda c: X[c].values if c in X else np.full(nb, np.nan); sg = lambda *c: np.sign(sum(np.sign(np.nan_to_num(v(x))) for x in c))  # noqa: E731
    if "k_up" in X: opinion(2, "Kronos' forecast for the day", v("k_up")); line(2, "Kronos, clean test after its release", base, w0 * (ti >= RELEASE) * (1 + .5 * np.sign(np.nan_to_num(v("k_up")))), ref="The formula from 9 September 2025 (Kronos' clean test)", first="2025-2026", after="2025-2026")
    opinion(7, "24-hour forecast", v("f24")); S = I.FLOW0
    for n, o in (("Real order flow, 1, 4 and 24 hours", sg("rf_60", "rf_240", "rf_1440")), ("Real footprint, buyers behind and sellers ahead", np.sign(np.nan_to_num(v("fp_ahead") + v("fp_behind")))), ("Real heatmap, less volume ahead than behind", np.sign(np.nan_to_num(v("hm_behind") - v("hm_ahead")))), ("All three together", sg("rf_240", "fp_behind") + 0 * S.year)): opinion(8, n, o, S)
    if X.book.notna().sum() >= 30: opinion(8, "Real waiting orders within 1%", v("book"), pd.Timestamp(ti[X.book.notna().values].min()).normalize())
    opinion(11, "Delta of the one-month option", np.where(np.abs(v("g_delta")) > .2, v("g_delta"), 0)); opinion(11, "Vega", v("g_vega")); opinion(11, "Delta and vega together", sg("g_delta", "g_vega")); opinion(12, "Gamma", v("g_gamma_rent")); opinion(12, "Theta", v("g_theta_first")); opinion(12, "Gamma and theta together", sg("g_gamma_rent", "g_theta_first"))
    opinion(13, "Put-call parity: future against spot", np.where(np.abs(v("p_z")) > .5, v("p_z"), 0)); opinion(14, "No-arbitrage: dollars against euros, pounds and yen", np.where(np.abs(v("a_z")) > 1, -v("a_z"), 0))
    # 4: the hedge. Every order has its own stop and his steps; the lots are cut so that all of them together risk one normal trade
    a0 = g.at(ti.values); s0 = q.side.values.astype(int); R0 = q.risk_px.values; ent = g.o[a0] + np.where(s0 > 0, tp.sp[a0], 0.0); xs = np.zeros(nb, np.int64)
    for n in CORE: f = tp.F[n].drop_duplicates("a").set_index("a").x; k = (q.name == n).values; xs[k] = f.reindex(a0[k]).values
    hit, way = I.first_half_risk(g, tp.sp, a0, ent, R0); k4 = (way != 0) & (w0 > 0); mid = ent + way * .5 * R0; on = w0 > 0; nm = q.name.values
    def leg(a, s, d, x, share, part, tag, px=None):  # noqa: E306
        f = pd.DataFrame(dict(a=a, s=s, dist=d, stop=np.nan, x=np.maximum(x, a + 1), px=np.nan if px is None else px, name=np.arange(len(a)))); z = tp.play(f, one=False); i = z.name.values.astype(int); return z.assign(sh=np.asarray(share)[i], name=[f"{n} {tag}" for n in np.asarray(part)[i]])      # the bot's limits for each setup count every kind of order by itself
    def legs(L):
        z = pd.concat(L).sort_values(["t_in", "name"], kind="stable").reset_index(drop=True); return z.drop(columns="sh"), z.sh.values
    own = lambda sh: leg(a0[on], s0[on], R0[on], xs[on], w0[on] * sh, nm[on], "own side"); other = lambda sh: leg(a0[on], -s0[on], R0[on], xs[on], w0[on] * sh, nm[on], "other side")  # noqa: E731
    line(4, "Hedge, equal lots", *legs([own(.5), other(.5)]), most=15); right = way[k4]; spx = tp.sp[hit[k4]]
    line(4, "Hedge, then a 4x order on the side that is right", *legs([own(1 / 6), other(1 / 6), leg(hit[k4], right, R0[k4], np.maximum(xs[k4], hit[k4] + 1), w0[k4] * 4 / 6, nm[k4], "4x", mid[k4])]), most=15)
    line(4, "Hedge, then a 4x order on the side that is wrong, with a stop", *legs([own(1 / 4), other(1 / 4), leg(hit[k4], -right, .5 * R0[k4], np.maximum(xs[k4], hit[k4] + 1), w0[k4] * 2 / 4, nm[k4], "4x", mid[k4] + np.where(right < 0, spx, -spx))]), most=15)      # 4 times the lot with half the stop distance = twice the risk of one side
    # 5: martingale
    o = np.argsort(q.end.values, kind="stable"); o = o[w0[o] > 0]; st = np.zeros(len(o) + 1, int)
    for i, j in enumerate(o): st[i + 1] = st[i] + 1 if q.net.values[j] <= 0 else 0
    lost = st[np.searchsorted(q.end.values[o], q.t_in.values, "left")]; line(5, "Martingale inside his limit: 0.25x, doubled after each loser up to 1x", base, w0 * np.array([.25, .5, 1.0])[np.minimum(lost, 2)]); line(5, "The reverse: 1x after a win, halved after each loser down to 0.25x", base, w0 * np.array([1.0, .5, .25])[np.minimum(lost, 2)]); dead = {}
    for y0 in range(2013, 2026):
        eq = 10000.0; k = 0; top = 1
        for j in o[yr[o] >= y0]:
            eq += 50 * 2 ** k * w0[j] * q.net.values[j]; k = 0 if q.net.values[j] > 0 else k + 1; top = max(top, 2 ** k)
            if eq <= 0: break
        dead[y0] = [str(q.end[j])[:10] if eq <= 0 else f"alive, ${eq:,.0f}", top]
    say("MARTINGALE with no cap, $10,000 from each January: the day it is empty, biggest lot against the first", dead)
    # 6: the decay scan
    fade = np.zeros(nb)
    for n in CORE:
        i = np.flatnonzero((q.name == n).values); e = q.end.values[i]
        for j in i: k = i[e < q.t_in.values[j]]; fade[j] = -1 if len(k) >= 100 and q.net.values[k[-50:]].mean() < .5 * max(q.net.values[k].mean(), 0) else 0
    opinion(6, "Decay scan: half size while a part is fading", fade)
    # 10: the language model; 3: TabICL; 6 and the final brain: trained again
    def tiers(p):
        s = np.ones(nb); yy = ti.year.values
        for u in range(2013, 2027):
            r = p[np.isfinite(p) & (yy >= u - 2) & (yy < u)]; k = np.isfinite(p) & (yy == u)
            if len(r) >= 100 and k.any(): s[k] = B.tier(p[k], r, False)[0]
        return s
    rank = lambda p: {f"{a}-{b}": round(float(pd.Series(p[k]).corr(q.net[k].reset_index(drop=True), method="spearman")), 3) for a, b in PER for k in [np.isfinite(p) & (yr >= a) & (yr <= b)] if k.sum() > 20}  # noqa: E731
    if Path(mod).exists() and len(M := pd.read_csv(mod)): z = np.ones(nb); z[M.j.values] = M["size"].values; say("MODEL rank correlation with the result", rank(np.where(np.isin(np.arange(nb), M.j), z, np.nan))); opinion(10, "A language model's word on each trade", 2 * (z - 1))
    old = [c for c in X if not c.startswith(tuple(p for v in GROUPS.values() for p in v)) or c in ("hour",)]; MODELS = {}
    def brain(row, name, cols, extra=None, keep=None):  # noqa: E306
        V = All[cols].values.astype(float); V = V if extra is None else np.hstack([V, extra]); p = np.full(nb, np.nan)
        for yy, tr, te in MD.folds(tin, tend, YEARS):
            te = te[te < nb]; tr = tr[np.isfinite(y[tr])]
            if len(tr) >= 300 and len(te): f = B.fit(V[tr], y[tr]); p[te] = f.predict(V[te]); MODELS.setdefault(keep, {})[yy] = f
        assert np.nanstd(p) > 1e-6; s = tiers(p); say(f"BRAIN {name}: rank correlation with the result", rank(p)); line(row, name, base, w0 * s, ref="Brain as before, 103 inputs" if "Brain as before, 103 inputs" in LINES else "FORMULA"); return p, s
    say("OLD INPUTS", len(old)); brain(0, "Brain as before, 103 inputs", old); new = [c for c in X if c not in old]
    for n, pre in GROUPS.items(): brain(6 if "formulas" in n else 15, f"Brain with {n}", old + [c for c in new if c.startswith(pre)])
    pf, sf = brain(15, "Final brain: all new inputs", old + new, keep="final"); nofac = [c for c in new if not c.startswith(("d_", "h_"))]; brain(15, "Brain with all new inputs but the price formulas", old + nofac); rng = np.random.default_rng(11); luck = []
    for i in range(5): brain(99, f"Made-up inputs, {i + 1}", old, All[new].values.astype(float)[rng.permutation(len(All))]); z = LINES.pop(f"Made-up inputs, {i + 1}"); luck.append([z[p][c] for p in ("2013-2017", "2018-2024", "2025-2026") for c in ("profit", "worst_drop")])
    say("MADE-UP INPUTS, profit and drop for each period, five times", luck)
    if Path(tab).exists(): p = np.load(tab)["p"]; say("TABICL rank correlation with the result", rank(p)); line(3, "TabICL picks the lot", base, w0 * tiers(p)); z = (pd.Series(p).rank() + pd.Series(pf).rank()).values; line(3, "TabICL and the final brain together", base, w0 * tiers(z))
    # the final version: what helped in 2013 to 2017 only, sized by the final brain
    def grade(z):  # noqa: E306
        F, N = w.read(z); V = pd.concat([F, N], axis=1)[old + new].values.astype(float); yy = pd.DatetimeIndex(z.t_in).year.values; s = np.ones(len(z))
        for u in range(2013, 2027):
            k = yy == u; r = pf[np.isfinite(pf) & (ti.year.values >= u - 2) & (ti.year.values < u)]
            if k.any() and len(r) >= 100: s[k] = B.tier(MODELS["final"][u].predict(V[k]), r, False)[0]
        return s
    good = [n for n in play if LINES[n]["helps"][0]]; say("CHOSEN on 2013 to 2017 only", good); b = tp.book([base, *[play[n] for n in good]]); wt = tp.size(b, [*CORE, *good])[0]; line(15, "Final version without the brain: the formula and the new parts that helped in 2013 to 2017", b, wt, part=good, most=15); s = grade(b); line(15, "FINAL VERSION: the same with the final brain", b, wt * s, part=good, most=15); b.assign(w=wt * s).to_csv(out / "final-trades.csv", index=False)
    b = tp.book([base, *play.values()]); wt = tp.size(b, [*CORE, *play])[0]; line(15, "Everything of the 14 together, same total risk", b, wt * grade(b), part=list(play), most=15); base.assign(w=w0, brain=sf).to_csv(out / "formula-trades.csv", index=False)
    tries = len([1 for r in LINES.values() if r["row"] > 0]); lt = luck_bar(BEFORE + tries, tries)["best_t_by_luck"]; say("TRIES", dict(here=tries, all=BEFORE + tries, luck=lt))
    for n, r in LINES.items():
        c = r["2018-2024"]; r["missed"] = [s for bad, s in ((not all(r.get("helps", [0])), "doesn't help in both periods"), (c["profit"] <= 0, "loses after costs"), ((c["pf"] or 0) < 1.1, "wins too small for its losses"), (c["good_years"] < 5, "too many losing years"), (c["worst_drop"] >= 1500, "drop too deep"), (c["t"] < lt, f"could be luck (t {c['t']}, needs {lt})")) if bad]
    (out / "fourteen.json").write_text(json.dumps(LINES, indent=1, default=str))
    for n, r in sorted(LINES.items(), key=lambda i: (i[1]["row"], -i[1]["2018-2024"]["per_drop"])): say(f"TABLE {r['row']} | {n}", [[r[p][c] for c in ("trades", "real_wins", "tiny_wins", "losers", "profit", "worst_drop", "pf", "good_years", "t", "a_day")] for p in ("2013-2017", "2018-2024", "2025-2026")] + [r.get("helps"), r["missed"]])
    say("SECONDS", round(time.time() - t0))


if __name__ == "__main__":
    dict(prep=prep, tabicl=tabicl, test=test)[sys.argv[1]](*sys.argv[2:])
