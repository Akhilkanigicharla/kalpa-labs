"""A630: turns a rule in the template (spec.py) into signals on closed bars. Nothing here runs text or code from outside."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import sim
from .market import MIN, Market

MAX_HOLD_DAYS = 30                                        # a rule without an own exit asks for one after 30 days (closes only in profit)


def _mode(up, dn, mode):
    return (up, dn) if mode == "follow" else (dn, up)


def _cross_up(a, b):
    p = np.r_[False, (a <= b)[:-1]]; return (a > b) & p


def trigger(m: Market, s: dict):
    """-> buy, sell: true on the bar whose close gives the signal."""
    b = m.bars(s["tf"]); q = s["trigger"]; c, h, l, o = b.close.values, b.high.values, b.low.values, b.open.values; k = q["type"]; no = np.zeros(len(b), bool)
    if k == "breakout":
        hi = b.high.rolling(q["n"]).max().shift().values; lo = b.low.rolling(q["n"]).min().shift().values
        return _cross_up(c, hi), _cross_up(-c, -lo)
    if k == "ma_cross":
        f, w = m.ema(s["tf"], q["fast"]), m.ema(s["tf"], q["slow"]); return _cross_up(f, w), _cross_up(-f, -w)
    if k == "rsi":                                       # fade: buy when it drops under the level, sell above 100 - level
        r = m.rsi(s["tf"], q["n"]); return _cross_up(-r, np.full(len(r), -float(q["level"]))), _cross_up(r, np.full(len(r), 100.0 - q["level"]))
    if k == "band":
        mu = b.close.rolling(q["n"]).mean().values; sd = b.close.rolling(q["n"]).std().values
        return _mode(_cross_up(c, mu + q["k"] * sd), _cross_up(-c, -(mu - q["k"] * sd)), q["mode"])
    if k == "prior_level":
        d = b.resample("1D" if q["period"] == "day" else "W-SAT").agg(dict(high="max", low="min")).dropna()
        g = b.index.normalize() if q["period"] == "day" else b.index.to_period("W-SAT").end_time.normalize()
        ph = d.high.shift().reindex(g).values; pl = d.low.shift().reindex(g).values
        if q["mode"] == "follow":
            return _cross_up(c, ph), _cross_up(-c, -pl)
        return (l < pl) & (c > pl), (h > ph) & (c < ph)   # swept the level and closed back inside
    if k == "session_break":
        ny = b.index - pd.Timedelta("7h"); age = (ny.hour + ny.minute / 60 - q["start"]).values % 24
        day = np.asarray((ny - pd.to_timedelta(age, unit="h")).round("1h")); inside = age < q["length"]
        r = pd.DataFrame(dict(h=np.where(inside, h, np.nan), l=np.where(inside, l, np.nan)), index=day).groupby(level=0).agg(dict(h="max", l="min"))
        hi, lo = r.h.reindex(day).values, r.l.reindex(day).values; live = (age >= q["length"]) & (age < q["length"] + q["window"])
        up, dn = live & (c > hi), live & (c < lo)
        first = ~pd.Series(up | dn, index=day).groupby(level=0).cumsum().gt(1).values      # the first close outside the range only
        return _mode(up & first, dn & first, q["mode"])
    if k == "streak":
        up = pd.Series(c > o).rolling(q["n"]).sum().values == q["n"]; dn = pd.Series(c < o).rolling(q["n"]).sum().values == q["n"]
        return _mode(up & ~np.r_[False, up[:-1]], dn & ~np.r_[False, dn[:-1]], q["mode"])
    if k == "big_bar":
        a = np.r_[np.nan, b.atr.values[:-1]]; return _mode(c - o > q["k"] * a, o - c > q["k"] * a, q["mode"])
    if k == "inside_break":
        ph, pl = np.r_[np.nan, h[:-1]], np.r_[np.nan, l[:-1]]; mh, ml = np.r_[np.nan, np.nan, h[:-2]], np.r_[np.nan, np.nan, l[:-2]]
        ins = (ph <= mh) & (pl >= ml); return ins & (c > mh), ins & (c < ml)
    if k == "momentum":
        x = c - b.close.shift(q["n"]).values; z = np.zeros(len(x)); return _cross_up(x, z), _cross_up(-x, z)
    if k == "clock":
        ny = pd.DatetimeIndex(b.end) - pd.Timedelta("7h"); hit = np.asarray((ny.hour == q["hour"]) & (ny.minute == 0)); return hit, hit
    return no, no


def filt(m: Market, s: dict, f: dict):
    """-> buy allowed, sell allowed, on the rule's own bars, read at each bar's close."""
    b = m.bars(s["tf"]); k = f["type"]; yes = np.ones(len(b), bool); when = b.end.values

    def at(tf, x):
        j = m.last_closed(tf, when); v = np.asarray(x, float)[np.maximum(j, 0)]; return np.where(j >= 0, v, np.nan)
    if k in ("trend", "against_trend"):
        d = at(f["tf"], m.bars(f["tf"]).close.values - m.ema(f["tf"], f["n"])); return (d > 0, d < 0) if k == "trend" else (d < 0, d > 0)
    if k == "momentum":
        c = m.bars(f["tf"]).close; d = at(f["tf"], (c - c.shift(f["n"])).values); return d > 0, d < 0
    if k == "adx":
        v = at(f["tf"], m.adx(f["tf"])); ok = v > f["level"] if f["side"] == "above" else v < f["level"]; return ok, ok
    if k == "vol_rank":
        v = at("D1", m.vol_rank()); ok = v > f["level"] if f["side"] == "above" else v < f["level"]; return ok, ok
    if k == "hours":
        ny = pd.DatetimeIndex(when) - pd.Timedelta("7h"); ok = np.asarray((ny.hour + ny.minute / 60 - f["start"]) % 24 < f["length"]); return ok, ok
    if k == "weekday":
        ok = np.asarray((pd.DatetimeIndex(when) - pd.Timedelta(minutes=1)).weekday != ["Mon", "Tue", "Wed", "Thu", "Fri"].index(f["skip"])); return ok, ok
    if k == "rsi_side":
        r = m.rsi(s["tf"], f["n"]); return r > f["level"], r < 100 - f["level"]
    if k == "candle":
        o, h, l, c = (b[x].values for x in ("open", "high", "low", "close")); big = abs(c - o) >= 0.5 * (h - l); return big & (c > o), big & (c < o)
    return yes, yes


def own_exit(m: Market, s: dict, bar: np.ndarray, side: np.ndarray, a: np.ndarray) -> np.ndarray:
    """Minute at which the rule asks to close (sim closes only in profit)."""
    b = m.bars(s["tf"]); nx = b.next.values; e = s["exit"]; n = len(m.idx)
    cap = np.searchsorted(m.idx.values, m.idx.values[np.minimum(a, n - 1)] + np.timedelta64(MAX_HOLD_DAYS, "D"), "left")
    if e["type"] == "time":
        x = np.where(bar + e["bars"] < len(b), nx[np.minimum(bar + e["bars"], len(b) - 1)], n)
    elif e["type"] == "channel":
        lo = b.low.rolling(e["n"]).min().shift().values; hi = b.high.rolling(e["n"]).max().shift().values; c = b.close.values

        def nxt(flag):                                   # first bar after each bar with the flag
            at = np.where(flag, np.arange(len(flag)), len(flag)); f = np.minimum.accumulate(at[::-1])[::-1]; return np.r_[f[1:], len(flag)]
        j = np.where(side > 0, nxt(c < lo)[bar], nxt(c > hi)[bar]); x = np.where(j < len(b), nx[np.minimum(j, len(b) - 1)], n)
    else:
        x = cap
    return np.maximum(np.minimum(x, cap), a + 1)


def signals(m: Market, s: dict) -> pd.DataFrame:
    """One row a signal, in time order: bar, side, a (entry minute), x (own exit minute), risk ($ an ounce)."""
    b = m.bars(s["tf"])
    with np.errstate(invalid="ignore"):
        buy, sell = trigger(m, s)
        for f in s["filters"]:
            x, y = filt(m, s, f); buy = buy & x; sell = sell & y
    if s["side"] == "buy":
        sell = np.zeros(len(b), bool)
    if s["side"] == "sell":
        buy = np.zeros(len(b), bool)
    both = buy & sell; buy, sell = buy & ~both, sell & ~both
    i = np.flatnonzero(buy | sell); a = b.next.values[i]; ok = (a < len(m.idx) - 1) & np.isfinite(b.atr.values[i]); i, a = i[ok], a[ok]
    wait = (m.idx.values[a] - b.end.values[i]).astype("timedelta64[m]").astype(int); risk = s["stop_atr"] * b.atr.values[i]
    ok = (wait <= 5) & (risk > 1.5 * sim.SPREAD) & sim.fits_min_lot(risk); i, a, risk = i[ok], a[ok], risk[ok]   # market open, stop not inside the costs
    side = np.where(buy[i], 1, -1); return pd.DataFrame(dict(bar=i, side=side, a=a, x=own_exit(m, s, i, side, a), risk=risk))


def trades(m: Market, s: dict, double=True, t: pd.DataFrame | None = None, one=True) -> pd.DataFrame:
    """The rule's trades with net R (all costs). One open trade a rule."""
    t = signals(m, s) if t is None else t
    if not len(t):
        return t.assign(r=[], t_in=[], t_out=[], kind=[])
    a, side, risk = t.a.values.astype(np.int64), t.side.values.astype(np.int64), t.risk.values
    entry = m.o[a] + np.where(side > 0, sim.SPREAD, 0.0); stop = entry - side * risk
    r, e, pk, kind = sim.manage_all(m.o, m.h, m.l, m.slip, a, t.x.values.astype(np.int64), side, entry, stop, np.array(sim.EXITS[s["lock"]], float), sim.SPREAD, sim.BUF, one)
    t = t.assign(r0=r, e=e, peak=pk, kind=kind, t_in=m.idx[a], t_out=m.idx[e]); t = t[t.kind >= 0].reset_index(drop=True)
    return t.assign(r=sim.net_r(t.r0.values, t.risk.values, t.side.values, t.t_in, t.t_out, double))


__all__ = ["signals", "trades", "trigger", "filt", "own_exit", "MIN"]
