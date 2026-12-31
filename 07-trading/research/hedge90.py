"""A641: the buy and sell hedge, the 90% volatility walls and a new gold formula. Plan, tries and marks were written first:
research/hedge-walls-formula-2026-12-31.md.
  python3 research/hedge90.py prep WORK FB_DIR M1_VOL.parquet FX_DIR MACRO.csv OUTSIDE.csv
  python3 research/hedge90.py test WORK M1_VOL.parquet OUTSIDE.csv
  python3 research/hedge90.py slow FB_DIR M1_VOL.parquet
  python3 research/hedge90.py chronos WORK M1_VOL.parquet          comparison only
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
import gq_inputs as G  # noqa: E402
import gq_models as MD  # noqa: E402
import gq_sim as Q  # noqa: E402
from learn.luckbar import luck_bar  # noqa: E402

CHOOSE, CHECK, LAST, TRIES = (2013, 2017), (2018, 2024), (2025, 2026), 34          # the slow breakouts count on top, with the 72 settings they came from
STOPS, BEST, HOURS = (0.5, 1.0), (0.10, 0.03, 0.01), (2, 6, 10, 14, 18)
FEE = {1: 3 * Q.SWAP_LONG / 100, -1: 3 * Q.SWAP_SHORT / 100}                 # three nights, $ an ounce
GB = dict(n_estimators=250, learning_rate=0.03, num_leaves=11, min_child_samples=150, colsample_bytree=0.4, subsample=0.7, subsample_freq=1, reg_lambda=5.0, random_state=0, n_jobs=-1, verbose=-1)
T = pd.Timedelta


def say(tag, x=""):
    print(tag, x if isinstance(x, str) else json.dumps(x, default=lambda v: v.item() if hasattr(v, "item") else str(v)), flush=True)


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


class Tape:
    def __init__(self, m):
        self.m = m; self.o, self.h, self.l = (m[c].values.astype(float) for c in ("open", "high", "low")); self.ns = m.index.values.astype("datetime64[ns]"); self.slip = Q.slip_array(m.index); self.day = X.day_state(m)

    def at(self, t):
        return np.minimum(np.searchsorted(self.ns, np.asarray(t).astype("datetime64[ns]")), len(self.o) - 2)

    def run(self, a, s, risk, how, target=0.25, extra=0.0):
        """how: goal | lock | steps (his exact rule) -> before fees: result, exit time, best, kind, safe time; and the result after double costs and fees"""
        n = len(a); s = s.astype(np.int64); inf = np.full(n, np.inf); cost = Q.DOUBLE + extra + np.where(s > 0, FEE[1], FEE[-1])
        if how == "steps":
            ent = self.o[a] + np.where(s > 0, Q.SPREAD, 0.0); r, e, p, k, sf = Q.manage_all(self.o, self.h, self.l, self.slip, np.zeros(len(self.o), bool), a, np.full(n, len(self.o) - 1), s, ent, ent - s * risk, np.array(Q.EXITS["A"], float), Q.SPREAD, Q.BUF, False)
        elif how == "goal":
            r, e, p, k, sf = go(self.o, self.h, self.l, self.slip, a, s, risk, target * risk + cost, inf, inf, inf, Q.SPREAD)
        else:
            r, e, p, k, sf = go(self.o, self.h, self.l, self.slip, a, s, risk, inf, 0.35 * risk + cost, 0.25 * risk + cost + 0.05, 0.5 * risk, Q.SPREAD)
        return dict(r=r, end=self.ns[e], peak=p, kind=k, safe=self.ns[sf], net=Q.net_r(r, risk, s, self.ns[a], self.ns[e]))


def moments(tp, vol, setups):
    """Every moment the brain may trade: time of entry, side, where it comes from, yesterday's daily ATR."""
    m = tp.m; days = pd.DatetimeIndex(m.index.normalize().unique()); days = days[days.weekday < 5]; L = []; atr = tp.day.atr.reindex(days, method="ffill").values; ns = tp.ns
    for hr in HOURS:
        w = (days + T(hours=hr)).values; i = np.minimum(np.searchsorted(ns, w), len(ns) - 1); ok = (ns[i] - w) < np.timedelta64(10, "m")
        for s in (1, -1): L.append(pd.DataFrame(dict(i=i[ok], side=s, src="grid", kind=hr, move=0.0, em=np.nan)))
    i = np.searchsorted(ns, setups.t_in.values.astype("datetime64[ns]")); ok = i < len(ns) - 1; L.append(pd.DataFrame(dict(i=i[ok], side=setups.side.values[ok], src="setup", kind=setups.code.values[ok], move=0.0, em=np.nan)))
    g = vol.v.reindex(days, method="ffill").values if vol is not None else np.full(len(days), np.nan); rows = []
    for d, at, v in zip(days, atr, g):
        a, b = np.searchsorted(ns, np.datetime64(d)), np.searchsorted(ns, np.datetime64(d + T(hours=22)))
        if b - a < 300 or not np.isfinite(at): continue
        if np.isfinite(v):
            em = tp.o[a] * v / 100 / np.sqrt(252)
            for up, hit in ((1, tp.h[a:b] >= tp.o[a] + em), (-1, tp.l[a:b] <= tp.o[a] - em)):
                if hit.any():
                    k = a + int(hit.argmax()) + 1; rows += [(k, x, "wall", 1 if x == up else 0, up, em) for x in (1, -1)]           # kind 1: with the move, 0: against it
        c = np.searchsorted(ns, np.datetime64(d + T(hours=3)))
        hit = (tp.h[c:b] >= tp.o[c] + .25 * at) | (tp.l[c:b] <= tp.o[c] - .25 * at)
        if b - c > 60 and hit.any():
            k = c + int(hit.argmax()); up = 1 if tp.h[k] >= tp.o[c] + .25 * at else -1; rows += [(k + 1, x, "hedge", 1 if x == up else 0, up, np.nan) for x in (1, -1)]
    L.append(pd.DataFrame(rows, columns=["i", "side", "src", "kind", "move", "em"])); t = pd.concat(L, ignore_index=True); t = t[t.i < len(ns) - 2]; t["t_in"] = ns[t.i.values]; t["atr"] = tp.day.atr.reindex(pd.DatetimeIndex(t.t_in).normalize(), method="ffill").values
    return t[(t.t_in >= "2010-01-01") & (t.atr > 0)].sort_values(["t_in", "src", "side"], kind="mergesort").reset_index(drop=True)


