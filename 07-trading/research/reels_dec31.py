"""A640: the trading reels Akhil sent from 24 to 31 December 2026, tested on gold with his rule and double costs.
Rules, our own assumptions and the pass marks: research/reels-2026-12-31.md (written before any result).
Usage (from 07-trading): python3 research/reels_dec31.py M1.parquet SILVER_DIR GVZ.csv OUT_DIR
Research only: no server, no orders."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from learn import judge as J  # noqa: E402
from learn import market as K  # noqa: E402
from learn import sim  # noqa: E402

T = pd.Timedelta
OPENS = {"New York 9:30": ("America/New_York", "9h30min"), "COMEX 8:20": ("America/New_York", "8h20min"), "London 8:00": ("Europe/London", "8h")}
DAY_END = "23h45min"                                      # own exit asked for here; a trade in loss waits for its stop (his rule)


def m5(m):
    return m.memo("M5", lambda: bars(m, 5))


def bars(m, minutes):
    b = pd.DataFrame(dict(open=m.o, high=m.h, low=m.l, close=m.c), index=m.idx).resample(f"{minutes}min").agg(dict(open="first", high="max", low="min", close="last")).dropna()
    b["end"] = b.index + T(minutes=minutes); b["next"] = np.searchsorted(m.idx.values, b.end.values, "left"); return b


def at(m, when):
    return np.searchsorted(m.idx.values, np.asarray(when, "datetime64[ns]"), "left")


def opening(m, days, zone, clock):
    """Server time of a market's open on each server day (summer time of that market included)."""
    local = (days + T(clock)).tz_localize(zone, nonexistent="shift_forward", ambiguous=True); return K.to_server(local.tz_convert("UTC"))


def daily(m):
    """One row a server day: yesterday's high and low, the daily trend and volatility rank, all from days that had closed."""
    def make():
        d = m.bars("D1").copy(); d["trend"] = np.where(d.close > d.close.ewm(span=50, adjust=False, min_periods=50).mean(), 1, -1); d["rank"] = m.vol_rank()
        return d[["high", "low", "trend", "rank", "atr"]].shift().rename(columns=dict(high="ph", low="pl"))
    return m.memo("daily", make)


def table(m, rows, one_way=0):
    """rows: (minute the entry order goes in, side, stop price, own exit time). Stop distances outside the bot's limits are left out."""
    t = pd.DataFrame(rows, columns=["a", "side", "stop", "out"]) if rows else pd.DataFrame(columns=["a", "side", "stop", "out"])
    if one_way:
        t = t[t.side == one_way]
    t = t[t.a < len(m.idx) - 1].sort_values("a", kind="mergesort").reset_index(drop=True); a = t.a.values.astype(np.int64); s = t.side.values.astype(np.int64)
    e = m.o[a] + np.where(s > 0, sim.SPREAD, 0.0); risk = s * (e - t.stop.values.astype(float)); ok = (risk > 1.5 * sim.SPREAD) & sim.fits_min_lot(risk)
    x = np.maximum(at(m, t.out.values), a + 1); return pd.DataFrame(dict(a=a, side=s, risk=risk, x=x))[ok].reset_index(drop=True)


def play(m, t, one=True, double=True):
    if not len(t):
        return t.assign(r=[], t_in=pd.DatetimeIndex([]), t_out=pd.DatetimeIndex([]))
    a, s, k = t.a.values.astype(np.int64), t.side.values.astype(np.int64), t.risk.values; e = m.o[a] + np.where(s > 0, sim.SPREAD, 0.0)
    r, z, _, kind = sim.manage_all(m.o, m.h, m.l, m.slip, a, t.x.values.astype(np.int64), s, e, e - s * k, np.array(sim.EXITS["A"], float), sim.SPREAD, sim.BUF, one)
    t = t.assign(t_in=m.idx[a], t_out=m.idx[z], r0=r, kind=kind); t = t[t.kind >= 0].reset_index(drop=True)
    return t.assign(r=sim.net_r(t.r0.values, t.risk.values, t.side.values, t.t_in, t.t_out, double))


