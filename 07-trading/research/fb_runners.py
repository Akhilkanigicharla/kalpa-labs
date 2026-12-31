"""A640, part 4: can the bot let the trades run that tend to run? Only what is known at entry picks them.
Settings, how one is chosen and the marks: research/let-winners-run-2026-12-31.md, written before any result.
Usage (from 07-trading): python3 research/fb_runners.py FB_DIR M1_VOL.parquet OUT.json
FB_DIR holds fb_trades and fb_arrays of a finished fb_run.py. Research only: no server, no orders."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import fb_run as B  # noqa: E402
import gq_judge as J  # noqa: E402
import gq_sim as Q  # noqa: E402
from learn.luckbar import luck_bar  # noqa: E402

SLOW = ["Donchian H1", "Donchian H4"]; TREND = SLOW + ["Donchian M30", "Williams breakout", "News drift", "MSNR fresh_v long H12", "Pullback M5", "Pullback M15"]
GROUPS = {"H1 and H4 breakouts": SLOW, "all trend setups": TREND, "every setup": None}
FILTERS = ["no filter", "with the daily trend", "with the daily trend, ADX 25 or more", "with the 12-month trend"]
EXITS = {"setup's own exit": None, "stop left alone, 1 week": 7, "stop left alone, 4 weeks": 28, "trail 3 daily ATR": 3.0, "trail 5 daily ATR": 5.0, "trail 8 daily ATR": 8.0}
CHOOSE, CHECK, LAST = (2010, 2017), (2018, 2024), (2025, 2026)


@Q.njit(cache=True)
def trail(o, h, l, slip, atr, a, s, entry, stop, k, spread):
    """Stop follows the best price at k daily ATR (yesterday's closed-day ATR) and never moves back. A minute's own high moves the stop only for the
    next minute. No other exit. -> r before swap, exit bar, best R, kind (1 first stop, 2 trailed stop, 5 prices ended), bar where the stop first covered the entry"""
    m = len(a); last = len(o) - 1; r = np.empty(m); e = np.empty(m, np.int64); p = np.empty(m); kind = np.empty(m, np.int64); safe = np.empty(m, np.int64)
    for j in range(m):
        sd = s[j]; ent = entry[j]; risk = abs(ent - stop[j]); d = o[a[j]] - (ent - spread if sd > 0 else ent); cur = stop[j]; best = ent; sf = -1; z = last; kd = 5; px = o[last] - d
        for i in range(a[j], last + 1):
            adv = (l[i] if sd > 0 else h[i] + spread) - d; oi = o[i] - d + (0.0 if sd > 0 else spread)
            if sd * (adv - cur) <= 0:
                px = (oi if sd * (oi - cur) < 0 else cur) - sd * slip[i]; z = i; kd = 1 if cur == stop[j] else 2; break
            fav = (h[i] if sd > 0 else l[i] + spread) - d
            if sd * (fav - best) > 0:
                best = fav; new = best - sd * k * atr[i]
                if sd * (new - cur) > 0:
                    cur = new
                    if sf < 0 and sd * (cur - ent) >= 0: sf = i
        r[j] = sd * (px - ent) / risk; e[j] = z; p[j] = sd * (best - ent) / risk; kind[j] = kd; safe[j] = z if sf < 0 else sf
    return r, e, p, kind, safe


def day_state(m):
    """Daily numbers of the last CLOSED day: ATR 14, trend against the 50-day average, ADX 14, 12-month move."""
    d = m.resample("1D").agg(dict(open="first", high="max", low="min", close="last")).dropna(); w = lambda x: x.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean(); pc = d.close.shift()  # noqa: E731
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1); up, dn = d.high.diff(), -d.low.diff(); pdm, ndm = up.where((up > dn) & (up > 0), 0.0), dn.where((dn > up) & (dn > 0), 0.0); f = pd.DataFrame(index=d.index)
    f["atr"] = w(tr); pi, ni = w(pdm) / f.atr, w(ndm) / f.atr; f["adx"] = 100 * w((pi - ni).abs() / (pi + ni).replace(0, np.nan)); f["trend"] = np.sign(d.close - d.close.ewm(span=50, adjust=False, min_periods=50).mean()); f["year"] = np.sign(d.close - d.close.shift(252)); return f.shift()


def picks(t, f):
    """What is known at the entry minute: setup name, side, yesterday's daily numbers."""
    q = f.reindex(pd.DatetimeIndex(t.t_in).normalize(), method="ffill"); s = t.side.values; tr, ad, yr = q.trend.values, q.adx.values, q.year.values
    F = {"no filter": np.ones(len(t), bool), FILTERS[1]: tr == s, FILTERS[2]: (tr == s) & (ad >= 25), FILTERS[3]: yr == s}
    return {(g, k): (np.ones(len(t), bool) if names is None else t.name.isin(names).values) & v for g, names in GROUPS.items() for k, v in F.items()}


def report(acc, peak, y0, y1):
    """The plain numbers of one period. A win counts only from a quarter of the trade's risk, after all costs."""
    b = J.row(acc, peak, y0, y1); yr = pd.DatetimeIndex(acc.t_in).year; d = acc[(yr >= y0) & (yr <= y1) & (acc.why == "")].sort_values("t_out"); u = d.usd.values; n = len(u)
    if not n:
        return dict(trades=0, profit=0, worst_drop=0, pf=0, good_years=0, t=0.0)
    net = u / (d.lot.values * 100 * d.risk_px.values); real = net >= 0.25; run = most = 0
    for x in u:
        run = run + 1 if x < 0 else 0; most = max(most, run)
    big = np.sort(u)[::-1]; tot = u.sum(); need = int(np.searchsorted(np.cumsum(big), tot, "left") + 1) if tot > 0 else None; wk = pd.Series(u, index=pd.DatetimeIndex(d.t_out)).resample("W").sum().values
    wk = np.r_[wk, np.zeros(max(0, int((y1 - y0 + 1) * 52.18) - len(wk)))]; held = (pd.DatetimeIndex(d.t_out) - pd.DatetimeIndex(d.t_in)) / pd.Timedelta("1D"); top = max(1, int(np.ceil(n * 0.01)))
    return dict(trades=n, profit=b["profit"], worst_drop=b["worst_drop"], pf=b["pf"], real_wins=int(real.sum()), real_win_rate=round(float(real.mean()), 3), tiny_wins=int(((u > 0) & ~real).sum()), losers=int((u < 0).sum()), losing_run=most, good_years=int(sum(v > 0 for v in b["by_year"].values())),
                t=round(float(wk.mean() / (wk.std() / np.sqrt(len(wk)))), 2) if wk.std() > 0 else 0.0, trades_that_carry_it=need, without_best_1pct=round(float(tot - big[:top].sum())), best_trade=round(float(big[0])), median_days=round(float(np.median(held)), 2), longest_days=round(float(held.max())),
                was_half_r_up_then_lost=b["reached_half_r_then_lost"], buys_profit=round(float(d.usd[d.side > 0].sum())), sells_profit=round(float(d.usd[d.side < 0].sum())), skipped=b["skipped"], by_year=b["by_year"])


def main(argv):
    t, _, _ = B.load(argv[0]); m = B.prices(argv[1]); o, h, l = (m[c].values for c in ("open", "high", "low")); ns = m.index.values.astype("datetime64[ns]"); slip = Q.slip_array(m.index); fr = np.zeros(len(m), bool); f = day_state(m)
    atr = f.atr.reindex(m.index.normalize()).ffill().values; ti = t.t_in.values.astype("datetime64[ns]"); a = np.minimum(np.searchsorted(ns, ti), len(m) - 1); s = t.side.values.astype(np.int64); en, st = t.entry.values.astype(float), t.stop.values.astype(float); ok = np.isfinite(atr[a]); print("TRADES", len(t), "usable", int(ok.sum()), m.index[0], m.index[-1], flush=True)
    t, a, s, en, st = t[ok].reset_index(drop=True), a[ok], s[ok], en[ok], st[ok]; own = np.minimum(np.searchsorted(ns, t.t_out.values.astype("datetime64[ns]")), len(m) - 1); S = {}

    def fixed(x, v):
        r, e, p, k, sf = Q.manage_all(o, h, l, slip, fr, a, x, s, en, st, np.array(Q.EXITS[v], float), Q.SPREAD, Q.BUF, False); return r, ns[e], p, k, ns[sf]
    S["his rule"] = fixed(own, "A")
    for nm, v in EXITS.items():
        if v is None: S[nm] = fixed(own, "O")
        elif isinstance(v, int): S[nm] = fixed(np.minimum(np.searchsorted(ns, t.t_in.values.astype("datetime64[ns]") + np.timedelta64(v, "D")), len(m) - 1), "O")
        else:
            r, e, p, k, sf = trail(o, h, l, slip, atr, a, s, en, st, v, Q.SPREAD); S[nm] = (r, ns[e], p, k, ns[sf])
        print("SIM", nm, "average R", round(float(S[nm][0].mean()), 3), "still open at the end", int((S[nm][3] == 5).sum()), flush=True)
    P = picks(t, f)

    def run(mask, ex, double=True, r=None):
        i = np.flatnonzero(mask); q = t.iloc[i].reset_index(drop=True); z = S[ex]; acc = Q.account(q, (z[0] if r is None else r)[i], z[1][i], z[4][i], np.ones(len(i)), True, double); acc["risk_px"] = q.risk_px.values; return acc, z[2][i]
    rows = {}; best = None
    for (g, k), mask in P.items():
        for ex in EXITS:
            v = report(*run(mask, ex), *CHOOSE); rows[f"{g} | {k} | {ex}"] = v; print("CHOOSE", g, "|", k, "|", ex, json.dumps({c: v[c] for c in ("trades", "profit", "worst_drop", "pf", "good_years", "t")}), flush=True)
            if v["trades"] >= 150 and v["profit"] > 0 and v["good_years"] >= 5 and (best is None or v["t"] > best[0]): best = (v["t"], g, k, ex)
        v = report(*run(mask, "his rule"), *CHOOSE); rows[f"{g} | {k} | his rule"] = v; print("CHOOSE", g, "|", k, "| his rule", json.dumps({c: v[c] for c in ("trades", "profit", "worst_drop", "pf", "good_years", "t")}), flush=True)
    res = dict(settings=len(P) * len(EXITS), choose=rows, luck=luck_bar(len(P) * len(EXITS), 8)); print("LUCK", res["luck"], "CHOSEN", best, flush=True)
    if best:
        _, g, k, ex = best; mask = P[(g, k)]; look = {}; per = [("choose 2010-2017", CHOOSE), ("check 2018-2024", CHECK)]
        for nm, e2 in ((ex, ex), ("his rule, same trades", "his rule")):
            for dbl in (True, False):
                acc = run(mask, e2, dbl)
                for lab, yy in per: look[f"{nm} | {lab} | {'double' if dbl else 'normal'} costs"] = report(*acc, *yy)
        c, his = look[f"{ex} | check 2018-2024 | double costs"], look["his rule, same trades | check 2018-2024 | double costs"]; rng = np.random.default_rng(11); beat = 0; yr = pd.DatetimeIndex(t.t_in).year.values; i = np.flatnonzero(mask & (yr >= CHECK[0]) & (yr <= CHECK[1])); day = ti[ok].astype("datetime64[D]"); mi = ti[ok] - day; days = np.unique(ns.astype("datetime64[D]")); dy = days.astype("datetime64[Y]").astype(int) + 1970
        for _ in range(100):                                                                           # the same trades (minute of the day, side, stop size, exit) on random days of the same year
            w = np.array([rng.choice(days[dy == yr[j]]) for j in i]).astype("datetime64[ns]") + mi[i]; b = np.minimum(np.searchsorted(ns, w), len(m) - 2); e = o[b] + np.where(s[i] > 0, Q.SPREAD, 0.0); s0 = e - s[i] * t.risk_px.values[i]
            if isinstance(EXITS[ex], float): z = trail(o, h, l, slip, atr, b, s[i], e, s0, EXITS[ex], Q.SPREAD)
            else:
                x = np.minimum(b + (own[i] - a[i]) if EXITS[ex] is None else np.searchsorted(ns, ns[b] + np.timedelta64(EXITS[ex], "D")), len(m) - 1); z = Q.manage_all(o, h, l, slip, fr, b, x, s[i], e, s0, np.array(Q.EXITS["O"], float), Q.SPREAD, Q.BUF, False)
            od = np.argsort(b, kind="stable"); q = t.iloc[i].reset_index(drop=True).assign(t_in=ns[b]).iloc[od].reset_index(drop=True); acc = Q.account(q, z[0][od], ns[z[1]][od], ns[z[4]][od], np.ones(len(i)), True, True); beat += acc.usd.sum() < c["profit"]
        why = [x for bad, x in ((c["trades"] < 100, "too few trades"), (c["profit"] <= 0, "loses after costs"), ((c["pf"] or 0) < 1.10, "wins too small for its losses"), (c["good_years"] < 5, "too many losing years"), (c["profit"] <= his["profit"], "not better than his rule"), (c["without_best_1pct"] <= 0, "the best 1% of trades carry it"), (beat < 95, "random entries do as well")) if bad]
        res.update(chosen=dict(group=g, filter=k, exit=ex), look=look, beats_random=beat, why=why)
        if not [w for w in why if w != "the best 1% of trades carry it"]:                               # the last years are opened once, and only for a setting that got here
            for nm, e2 in ((ex, ex), ("his rule, same trades", "his rule")):
                for dbl in (True, False): look[f"{nm} | last 2025-2026 | {'double' if dbl else 'normal'} costs"] = report(*run(mask, e2, dbl), *LAST)
            res["last_opened"] = True
        for nm, v in look.items(): print("LOOK", nm, json.dumps(v), flush=True)
        print("VERDICT beats random entries", beat, "of 100; failed on:", why, flush=True)
    Path(argv[2]).write_text(json.dumps(res, indent=1, default=str)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