def later(d, days=1):
    """A day's figure counts from the second midnight after it (published the next business day at the latest)."""
    d = d.copy(); d.index = G.bday_after(pd.DatetimeIndex(d.index), days) + T(days=1); return d[~d.index.duplicated(keep="last")].sort_index()


def outside(m, day, ti, s, eu, ext, cot):
    """The second input set. Everything is signed for the trade's side where a direction means something."""
    f = pd.DataFrame(index=range(len(ti))); q = ext.copy(); one = {}
    for c in ("us2", "us10", "infl", "gvz"):
        x = q[c].dropna(); one[f"{c}_lvl"] = x; one[f"{c}_5"] = x - x.shift(5); one[f"{c}_20"] = x - x.shift(20)
    cv = (q.us10 - q.us2).dropna(); one["curve"] = cv; dx = np.log(q.dxy.dropna()); one["dxy_5"] = dx - dx.shift(5); one["dxy_20"] = dx - dx.shift(20)
    for k, v in one.items():
        w = later(v, 5 if k.startswith("dxy") else 1); z = w.reindex(ti, method="ffill").values; f["o_" + k] = z if k.endswith("_lvl") or k == "curve" or k.startswith("gvz") else z * s
    c = G.ffill_at(cot, ti); f["o_cot_rank"] = c.cot_rank3y.values * s; f["o_cot_13"] = c.cot_chg13.values * s
    d = day.reindex(ti.normalize(), method="ffill"); f["o_trend"] = d.trend.values * s; f["o_adx"] = d.adx.values; f["o_year"] = d.year.values * s
    px = m.open.values[np.searchsorted(m.index.values, ti.values)]; f["o_gvz_real"] = f.o_gvz_lvl / (d.atr.values / px * np.sqrt(252) * 100 + 1e-9)
    since, until = B.news_hours(ti); ev = (ti - pd.to_timedelta(since, unit="h")).round("min"); i = np.maximum(np.searchsorted(m.index.values, ev.values) - 1, 0); near = since < 24
    f["o_news_gold"] = np.where(near, (px - m.close.values[i]) / d.atr.values, 0) * s; f["o_news_until"] = np.minimum(until, 48); a = np.searchsorted(eu.index.values, ev.floor("h").values - np.timedelta64(1, "h"), "right") - 1; b = np.searchsorted(eu.index.values, (ti - T(hours=1)).values, "right") - 1
    f["o_news_euro"] = np.where(near & (a >= 0) & (b >= a), np.log(eu.values[np.maximum(b, 0)] / eu.values[np.maximum(a, 0)]) * 100, 0) * s; f["o_dom"] = ti.day; f["o_tom"] = ((ti.day >= 28) | (ti.day <= 3)).astype(float)
    return f