# ---- the rules: each returns rows for table() ----
def opening_range(m, zone, clock, minutes, window, buy_only, trend, step):
    """First close (step-minute bars) outside the range of the first `minutes` after the open; stop on the range's other side."""
    d = daily(m); days = d.index; t0 = opening(m, days, zone, clock); b = m5(m) if step == 5 else m.memo("M1", lambda: bars(m, 1)); end = b.end.values; rows = []
    i0, i1 = at(m, t0), at(m, t0 + T(minutes=minutes)); j0 = np.searchsorted(end, (t0 + T(minutes=minutes + step)).values, "left"); j1 = np.searchsorted(end, (t0 + T(minutes=minutes) + T(window)).values, "right"); c, nx = b.close.values, b.next.values
    for q in range(len(days)):
        if i1[q] - i0[q] < 0.6 * minutes or j1[q] <= j0[q]:
            continue
        hi, lo = m.h[i0[q]:i1[q]].max(), m.l[i0[q]:i1[q]].min(); w = c[j0[q]:j1[q]]; tr = d.trend.values[q]; up = w > hi; dn = (w < lo) & (not buy_only)
        if trend:
            up = up & (tr > 0); dn = dn & (tr < 0)
        k = np.flatnonzero(up | dn)
        if len(k):
            side = 1 if up[k[0]] else -1; rows.append((nx[j0[q] + k[0]], side, lo if side > 0 else hi, days[q] + T(DAY_END)))
    return rows


def sweeps(m, zone, clock, minutes, window):
    """Yesterday's low is swept and a 5-minute bar closes back above it: buy, stop $0.50 under the day's low so far. Mirror at the high."""
    d = daily(m); days = d.index; t1 = opening(m, days, zone, clock) + T(minutes=minutes); b = m5(m); end = b.end.values; j0, j1 = np.searchsorted(end, t1.values, "right"), np.searchsorted(end, (t1 + T(window)).values, "right"); rows = []
    h, l, c, nx, st = b.high.values, b.low.values, b.close.values, b.next.values, np.searchsorted(b.index.values, days.values, "left")
    for q in range(len(days)):
        ph, pl = d.ph.values[q], d.pl.values[q]
        if not np.isfinite(ph) or j1[q] <= j0[q]:
            continue
        w = slice(j0[q], j1[q]); k = np.flatnonzero((l[w] < pl) & (c[w] > pl)); z = np.flatnonzero((h[w] > ph) & (c[w] < ph))
        if len(k):
            j = j0[q] + k[0]; rows.append((nx[j], 1, l[st[q]:j + 1].min() - 0.5, days[q] + T(DAY_END)))
        if len(z):
            j = j0[q] + z[0]; rows.append((nx[j], -1, h[st[q]:j + 1].max() + 0.5, days[q] + T(DAY_END)))
    return rows


def range_break(m, kind):
    """B3: first 5-minute close outside the Asian session, yesterday's or the last 24 hours' range, 10:00 to 20:00 server; stop 1.5 hourly ATR."""
    d = daily(m); days = d.index; b = m5(m); end = b.end.values; h1 = m.bars("H1"); rows = []; c, nx = b.close.values, b.next.values
    j0, j1 = np.searchsorted(end, (days + T("10h5min")).values, "left"), np.searchsorted(end, (days + T("20h")).values, "right"); a0, a1 = at(m, days + T("2h")), at(m, days + T("9h")); y0 = at(m, days + T("10h")); hx = m.last_closed("H1", (days + T("10h")).values)
    for q in range(len(days)):
        if hx[q] < 30 or j1[q] <= j0[q]:
            continue
        if kind == "Asian session":
            if a1[q] - a0[q] < 200:
                continue
            hi, lo = m.h[a0[q]:a1[q]].max(), m.l[a0[q]:a1[q]].min()
        elif kind == "yesterday":
            hi, lo = d.ph.values[q], d.pl.values[q]
        else:
            hi, lo = h1.high.values[hx[q] - 23:hx[q] + 1].max(), h1.low.values[hx[q] - 23:hx[q] + 1].min()
        w = c[j0[q]:j1[q]]; k = np.flatnonzero((w > hi) | (w < lo))
        if len(k) and np.isfinite(hi) and y0[q] < len(m.idx):
            side = 1 if w[k[0]] > hi else -1; rk = 1.5 * h1.atr.values[hx[q]]; a = nx[j0[q] + k[0]]
            if a < len(m.idx) - 1:
                rows.append((a, side, m.o[a] + (sim.SPREAD if side > 0 else 0) - side * rk, days[q] + T(DAY_END), d["rank"].values[q]))
    return rows