def prep(work, fb, price, fxd, macro, ext_csv):
    work = Path(work); work.mkdir(exist_ok=True, parents=True); m = B.prices(price); tp = Tape(m); st, _, _ = B.load(fb); st["code"] = st.name.map({n: i for i, n in enumerate(B.SETUPS)}); ext = pd.read_csv(ext_csv, parse_dates=["date"]).set_index("date").sort_index()
    gv = ext[["gvz"]].dropna().rename(columns=dict(gvz="v")); t = moments(tp, later(gv), st); say("MOMENTS", t.src.value_counts().to_dict()); ti = pd.DatetimeIndex(t.t_in); s = t.side.values.astype(np.int64); ctx = np.full((len(t), C.CTX), np.nan); ctx[:, 0] = np.where(t.src == "setup", t.kind, np.nan)
    eu, jp, ag = (B.fx(fxd, n) for n in ("EURUSD", "USDJPY", "XAGUSD")); ctx[:, 1], ctx[:, 2], ctx[:, 3], ctx[:, 4], ctx[:, 5] = B.moves(eu, ti, 4), B.moves(eu, ti, 24), B.moves(jp, ti, 24), B.moves(ag, ti, 4), B.moves(ag, ti, 24)
    cot = G.cot_frame(B.V / "cot-gold-managed-money-2006-2026.csv"); mac, co, nw = G.ffill_at(G.macro_frame(macro), ti), G.ffill_at(cot, ti), G.ffill_at(G.news_frame(B.V / "gold-news-tone-gdelt-2017-2026.csv"), ti)
    for i, v in ((6, mac.mac_vix_lvl), (7, mac.mac_vix_chg5), (8, mac.mac_us10_chg5), (9, mac.mac_ry_lvl), (10, mac.mac_ry_chg5), (11, co.cot_net), (12, co.cot_chg4), (13, nw.fn_tone)): ctx[:, i] = v.values
    ctx[:, 14], ctx[:, 15] = B.news_hours(ti); F = C.inputs(m, C.hourly(m), ti, s, t.atr.values, ctx); O = outside(m, tp.day, ti, s, eu, ext, cot); ok = F.side.notna().values; F["m_src"] = t.src.map(dict(grid=0, setup=1, wall=2, hedge=3)).values; F["m_with"] = np.where(t.src.isin(["wall", "hedge"]), t.kind, np.nan)
    say("ROWS", dict(all=len(t), with_inputs=int(ok.sum()), inputs=F.shape[1], outside=O.shape[1], outside_filled={c: round(float(O[c].notna().mean()), 2) for c in O})); rng = np.random.default_rng(5); bad = 0
    pick = rng.choice(np.flatnonzero(ok & (ti >= m.index[0] + T(days=440)) & (ti < m.index[-1] - T(days=3))), 200, replace=False)
    for j in pick:                                                                # same 430 days twice: as they were, and with every later price replaced by rubbish
        z = m[(m.index >= ti[j] - T(days=430)) & (m.index < ti[j] + T(days=2))].copy(); y = z.copy(); q = y.index >= ti[j].floor("min"); y.loc[q] = y.loc[q].values * rng.uniform(.8, 1.2, (int(q.sum()), 5)); y.loc[ti[j], "open"] = z.open[ti[j]]; got = []
        for w in (z, y): got.append(np.r_[C.inputs(w, C.hourly(w), ti[[j]], s[[j]], t.atr.values[[j]], ctx[[j]]).values[0], outside(w, X.day_state(w), ti[[j]], s[[j]], eu, ext, cot).values[0].astype(float)])
        bad += int((np.abs(np.nan_to_num(got[0], nan=-9) - np.nan_to_num(got[1], nan=-9)) > 1e-6 * (1 + np.abs(np.nan_to_num(got[0])))).sum())
    say("LOOKAHEAD_TEST 200 moments, inputs changed by later prices", str(bad)); assert bad == 0
    t[ok].reset_index(drop=True).to_parquet(work / "t.parquet"); F[ok].reset_index(drop=True).to_parquet(work / "F.parquet"); O[ok].reset_index(drop=True).to_parquet(work / "O.parquet")


def auc(p, y):
    r = pd.Series(p).rank().values; n1 = y.sum(); n0 = len(y) - n1; return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)) if n1 and n0 else np.nan


def brain(Xv, y, t_in, end, years=range(2012, 2027)):
    """Chance of a win, each year from earlier years only. Then the chance is put right on the years already scored (Platt). -> raw, calibrated"""
    import lightgbm as lgb
    from sklearn.linear_model import LogisticRegression
    p = np.full(len(y), np.nan); c = p.copy(); yr = pd.DatetimeIndex(t_in).year.values; lg = lambda v: np.log(v / (1 - v)).reshape(-1, 1)  # noqa: E731
    for yy, tr, te in MD.folds(t_in, end, years):
        p[te] = np.clip(lgb.LGBMClassifier(**GB).fit(Xv[tr], y[tr]).predict_proba(Xv[te])[:, 1], 1e-4, 1 - 1e-4); past = np.isfinite(p) & (yr < yy) & (end < np.datetime64(f"{yy}-01-01") - MD.EMBARGO)
        if past.sum() > 500: c[te] = LogisticRegression(C=1e6).fit(lg(p[past]), y[past]).predict_proba(lg(p[te]))[:, 1]
    return p, c


def top(p, t, share):
    """Moments whose chance is in the best `share` of the two years before; of two sides at one minute only the better one."""
    yr = pd.DatetimeIndex(t.t_in).year.values; k = np.zeros(len(p), bool)
    for y in range(2013, 2027):
        ref = p[np.isfinite(p) & (yr < y) & (yr >= y - 2)]
        if len(ref): k |= (yr == y) & (p >= np.quantile(ref, 1 - share))
    q = pd.Series(np.where(k, p, -1.0)); b = q.groupby(t.t_in.values).transform("max").values; k &= q.values >= b; d = pd.Series(t.t_in.values).where(k).duplicated().values; return k & ~(d & k)