def silver_z(m, folder, days_back):
    """How far gold stands from silver: ln gold minus beta x ln silver, in standard deviations of the last days_back days. Hourly, closed bars."""
    s = pd.concat([pd.read_parquet(f) for f in sorted(Path(folder).glob("OANDA_XAGUSD*.parquet"))]); ix = K.to_server(pd.to_datetime(s["time"], unit="s", utc=True)); sv = pd.Series(s["close"].astype(float).values, index=ix).sort_index(); sv = sv[~sv.index.duplicated()]
    g = m.bars("H1").close; y, x = np.log(g), np.log(sv.reindex(g.index).ffill(limit=6)); n = days_back * 23; cov = y.rolling(n).cov(x); beta = cov / x.rolling(n).var(); e = y - beta * x
    alpha = y.rolling(n).mean() - beta * x.rolling(n).mean(); sd = np.sqrt((y.rolling(n).var() - beta * cov).clip(lower=1e-12)); return (e - alpha) / sd


def pairs(m, z, level=2.0):
    h = m.bars("H1"); v = z.reindex(h.index).values; p = np.r_[np.nan, v[:-1]]; buy = (p <= -level) & (v > -level); sell = (p >= level) & (v < level); nx = h.next.values; rows = []
    up = np.flatnonzero(v >= 0); dn = np.flatnonzero(v <= 0); atr4 = m.bars("H4").atr.values; j4 = m.last_closed("H4", h.end.values)
    for i in np.flatnonzero(buy | sell):
        a = nx[i]
        if a >= len(m.idx) - 1 or j4[i] < 20:
            continue
        side = 1 if buy[i] else -1; w = up if side > 0 else dn; k = np.searchsorted(w, i, "right"); out = h.end.values[w[k]] if k < len(w) else m.idx.values[-1]; rows.append((a, side, m.o[a] - side * 2 * atr4[j4[i]], out))
    return rows


def gvz(path, days):
    """CBOE gold volatility index known on each server day: the value of a day is used from the second midnight after it."""
    g = pd.read_csv(path); g.columns = ["date", "v"]; v = pd.Series(pd.to_numeric(g.v, errors="coerce").values, index=pd.to_datetime(g.date) + T(days=2)).dropna().sort_index(); return v.reindex(days, method="ffill", limit=7)


def walls(m, vol, period, mode):
    """Expected range from gold's own implied volatility, around the day's or week's opening price. Fade: a 15-minute bar reaches the wall and
    closes back inside. Follow: it closes outside. First one each side a period; stop 1.5 hourly ATR; out at the period's end."""
    b = m.bars("M15"); day = b.index.normalize(); g = day if period == "day" else day - pd.to_timedelta(day.weekday, unit="D"); f = pd.Series(np.arange(len(b)), index=g); first = f.groupby(level=0).first(); op = b.open.values[first.reindex(g).values]
    days = pd.DatetimeIndex(first.index); v = gvz(vol, days).reindex(g).values; em = op * v / 100 * np.sqrt((1 if period == "day" else 5) / 252); hi, lo = op + em, op - em; h, l, c = b.high.values, b.low.values, b.close.values
    up, dn = ((l <= lo) & (c > lo), (h >= hi) & (c < hi)) if mode == "fade" else (c > hi, c < lo); h1 = m.bars("H1"); j = m.last_closed("H1", b.end.values); rows = []
    for flag, side in ((up, 1), (dn, -1)):
        k = pd.Series(np.arange(len(b))[flag], index=g[flag]).groupby(level=0).first()
        for when, i in k.items():
            a = b.next.values[i]
            if a < len(m.idx) - 1 and j[i] >= 20:
                rows.append((a, side, m.o[a] - side * 1.5 * h1.atr.values[j[i]], when + (T(DAY_END) if period == "day" else T("4D") + T("22h"))))
    return rows