def book(t, k, risk, z, name, double=True):
    i = np.flatnonzero(k); d = pd.DataFrame(dict(t_in=t.t_in.values[i], name=name, side=t.side.values[i], w=2.0, risk_px=risk[i])); acc = Q.account(d, z["r"][i], z["end"][i], z["safe"][i], np.ones(len(i)), True, double); acc["risk_px"] = d.risk_px.values; return acc, z["peak"][i]


def numbers(t, k, risk, z, name, y0, y1, double=True):
    v = dict(dict(trades=0, real_win_rate=0, profit=0, worst_drop=0, pf=0, good_years=0, losers=0, t=0.0), **X.report(*book(t, k, risk, z, name, double), y0, y1)); yr = pd.DatetimeIndex(t.t_in).year.values; w = z["net"][k & (yr >= y0) & (yr <= y1)]
    v["all_signals"] = dict(n=len(w), win_rate=round(float((w >= .25).mean()), 3), avg_win=round(float(w[w > 0].mean()), 3), avg_loss=round(float(w[w <= 0].mean()), 3) if (w <= 0).any() else None, sum_r=round(float(w.sum()), 1), mean_r=round(float(w.mean()), 4)) if len(w) else dict(n=0); return v


SHORT = ("trades", "real_win_rate", "profit", "worst_drop", "pf", "good_years", "losers", "t", "all_signals")


def beats(tp, t, k, risk, how, want, runs=100, seed=11, extra=0.0):
    """The same side, minute of the day, stop and exit on random days of the same year."""
    rng = np.random.default_rng(seed); i = np.flatnonzero(k); ti = pd.DatetimeIndex(t.t_in.values[i]); days = pd.DatetimeIndex(pd.DatetimeIndex(tp.m.index).normalize().unique()); days = days[days.weekday < 5]; dy = days.year.values; mi = (ti - ti.normalize()).values; n = 0
    for _ in range(runs):
        w = np.array([rng.choice(days.values[dy == y]) for y in ti.year]).astype("datetime64[ns]") + mi; o = np.argsort(w, kind="stable"); a = tp.at(w[o]); q = pd.DataFrame(dict(t_in=tp.ns[a], side=t.side.values[i][o])); z = tp.run(a, q.side.values, risk[i][o], how, extra=extra); z["r"] = z["r"] - extra / risk[i][o]; n += X.report(*book(q, np.ones(len(q), bool), risk[i][o], z, "c"), *CHECK)["profit"] < want
    return n


def verdict(tp, t, k, risk, z, how, name, luck, res, extra=0.0):
    """The check years; the last years only if it gets there."""
    c = numbers(t, k, risk, z, name, *CHECK); n1 = numbers(t, k, risk, z, name, *CHECK, double=False); say(f"CHECK {name} | 2018-2024 double", c); say(f"CHECK {name} | 2018-2024 normal", {q: n1[q] for q in SHORT}); b = beats(tp, t, k, risk, how, c["profit"], extra=extra) if c["trades"] else 0
    why = [x for bad, x in ((c["trades"] < 100, "too few trades"), (c["profit"] <= 0, "loses after costs"), ((c["pf"] or 0) < 1.10, "wins too small for its losses"), (c["good_years"] < 5, "too many losing years"), (abs(c["worst_drop"]) >= 1500, "drop too deep"), (b < 95, f"beats only {b} of 100 random copies"), (c["t"] < luck, f"could be luck (t {c['t']}, needs {luck})")) if bad]
    say(f"VERDICT {name}: beats {b} of 100;", "PASSED" if not why else "failed: " + "; ".join(why)); res[name] = dict(check=c, beats=b, why=why)
    if not why: v = numbers(t, k, risk, z, name, *LAST); say(f"LAST {name} | 2025-2026 double", v); res[name]["last"] = v
    return why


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


def reel_rows(tp, res):
    d = tp.m.index.normalize(); night = np.zeros(len(tp.o)); ch = np.flatnonzero(np.r_[False, d[1:] != d[:-1]]); night[ch] = Q.nights(d[ch - 1], d[ch]); yr = tp.m.index.year.values; rows = {}
    for nm, start, scale, cap in (("reel exactly, $10,000", 1e4, 0, 0), ("reel exactly, $1,000", 1e3, 0, 0), ("reel, distances grown with the price, $10,000", 1e4, 1, 0), ("reel with a 2% basket stop, $10,000", 1e4, 0, 200.0)):
        def go1(a, b): return reel(tp.o, tp.h, tp.l, night, a, b, start, scale, 0.02, 0.08, 3.0, 8.0, 14.0, cap, Q.SPREAD, Q.DOUBLE, Q.SWAP_LONG, Q.SWAP_SHORT, 400000)  # noqa: E704
        i0 = int(np.searchsorted(yr, 2010)); cash, twin, n, w, worst, dead, r = go1(i0, len(tp.o)); v = dict(rounds=n, winning_rounds=round(w / max(n, 1), 4), avg_win=round(float(r[r > 0].mean()), 2) if (r > 0).any() else None, avg_loss=round(float(r[r <= 0].mean()), 2) if (r <= 0).any() else None, end_money=round(cash), plain_trade_end_money=round(twin), worst_open_loss=round(worst), account_empty_on=str(tp.m.index[dead])[:16] if dead >= 0 else None)
        by = {}
        for y in range(2010, 2027):
            a, b = int(np.searchsorted(yr, y)), int(np.searchsorted(yr, y + 1)) if y < 2026 else len(tp.o)
            if b - a > 5000: x = go1(a, len(tp.o)); by[y] = str(tp.m.index[x[5]])[:10] if x[5] >= 0 else "alive"
        v["started_each_january_empty_on"] = by; rows[nm] = v; say(f"REEL {nm}", v)
    res["reel"] = rows


def walls_drawn(tp, t, res):
    w = (t.src == "wall").values & (t.kind == 0).values; q = t[w].reset_index(drop=True); a = tp.at(q.t_in.values); s = q.side.values.astype(np.int64); yr = pd.DatetimeIndex(q.t_in).year.values
    for nm, st, tg in (("goal: middle of the range", .2, 1.0), ("goal: opposite wall", .2, 2.0), ("drawn round to give 90% by chance alone: goal 0.2, stop 1.8", 1.8, .2)):
        risk = np.maximum(st * q.em.values, .5); inf = np.full(len(a), np.inf); r, e, p, k, sf = go(tp.o, tp.h, tp.l, tp.slip, a, s, risk, tg * q.em.values, inf, inf, inf, Q.SPREAD); net = Q.net_r(r, risk, s, tp.ns[a], tp.ns[e]); out = {}
        for y0, y1 in ((2010, 2017), CHECK, LAST):
            u = net[(yr >= y0) & (yr <= y1)]; out[f"{y0}-{y1}"] = dict(trades=len(u), win_rate=round(float((u > 0).mean()), 3), real_win_rate=round(float((u >= .25).mean()), 3), chance_alone=round(st / (st + tg), 3), avg_win=round(float(u[u > 0].mean()), 2), avg_loss=round(float(u[u <= 0].mean()), 2), sum_r=round(float(u.sum()), 1), drop_r=round(float((np.maximum.accumulate(np.r_[0, u.cumsum()]) - np.r_[0, u.cumsum()]).max()), 1)) if len(u) > 5 else {}
        say(f"WALL as drawn, {nm}", out); res.setdefault("walls", {})[nm] = out


def forecast_to_fill(tp):
    """arXiv 2511.08571: long when the blended trend score is 0.52 or more and the smoothed price rises; stop 2 ATR, then 1.5 ATR behind the best price. One trade at a time."""
    d = tp.m.close.resample("1D").last().dropna(); y = np.log(d).ewm(alpha=.06, adjust=False).mean().diff(); z = ((y - y.expanding(500).mean()) / y.expanding(500).std()).clip(-3, 3); p = .6 * (z + 3) / 6 + .4 * (d > d.shift(50)); sig = d.index[(p >= .52) & (y > 0)]; t = []; free = pd.Timestamp("2010-01-01"); atr = tp.day.atr
    at = atr.reindex(tp.m.index.normalize()).ffill().values
    for g in sig:
        w = g + T(days=1, hours=2)
        if w < free: continue
        a = tp.at([w.to_datetime64()]); x = atr.reindex([tp.m.index[a[0]].normalize()], method="ffill").values
        if not np.isfinite(x[0]): continue
        e = tp.o[a] + Q.SPREAD; r = X.trail(tp.o, tp.h, tp.l, tp.slip, at, a, np.array([1]), e, e - 2 * x, 1.5, Q.SPREAD); free = tp.m.index[r[1][0]]; t.append((tp.ns[a[0]], 1, 2 * x[0], r[0][0], tp.ns[r[1][0]], r[2][0], tp.ns[r[4][0]]))
    q = pd.DataFrame(t, columns=["t_in", "side", "risk", "r", "end", "peak", "safe"]); zz = {c: q[c].values for c in ("r", "end", "peak", "safe")}; zz["net"] = Q.net_r(q.r.values, q.risk.values, q.side.values, q.t_in.values, q.end.values); return q, zz