@sim.njit(cache=True)
def basket(o, h, l, side, step, mult, target, lot0, bal0, spread):
    """Grid (mult 1) or martingale (mult 2): adds every `step` dollars against it, closes all when the average is `target` ahead. No stop, as in
    the reel. Counts how often a $10,000 account would have been emptied (it starts again each time)."""
    bal = bal0; blown = 0; lots = 0.0; cost = 0.0; last = 0.0; size = lot0; most = 0; n = 0; worst = 0.0; wins = 0; first = -1
    for i in range(len(o)):
        if lots == 0.0:
            px = o[i] + (spread if side > 0 else 0); lots = lot0; cost = px * lot0; last = px; size = lot0; n = 1
        adv = l[i] if side > 0 else h[i] + spread
        while n < 60 and side * (last - adv) >= step:
            size *= mult; last -= side * step; lots += size; cost += last * size; n += 1
            if side * (cost / lots - adv) * lots * 100 >= bal:
                break
        most = max(most, n); fl = side * (adv - cost / lots) * lots * 100; worst = min(worst, fl)
        if bal + fl <= 0:
            blown += 1; bal = bal0; lots = 0.0
            if first < 0: first = i
            continue
        tp = cost / lots + side * target; fav = h[i] if side > 0 else l[i] + spread
        if side * (fav - tp) >= 0:
            bal += target * lots * 100; lots = 0.0; wins += 1
    return blown, bal, most, worst, wins, first


def copies(m, t, runs=100, seed=5):
    """Mean R of the same entries (minute of the day, side, stop distance, holding time) on random days of the same year."""
    rng = np.random.default_rng(seed); day = pd.DatetimeIndex(t.t_in).normalize(); mi = (pd.DatetimeIndex(t.t_in) - day).values; yr = day.year.values; d = pd.DatetimeIndex(np.unique(m.idx.values.astype("datetime64[D]"))); by = {y: d[d.year == y].values.astype("datetime64[ns]") for y in np.unique(yr)}; hold = t.x.values - t.a.values; out = []
    for _ in range(runs):
        w = np.array([by[y][rng.integers(len(by[y]))] for y in yr]) + mi; a = at(m, w); ok = a < len(m.idx) - 1; ok[ok] &= (m.idx.values[a[ok]] - w[ok]) <= np.timedelta64(60, "m")
        out.append(play(m, pd.DataFrame(dict(a=a, side=t.side.values, risk=t.risk.values, x=np.minimum(a + hold, len(m.idx))))[ok], one=False).r.mean())
    return np.array(out)


def rules(m, silver, vol):
    """name -> table of signals. Every variant that is tested is in this list, and all are counted."""
    R = {}
    for nm, (zone, clock) in OPENS.items():
        base = opening_range(m, zone, clock, 30, "4h", True, True, 5); sw = sweeps(m, zone, clock, 30, "4h")
        R[f"A1 {nm}: 30-minute range, buys in an uptrend"] = table(m, base); R[f"A1 {nm}: sweep of yesterday's high or low"] = table(m, sw); R[f"A1 {nm}: both together"] = table(m, base + sw)
        first = opening_range(m, zone, clock, 15, "2h", False, False, 1); R[f"A2 {nm}: first 15-minute bar, held for the day"] = table(m, first)
        R[f"A2 {nm}: the same, only with the daily trend"] = table(m, opening_range(m, zone, clock, 15, "2h", False, True, 1))
    for kind in ("Asian session", "yesterday", "last 24 hours"):
        q = range_break(m, kind); R[f"B3 break of {kind}"] = table(m, [x[:4] for x in q])
        for vn, lo, hi in (("calm", -1, 1 / 3), ("normal", 1 / 3, 2 / 3), ("wild", 2 / 3, 2)):
            for sn, sd in (("buys", 1), ("sells", -1)):
                R[f"B3 break of {kind}, {vn} market, {sn}"] = table(m, [x[:4] for x in q if lo < x[4] <= hi], sd)
    for n in (20, 60):
        R[f"A3 gold against silver, {n} days, back from 2 deviations"] = table(m, pairs(m, silver_z(m, silver, n)))
    for p in ("day", "week"):
        for mode in ("fade", "follow"):
            R[f"A5 implied-volatility wall of the {p}, {mode}"] = table(m, walls(m, vol, p, mode))
    return R