def test(work, price, ext_csv):
    work = Path(work); m = B.prices(price); tp = Tape(m); t, F, O = (pd.read_parquet(work / f"{x}.parquet") for x in "tFO"); a = tp.at(t.t_in.values); s = t.side.values.astype(np.int64); yr = pd.DatetimeIndex(t.t_in).year.values; res = {}; luck = luck_bar(TRIES, CHECK[1] - CHECK[0] + 1); say("LUCK line for 34 tries over the check years", luck)
    lt = luck["best_t_by_luck"]; reel_rows(tp, res); walls_drawn(tp, t, res); base = F.values.astype(np.float32); both = np.column_stack([base, O.values.astype(np.float32)]); S, P, A = {}, {}, {}; W = lambda z: z["net"] >= .25  # noqa: E731
    for st in STOPS:
        risk = st * t.atr.values
        for how in ("goal", "lock"):
            z = S[(st, how)] = tp.run(a, s, risk, how)
            for nm, Xv in (("own inputs", base), ("own + outside", both)):
                P[(st, how, nm)] = p, c = brain(Xv, W(z), t.t_in.values, z["end"]); k = np.isfinite(p); A[f"{st} {how} {nm}"] = {f"{y0}-{y1}": round(auc(p[k & (yr >= y0) & (yr <= y1)], W(z)[k & (yr >= y0) & (yr <= y1)]), 4) for y0, y1 in (CHOOSE, CHECK)}
                say(f"BRAIN stop {st} ATR, {how}, {nm}", dict(ranks_right=A[f"{st} {how} {nm}"], wins_all=round(float(W(z)[k].mean()), 3)))
    res["auc"] = A; z = S[(1.0, "goal")]; y = W(z).copy(); rng = np.random.default_rng(3)
    for q in np.unique(yr): w = np.flatnonzero(yr == q); y[w] = y[rng.permutation(w)]
    p, _ = brain(both, y, t.t_in.values, z["end"], range(2012, 2018)); k = np.isfinite(p); say("SHUFFLED answers, ranks right (a coin is 0.5)", str(round(auc(p[k], y[k]), 4)))
    # table 1: what a nearer goal does, all grid moments and the brain's best tenth
    bt = top(P[(1.0, "goal", "own + outside")][0], t, .10); gr = (t.src == "grid").values & (yr >= CHOOSE[0]) & (yr <= CHOOSE[1]); bt &= (yr >= CHOOSE[0]) & (yr <= CHOOSE[1])
    for st in (.5, 1.0, 2.0):
        for g in (.25, .5, 1.0, 2.0, 3.0):
            row = {}
            for nm, k in (("any moment", gr), ("brain's best tenth", bt)):
                if not k.any(): continue
                u = tp.run(a[k], s[k], st * t.atr.values[k], "goal", g)["net"]; row[nm] = dict(n=len(u), win_rate=round(float((u >= .9 * g).mean()), 3), mean_r=round(float(u.mean()), 4))
            row["win_rate_needed_to_earn_nothing"] = round(1 / (1 + g), 3); say(f"TRADEOFF stop {st} ATR, goal {g} of the risk", row); res.setdefault("tradeoff", {})[f"{st}/{g}"] = row
    # the new formula: 24 settings
    rows = []
    for (st, how, nm), (p, c) in P.items():
        for q in BEST:
            k = top(p, t, q); v = numbers(t, k, st * t.atr.values, S[(st, how)], "formula", *CHOOSE); w = k & (yr >= CHOOSE[0]) & (yr <= CHOOSE[1]); v["chance_said"] = round(float(np.nanmean(c[w])), 3) if w.any() else None; rows.append((v, st, how, nm, q)); say(f"CHOOSE formula | stop {st} | {how} | {nm} | best {q:.0%}", {x: v[x] for x in SHORT + ("chance_said",)})
    good = [r for r in rows if r[0]["trades"] >= 100 and r[0]["profit"] > 0]; big = [r for r in rows if r[0]["trades"] >= 100]
    pick = max(good, key=lambda r: r[0]["real_win_rate"]) if good else (max(big, key=lambda r: r[0]["all_signals"]["mean_r"]) if big else None); res["formula_choose"] = [dict(stop=r[1], exit=r[2], inputs=r[3], best=r[4], **{x: r[0][x] for x in SHORT}) for r in rows]
    if pick:
        v, st, how, nm, q = pick; say("CHOSEN formula", dict(stop=st, exit=how, inputs=nm, best=q, earned_in_choosing_years=bool(good))); k = top(P[(st, how, nm)][0], t, q); risk = st * t.atr.values; verdict(tp, t, k, risk, S[(st, how)], how, "new formula", lt, res)
        c = P[(st, how, nm)][1]; w = k & (yr >= CHECK[0]) & (yr <= CHECK[1]); say("CHANCE said against what happened, 2018-2024", dict(said=round(float(np.nanmean(c[w])), 3), happened=round(float(W(S[(st, how)])[w].mean()), 3), n=int(w.sum())) if w.any() else {})
        b = np.minimum(a + 1, len(tp.o) - 2); z1 = tp.run(b, s, risk, how); say("ONE MINUTE LATER, 2018-2024", {x: numbers(t, k, risk, z1, "formula", *CHECK)[x] for x in SHORT}); z2 = tp.run(a, s, risk, "steps"); say("CHOOSE formula's moments under his exact steps", {x: numbers(t, k, risk, z2, "f", *CHOOSE)[x] for x in SHORT}); verdict(tp, t, k, risk, z2, "steps", "same moments, his exact steps", lt, res)
        dz = pd.DataFrame(dict(t_in=t.t_in[k], side=t.side[k], src=t.src[k], chance=c[k], net=S[(st, how)]["net"][k])); dz.to_csv(work / "formula-trades.csv", index=False); say("FORMULA by source and side", {str(q): [len(g), round(float((g.net >= .25).mean()), 3), round(float(g.net.sum()), 1)] for q, g in dz[(dz.t_in >= "2018") & (dz.t_in < "2025")].groupby(["src", "side"])})
        import lightgbm as lgb
        Xn = list(F.columns) + (list(O.columns) if nm != "own inputs" else []); tr = yr < 2018; g = lgb.LGBMClassifier(importance_type="gain", **GB).fit((both if nm != "own inputs" else base)[tr], W(S[(st, how)])[tr]); im = pd.Series(g.feature_importances_, index=Xn); say("WHAT IT LOOKS AT (to 2017)", (im / im.sum()).nlargest(15).round(3).to_dict())
    # the hedge on his account
    risk = t.atr.values; H = (t.src == "hedge").values; best = None
    for how in ("steps", "lock"):
        z = S.get((1.0, how)) or tp.run(a, s, risk, how); p = P[(1.0, "lock", "own + outside")][0]; m2 = pd.Series(np.where(H & np.isfinite(p), p, -1.0)).groupby(t.t_in.values).transform("max").values
        for who, k in (("follow: close the losing leg", H & (t.kind == 1).values), ("reel's way: close the winning leg", H & (t.kind == 0).values), ("brain picks the leg", H & np.isfinite(p) & (p >= m2))):
            pair = dict(z if how == "steps" else tp.run(a, s, risk, how, extra=Q.SPREAD + Q.DOUBLE)); ex = (Q.SPREAD + Q.DOUBLE) / risk; pair["r"] = pair["r"] - ex; pair["net"] = pair["net"] - ex; v, one = numbers(t, k, risk, pair, "hedge", *CHOOSE), numbers(t, k, risk, z, "single", *CHOOSE); say(f"CHOOSE hedge | {who} | {how}", {x: v[x] for x in SHORT}); say(f"CHOOSE plain trade beside it | {who} | {how}", {x: one[x] for x in SHORT})
            if v["trades"] >= 100 and (best is None or v["all_signals"]["mean_r"] > best[0]): best = (v["all_signals"]["mean_r"], who, how, k, pair, z)
    if best:
        say("CHOSEN hedge", f"{best[1]} | {best[2]} | earned {best[0]} of the risk a trade in the choosing years"); verdict(tp, t, best[3], risk, best[4], best[2], "hedge, 2% basket", lt, res, extra=Q.SPREAD + Q.DOUBLE); say("CHECK plain trade beside the hedge | 2018-2024 double", numbers(t, best[3], risk, best[5], "single", *CHECK))
    # walls, the brain choosing the side
    WL = (t.src == "wall").values; best = None
    for how in ("goal", "lock"):
        z = S[(1.0, how)]; p = P[(1.0, how, "own + outside")][0]; m2 = pd.Series(np.where(WL & np.isfinite(p), p, -1.0)).groupby(t.t_in.values).transform("max").values; k = WL & np.isfinite(p) & (p >= m2); v = numbers(t, k, risk, z, "wall", *CHOOSE); say(f"CHOOSE walls, brain picks the side | {how}", {x: v[x] for x in SHORT})
        if v["trades"] >= 50 and (best is None or v["all_signals"]["mean_r"] > best[0]): best = (v["all_signals"]["mean_r"], how, k, z)
    if best: verdict(tp, t, best[2], risk, best[3], best[1], "walls, brain picks the side", lt, res)
    q, z = forecast_to_fill(tp); al = np.ones(len(q), bool); say("CHOOSE Forecast-to-Fill", {x: numbers(q, al, q.risk.values, z, "ftf", *CHOOSE)[x] for x in SHORT}); c = numbers(q, al, q.risk.values, z, "ftf", *CHECK); say("CHECK Forecast-to-Fill | 2018-2024 double", c); res["ftf"] = c
    (work / "hedge90.json").write_text(json.dumps(res, indent=1, default=str))


def slow(fb, price):
    """One more candidate, taken from the 72 settings of A640 (run 52953717599) on their choosing years alone: only the H1 and H4 breakouts, only with the daily trend,
    his exact trailing steps. Its later years had not been looked at when this was written."""
    t, _, _ = B.load(fb); tp = Tape(B.prices(price)); t = t[t.t_in.values.astype("datetime64[ns]") <= tp.ns[-1]].reset_index(drop=True); t = t[X.picks(t, tp.day)[("H1 and H4 breakouts", "with the daily trend")]].reset_index(drop=True); a = tp.at(t.t_in.values); x = np.minimum(np.searchsorted(tp.ns, t.t_out.values.astype("datetime64[ns]")), len(tp.o) - 1); s = t.side.values.astype(np.int64); fr = np.zeros(len(tp.o), bool); A = np.array(Q.EXITS["A"], float); lt = luck_bar(TRIES + 1 + 72, 7)["best_t_by_luck"]

    def acc(a, x, q, ent, st, dbl=True):
        r, e, pk, _, sf = Q.manage_all(tp.o, tp.h, tp.l, tp.slip, fr, a, x, s[q.index.values], ent, st, A, Q.SPREAD, Q.BUF, False); q = q.assign(e=tp.ns[e], r=r, pk=pk, sf=tp.ns[sf]).sort_values("t_in", kind="stable").reset_index(drop=True); z = Q.account(q, q.r.values, q.e.values, q.sf.values, np.ones(len(q)), True, dbl); z["risk_px"] = q.risk_px.values; return z, q.pk.values
    for dbl in (True, False):
        w = acc(a, x, t, t.entry.values, t.stop.values, dbl)
        for yy in ((2010, 2017), CHECK): v = X.report(*w, *yy); say(f"SLOW his steps, H1 and H4 breakouts with the daily trend | {yy} | {'double' if dbl else 'normal'} costs", v)
        if dbl: c = v
    rng = np.random.default_rng(11); i = np.flatnonzero((t.t_in >= "2018").values & (t.t_in < "2025").values); ti = pd.DatetimeIndex(t.t_in.values[i]); days = pd.DatetimeIndex(tp.m.index.normalize().unique()); days = days[days.weekday < 5]; dy = days.year.values; mi = (ti - ti.normalize()).values; b = 0
    for _ in range(100):
        w = tp.at(np.array([rng.choice(days.values[dy == y]) for y in ti.year]).astype("datetime64[ns]") + mi); q = t.iloc[i].assign(t_in=tp.ns[w]); e = tp.o[w] + np.where(s[i] > 0, Q.SPREAD, 0.0); b += X.report(*acc(w, np.minimum(w + (x[i] - a[i]), len(tp.o) - 1), q, e, e - s[i] * q.risk_px.values), *CHECK)["profit"] < c["profit"]
    why = [x for bad, x in ((c["trades"] < 100, "too few trades"), (c["profit"] <= 0, "loses after costs"), ((c["pf"] or 0) < 1.10, "wins too small for its losses"), (c["good_years"] < 5, "too many losing years"), (b < 95, f"beats only {b} of 100 random copies"), (c["t"] < lt, f"could be luck (t {c['t']}, needs {lt})")) if bad]
    say(f"VERDICT slow breakouts, his steps: beats {b} of 100;", "PASSED" if not why else "failed: " + "; ".join(why))
    if not why: say("LAST slow breakouts 2025-2026 double", X.report(*acc(a, x, t, t.entry.values, t.stop.values), *LAST))