def leak(m1, silver, vol, whole, cuts=12, seed=9):
    """B2: cut the prices at a random moment and work the signals out again. Every signal before the cut must be the same."""
    rng = np.random.default_rng(seed); bad = checked = 0
    for c in rng.integers(len(m1) // 3, len(m1) - 5000, cuts):
        lo = max(0, c - 700_000); z = K.Market(m1.iloc[lo:c]); part = rules(z, silver, vol); warm, last = m1.index[lo] + T("560D"), m1.index[c - 1] - T("1D")
        for k, t in part.items():
            def pick(q, idx):
                w = idx[q.a.values]; return {(str(x), int(s), round(float(r), 1)) for x, s, r in zip(w, q.side, q.risk) if warm < x < last}
            u, v = pick(t, z.idx), pick(whole[k], m1.index); checked += len(v)
            if len(u ^ v) > 0.01 * max(1, len(v)):
                bad += 1; print("LEAK?", k, len(u ^ v), "of", len(v), list(u ^ v)[:3], flush=True)
    return checked, bad


def main(argv):
    m1 = K.load_parquet(argv[0]); m = K.Market(m1); out = Path(argv[3]); out.mkdir(parents=True, exist_ok=True); print("PRICES", m.idx[0], m.idx[-1], len(m.idx), flush=True); M = J.MARKS["learn"]; U = J.MARKS["unseen"]
    R = rules(m, argv[1], argv[2]); n, bad = leak(m1, argv[1], argv[2], R); print("LEAK_TEST signals compared", n, "rules that changed", bad, flush=True); res = {"tests": len(R), "leak_checked": n, "leak_bad": bad, "rules": {}}
    looks = 0
    for k, t in R.items():
        full = play(m, t); a = J.part(full, J.LEARN); v = J.numbers(full, J.LEARN); one = J.numbers(play(m, t, double=False), J.LEARN); why = []
        if v["trades"] < M["trades"]: why.append("too few trades")
        if v["net_r"] <= 0: why.append("loses after costs")
        elif v["pf"] < M["pf"]: why.append("wins too small for its losses")
        if v["good_years"] < M["good_years"]: why.append("too many losing years")
        if v["t"] < M["t_read"]: why.append("could be luck")
        if v["trades"]: v["beats"] = int((copies(m, a) < a.r.mean()).sum())
        if not why and v["beats"] < M["beats"]: why.append("random entries do as well")
        row = dict(learn=v, learn_normal_costs=one["net_r"], why="; ".join(why))
        if not why:
            looks += 1; u = J.numbers(full, J.UNSEEN); w = J.numbers(full, J.WEAK); uw = []; u["luck"] = J.luck(J.weekly(J.part(full, J.UNSEEN), J.UNSEEN)); u["beats"] = int((copies(m, J.part(full, J.UNSEEN)) < J.part(full, J.UNSEEN).r.mean()).sum())
            for flag, text in ((u["trades"] < U["trades"], "too few trades"), (u["net_r"] <= 0, "loses after costs"), (u["pf"] < U["pf"], "wins too small for its losses"), (u["good_years"] < U["good_years"], "too many losing years"), (u["drop_r"] > U["drop_r"], "losing stretch too deep"),
                               (w["net_r"] < 0, "loses in 2025-2026"), (u["beats"] < U["beats"], "random entries do as well"), (u["luck"] > U["luck"] / len(R), "could be luck")):
                if flag: uw.append(text)
            row.update(unseen=u, weak=w, why="; ".join(uw), passed=not uw)
        res["rules"][k] = row; print("RULE", k, json.dumps(row), flush=True)
    res["unseen_looks"] = looks; G = {}
    for nm, mult in (("grid, equal lots", 1.0), ("martingale, doubling", 2.0)):
        for step in (5.0, 10.0):
            for sd, s in (("buy", 1), ("sell", -1)):
                b = basket(m.o, m.h, m.l, s, step, mult, 2.0, 0.01, 10_000.0, sim.SPREAD); G[f"{nm}, ${step:.0f} step, {sd}"] = dict(emptied=int(b[0]), balance_now=round(b[1]), most_orders=int(b[2]), baskets_won=int(b[4]), first_emptied=str(m.idx[b[5]]) if b[5] >= 0 else "never"); print("BASKET", nm, step, sd, G[f"{nm}, ${step:.0f} step, {sd}"], flush=True)
    res["baskets"] = G; (out / "reels-2026-12-31.json").write_text(json.dumps(res, indent=1, default=str)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