def chronos(work, price):
    """Amazon's Chronos-Bolt on daily closes, as a second opinion on the same 02:00 moments. It never chooses anything."""
    import torch
    from chronos import BaseChronosPipeline
    work = Path(work); m = B.prices(price); tp = Tape(m); t = pd.read_parquet(work / "t.parquet"); d = np.log(m.close.resample("1D").last().dropna()); q = t[(t.src == "grid") & (t.kind == 2) & (t.side == 1) & (t.t_in >= "2013")].reset_index(drop=True); pipe = BaseChronosPipeline.from_pretrained("amazon/chronos-bolt-small", device_map="cpu", torch_dtype=torch.float32)
    k = np.searchsorted(d.index.values, pd.DatetimeIndex(q.t_in).normalize().values, "left"); cx = [torch.tensor(d.values[max(0, i - 512):i], dtype=torch.float32) for i in k]; out = []
    for i in range(0, len(cx), 64): out.append(pipe.predict_quantiles(cx[i:i + 64], prediction_length=3, quantile_levels=[.5])[0][:, -1, 0].numpy())
    f = np.concatenate(out) - np.array([c[-1].item() for c in cx]); a = tp.at(q.t_in.values); yr = pd.DatetimeIndex(q.t_in).year.values; r = {}
    for how in ("goal", "lock"):
        side = np.where(f >= 0, 1, -1); z = tp.run(a, side, q.atr.values, how)["net"]; r[how] = {f"{y0}-{y1}": dict(n=int(w.sum()), win_rate=round(float((z[w] >= .25).mean()), 3), mean_r=round(float(z[w].mean()), 4), win_rate_best_tenth=round(float((z[w][np.abs(f[w]) >= np.quantile(np.abs(f[w]), .9)] >= .25).mean()), 3)) for y0, y1 in (CHOOSE, CHECK) for w in [(yr >= y0) & (yr <= y1)]}
    say("CHRONOS second opinion", r)


if __name__ == "__main__":
    dict(prep=prep, test=test, slow=slow, chronos=chronos)[sys.argv[1]](*sys.argv[2:])
