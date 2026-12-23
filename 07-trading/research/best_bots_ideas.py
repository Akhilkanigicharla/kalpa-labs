"""A507: ideas from the best live gold bots, tested against v1.8 (19 Dec 2026, Akhil: "found best algo bots ... enhance our gold bot").

Where the ideas come from (public pages and licensed open source only; no MQL5 product was downloaded, decompiled or copied):
  - Gold Reaper V2 (MQL5 signal 2265877, 112 weeks live, PF 2.01, DD 16.9%): breakouts of key levels with pending orders, a
    "fake breakout" filter, trailing stop.               -> P (prior-day high/low stop orders), F (false-break exit), T (trail)
  - Range Breakout EA / Prop Firm Gold EA (signal 2271995): quiet-hours range, trade the breakout, close late in the day.
    GoldScalperM15 (github Kla1524, MIT): Asian range 00-08 server, M15 close beyond, close 20:00 server.  -> A (Asian range)
  - gold-london-breakout (github LosFrost13, MIT): London 08-11 range, M15 close beyond in the daily EMA50 trend. -> L
  - Papers: Gao, Han, Li & Zhou 2018 (JFE) intraday momentum; Jin et al. 2020 and Ma et al. 2025 (gold futures). -> M
    Blose, Gondhalekar & Kort 2018 (overnight gold returns positive, day negative). -> D (Asia long drift), B (bias filter)
  - Volatility persists, direction does not (datxbt tick study; time-series momentum literature).  -> V (vol-scaled size)

Method (fixed before the run, per the 20-quant-mistakes standard of PR 129):
  - Public OANDA XAU_USD 1-minute prices, server clock (New York + 7 h) like the EA. Entry at the next minute's open,
    0.20 spread paid on every trade, stop checked before target inside a minute, news/rollover gate from live_gates.
  - Each idea has 2-6 variants whose numbers come from the sources, not from this data. Variant choice is walk-forward:
    for each year from 2016 the variant with the best stress R/trade over all earlier years (from 2009) is traded that
    year. Every variant's own numbers are printed too, so the number of tries is visible.
  - Standalone gate: walk-forward stream 2016 on has >= 200 trades and stress R/trade > 0; random-direction null.
  - Bot gate: added to v1.8 (fixed $10K, as the demo is sized) it must beat v1.8 on $ and on PF at double costs in at
    least 3 of 4 periods (2016-20, 2021-24, 2025 on, last 12 months) with a max drawdown no bigger than v1.8's.
Usage (from 07-trading): python3 research/best_bots_ideas.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import new_families as N  # noqa: E402
import quick_exits_v15 as Q  # noqa: E402
import stack_hours_v17 as S  # noqa: E402

SP = Q.SPREAD
STRESS = LA.STRESS_EXTRA
WF_FROM = 2016
PERIODS = (("2016-2020", "2016-01-01", "2021-01-01"), ("2021-2024", "2021-01-01", "2025-01-01"), ("2025 on", "2025-01-01", "2100-01-01"))


# ---------- market arrays ----------
class Mkt:
    def __init__(self, m: pd.DataFrame, closed: np.ndarray):
        self.m = m; self.idx = m.index; self.o = m.open.values; self.h = m.high.values; self.l = m.low.values; self.c = m.close.values
        self.closed = closed; self.n = len(m)
        self.day = m.index.normalize()                                   # server day (starts 17:00 New York)
        self.mins = np.asarray(m.index.hour * 60 + m.index.minute, dtype=np.int64)
        dd = m.groupby(self.day).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"))
        dd = dd[dd.index.dayofweek < 5]
        pc = dd.close.shift()
        tr = pd.concat([dd.high - dd.low, (dd.high - pc).abs(), (dd.low - pc).abs()], axis=1).max(axis=1)
        dd["atr_prev"] = tr.rolling(14).mean().shift()                   # known at the day's open
        dd["ema50_prev"] = dd.close.ewm(span=50, adjust=False).mean().shift()
        dd["close_prev"] = dd.close.shift(); dd["high_prev"] = dd.high.shift(); dd["low_prev"] = dd.low.shift()
        ret = np.log(dd.close).diff()
        dd["vol20_prev"] = ret.rolling(20).std().shift()
        self.dd = dd
        starts = np.searchsorted(self.day.values, dd.index.values, "left"); ends = np.searchsorted(self.day.values, dd.index.values, "right")
        self.span = dict(zip(dd.index, zip(starts, ends)))

    def at(self, d, hhmm: int) -> int:
        """First minute index of server day d at or after hhmm (minutes since 00:00)."""
        a, b = self.span[d]
        return a + int(np.searchsorted(self.mins[a:b], hhmm, "left"))


# ---------- one trade ----------
try:
    from numba import njit
except ImportError:                                                      # local smoke tests without numba
    def njit(*a, **kw):
        return (lambda f: f) if not (len(a) == 1 and callable(a[0])) else a[0]


@njit(cache=True)
def _sim(o, h, l, c, mins, i, s, entry, stop, tp, x, be_at, trail, back_in, sp, lock=0.1, fo_j=-1):
    risk = (entry - stop) * s
    cur = stop; peak = 0.0
    for j in range(i, x):
        if s > 0:
            if l[j] <= cur:
                return (min(cur, o[j]) if j > i else cur), j
            if tp == tp and h[j] >= tp:
                return tp, j
            best = (h[j] - entry) / risk
        else:
            if h[j] + sp >= cur:
                return (max(cur, o[j] + sp) if j > i else cur), j
            if tp == tp and l[j] + sp <= tp:
                return tp, j
            best = (entry - l[j] - sp) / risk
        chk = (j == fo_j) if fo_j >= 0 else ((mins[j] % 15 == 14) if fo_j == -2 else (mins[j] % 5 == 4))
        if back_in == back_in and chk and j + 1 < x and ((s > 0 and c[j] < back_in) or (s < 0 and c[j] > back_in)):
            return (o[j + 1] if s > 0 else o[j + 1] + sp), j + 1
        if best > peak:
            peak = best
            if be_at == be_at and peak >= be_at:
                lk = entry + s * lock * risk
                cur = max(cur, lk) if s > 0 else min(cur, lk)
                if trail == trail:
                    tr = entry + s * (peak - trail) * risk
                    cur = max(cur, tr) if s > 0 else min(cur, tr)
    return (o[x] if s > 0 else o[x] + sp), x


def sim(k: Mkt, i: int, s: int, entry: float, stop: float, tp: float, x: int, be_at=np.nan, trail=np.nan, back_in=np.nan):
    """Manage one trade from minute i (entry already filled at `entry`) to time exit at minute x.
    Stop before target inside a minute. be_at/trail in R from the best price, checked from the next minute; breakeven
    locks +0.1R. back_in: exit at the next minute's open after an M5 close back on the wrong side of this level."""
    risk = (entry - stop) * s
    if not risk >= N.MIN_RISK or x <= i:
        return None
    ex, j = _sim(k.o, k.h, k.l, k.c, k.mins, int(i), int(s), float(entry), float(stop), float(tp), int(x),
                 float(be_at), float(trail), float(back_in), float(SP), 0.1, -1)
    return ex, int(j), risk


def row(k, name, i, s, entry, stop, res):
    ex, j, risk = res
    return dict(t_in=k.idx[i], t_out=k.idx[j], side=s, entry=entry, stop=stop, r=(ex - entry) * s / risk, risk=risk, name=name)


def market_fill(k, i, s):
    return k.o[i] + SP if s > 0 else k.o[i]


# ---------- ideas: each returns a trade list for one variant ----------
def range_breakout(k: Mkt, name, r0, r1, w0, w1, exit_hhmm, width=(0.3, 1.2), stop_mode="far", tp_r=np.nan, trend=False,
                   be_at=np.nan, trail=np.nan, false_exit=False):
    """Range = high/low of server minutes [r0, r1); first M5 close beyond it inside [w0, w1); enter next minute's open.
    stop_mode far = other side of the range, mid = range middle. One trade a day."""
    rows = []
    for d, z in k.dd.iterrows():
        atr = z.atr_prev
        if not atr == atr:
            continue
        a, b = k.at(d, r0), k.at(d, r1)
        if b - a < 60:
            continue
        hi, lo = k.h[a:b].max(), k.l[a:b].min(); wd = hi - lo
        if not (width[0] * atr <= wd <= width[1] * atr):
            continue
        p, q, x = k.at(d, w0), k.at(d, w1), k.at(d, exit_hhmm)
        x = min(x, k.span[d][1] - 1)
        cc = k.c[p:q]; mm = k.mins[p:q]
        up = np.flatnonzero((cc > hi) & (mm % 5 == 4)); dn = np.flatnonzero((cc < lo) & (mm % 5 == 4))
        f_up = up[0] if len(up) else 10**9; f_dn = dn[0] if len(dn) else 10**9
        if f_up == f_dn:
            continue
        s, f = (1, f_up) if f_up < f_dn else (-1, f_dn)
        if trend and not ((z.close_prev > z.ema50_prev) == (s > 0)):
            continue
        i = p + f + 1
        if i >= x or k.closed[i]:
            continue
        entry = market_fill(k, i, s)
        stop = (lo if s > 0 else hi + SP) if stop_mode == "far" else ((hi + lo) / 2 if s > 0 else (hi + lo) / 2 + SP)
        tp = entry + s * tp_r * abs(entry - stop) if tp_r == tp_r else np.nan
        res = sim(k, i, s, entry, stop, tp, x, be_at, trail, (hi if s > 0 else lo) if false_exit else np.nan)
        if res:
            rows.append(row(k, name, i, s, entry, stop, res))
    return pd.DataFrame(rows)


def prior_day_levels(k: Mkt, name, buf_atr, stop_atr, tp_r, w0=10 * 60, w1=21 * 60, exit_hhmm=23 * 60 + 30, be_at=np.nan, trail=np.nan, false_exit=False):
    """Stop orders at yesterday's high + buf and low - buf, live [w0, w1); first touch fills (at the level or a worse
    open). Stop stop_atr x daily ATR, target tp_r R. One trade a day (the other order is cancelled on the first fill)."""
    rows = []
    for d, z in k.dd.iterrows():
        atr = z.atr_prev
        if not atr == atr or not z.high_prev == z.high_prev:
            continue
        up_l, dn_l = z.high_prev + buf_atr * atr, z.low_prev - buf_atr * atr
        p, q, x = k.at(d, w0), k.at(d, w1), min(k.at(d, exit_hhmm), k.span[d][1] - 1)
        if q <= p:
            continue
        # skip a day that opens already outside the levels (gap: the level is not a fresh break)
        if k.o[p] + SP >= up_l or k.o[p] <= dn_l:
            continue
        up = np.flatnonzero(k.h[p:q] + SP >= up_l); dn = np.flatnonzero(k.l[p:q] <= dn_l)
        f_up = up[0] if len(up) else 10**9; f_dn = dn[0] if len(dn) else 10**9
        if f_up == f_dn:
            continue
        s, f = (1, f_up) if f_up < f_dn else (-1, f_dn)
        i = p + f
        if k.closed[i]:
            continue
        entry = max(up_l, k.o[i] + SP) if s > 0 else min(dn_l, k.o[i])
        stop = entry - s * stop_atr * atr
        tp = entry + s * tp_r * stop_atr * atr if tp_r == tp_r else np.nan
        res = sim(k, i, s, entry, stop, tp, x, be_at, trail, (z.high_prev if s > 0 else z.low_prev) if false_exit else np.nan)
        if res:
            rows.append(row(k, name, i, s, entry, stop, res))
    return pd.DataFrame(rows)


def intraday_momentum(k: Mkt, name, first=(15 * 60 + 20, 15 * 60 + 50), enter=20 * 60, leave=20 * 60 + 30, strong=False, stop_atr=0.25):
    """COMEX day session (08:20-13:30 New York = 15:20-20:30 server). Signal = return from yesterday's 20:30 server
    close to today's 15:50 (first half hour, Gao et al. 2018 definition incl. overnight). Trade its sign from `enter`
    to `leave`. strong: only when |signal| is above its median of the previous 250 days. Stop stop_atr x daily ATR."""
    rows = []; prev_close = None; hist = []
    for d, z in k.dd.iterrows():
        a, b = k.span[d]
        e = k.at(d, first[1]); i = k.at(d, enter); x = k.at(d, leave); cl = k.at(d, 20 * 60 + 30)
        ok = e < b and i < b and x < b and x > i and prev_close is not None and z.atr_prev == z.atr_prev
        if ok:
            sig = np.log(k.o[e] / prev_close); s = 1 if sig > 0 else -1
            take = sig != 0 and (not strong or (len(hist) >= 100 and abs(sig) > np.median(hist[-250:])))
            hist.append(abs(sig))
            if take and not k.closed[i]:
                entry = market_fill(k, i, s); stop = entry - s * stop_atr * z.atr_prev
                res = sim(k, i, s, entry, stop, np.nan, x)
                if res:
                    rows.append(row(k, name, i, s, entry, stop, res))
        prev_close = k.o[cl] if cl < b else prev_close
    return pd.DataFrame(rows)


def asia_drift(k: Mkt, name, enter=1 * 60 + 5, leave=9 * 60, stop_atr=0.5, trend=False):
    """Long through Eastern hours (Blose et al. 2018; Donati & Jung 2019): buy at `enter`, sell at `leave` server time."""
    rows = []
    for d, z in k.dd.iterrows():
        if not z.atr_prev == z.atr_prev:
            continue
        if trend and not z.close_prev > z.ema50_prev:
            continue
        a, b = k.span[d]; i = k.at(d, enter); x = k.at(d, leave)
        if x >= b or x <= i or k.closed[i]:
            continue
        entry = market_fill(k, i, 1); stop = entry - stop_atr * z.atr_prev
        res = sim(k, i, 1, entry, stop, np.nan, x)
        if res:
            rows.append(row(k, name, i, 1, entry, stop, res))
    return pd.DataFrame(rows)


def idea_variants(k: Mkt) -> dict:
    H = 60
    A = dict(r0=1 * H, r1=10 * H, w0=10 * H, w1=13 * H, exit_hhmm=22 * H)        # Asia 01-10 server (~23-08 UTC), London morning
    Lr = dict(r0=10 * H, r1=13 * H, w0=13 * H, w1=16 * H, exit_hhmm=22 * H)       # London 08-11 local, trade 11-14 local
    return {
        "A Asian range breakout": {
            "far stop, time exit": lambda: range_breakout(k, "Asian range", **A),
            "far stop, 2R": lambda: range_breakout(k, "Asian range", **A, tp_r=2.0),
            "mid stop, 2R": lambda: range_breakout(k, "Asian range", **A, stop_mode="mid", tp_r=2.0),
            "far stop, window to 19:00": lambda: range_breakout(k, "Asian range", **{**A, "w1": 19 * H}),
        },
        "F Asian range + false-break exit": {
            "far stop, time exit": lambda: range_breakout(k, "Asian range FB", **A, false_exit=True),
            "far stop, 2R": lambda: range_breakout(k, "Asian range FB", **A, tp_r=2.0, false_exit=True),
            "mid stop, 2R": lambda: range_breakout(k, "Asian range FB", **A, stop_mode="mid", tp_r=2.0, false_exit=True),
        },
        "T Asian range + breakeven/trail": {
            "far stop, BE 1R, trail 1.5R": lambda: range_breakout(k, "Asian range TR", **A, be_at=1.0, trail=1.5),
            "mid stop, BE 1R, trail 1.5R": lambda: range_breakout(k, "Asian range TR", **A, stop_mode="mid", be_at=1.0, trail=1.5),
        },
        "L London range + daily trend": {
            "far stop, time exit": lambda: range_breakout(k, "London range", **Lr, width=(0.15, 0.8), trend=True),
            "far stop, BE 1R, trail 1.5R": lambda: range_breakout(k, "London range", **Lr, width=(0.15, 0.8), trend=True, be_at=1.0, trail=1.5),
            "far stop, 2.5R": lambda: range_breakout(k, "London range", **Lr, width=(0.15, 0.8), trend=True, tp_r=2.5),
        },
        "P Prior-day high/low stop orders": {
            "no buffer, stop 0.5 ATR, 2R": lambda: prior_day_levels(k, "Prior-day break", 0.0, 0.5, 2.0),
            "buffer 0.1 ATR, stop 0.5 ATR, 2R": lambda: prior_day_levels(k, "Prior-day break", 0.1, 0.5, 2.0),
            "no buffer, stop 0.3 ATR, 1.5R": lambda: prior_day_levels(k, "Prior-day break", 0.0, 0.3, 1.5),
            "no buffer, stop 0.5 ATR, BE 1R trail 1.5R": lambda: prior_day_levels(k, "Prior-day break", 0.0, 0.5, np.nan, be_at=1.0, trail=1.5),
            "no buffer, stop 0.5 ATR, 2R, false-break exit": lambda: prior_day_levels(k, "Prior-day break", 0.0, 0.5, 2.0, false_exit=True),
        },
        "M Intraday momentum (COMEX)": {
            "last half hour": lambda: intraday_momentum(k, "Intraday momentum"),
            "last hour": lambda: intraday_momentum(k, "Intraday momentum", enter=19 * H + 30),
            "last half hour, strong signal": lambda: intraday_momentum(k, "Intraday momentum", strong=True),
            "last hour, strong signal": lambda: intraday_momentum(k, "Intraday momentum", enter=19 * H + 30, strong=True),
        },
        "D Asia long drift": {
            "01:05-09:00 long": lambda: asia_drift(k, "Asia drift"),
            "01:05-09:00 long, daily uptrend": lambda: asia_drift(k, "Asia drift", trend=True),
        },
    }


# ---------- scoring ----------
def rstats(t: pd.DataFrame) -> dict:
    if not len(t):
        return dict(trades=0)
    st = t.r - STRESS / t.risk
    def pf(x):
        w, l = x[x > 0].sum(), -x[x <= 0].sum(); return round(float(w / l), 2) if l > 0 else None
    out = dict(trades=int(len(t)), win=round(float((t.r > 0).mean()), 3), r=round(float(t.r.mean()), 3), r_stress=round(float(st.mean()), 3),
               pf_r=pf(t.r), pf_r_stress=pf(st), avg_risk=round(float(t.risk.mean()), 2))
    out["by_period"] = {"2009-2015": round(float(st[t.t_in < "2016-01-01"].mean()), 3) if (t.t_in < "2016-01-01").any() else None}
    for nm, a, b in PERIODS:
        sel = (t.t_in >= a) & (t.t_in < b); out["by_period"][nm] = round(float(st[sel].mean()), 3) if sel.any() else None
    last = t.t_in >= t.t_in.max() - pd.Timedelta(days=365)
    out["by_period"]["last 12m"] = round(float(st[last].mean()), 3)
    return out


def walk_forward(lists: dict) -> tuple[pd.DataFrame, dict]:
    """Year by year from WF_FROM: trade the variant whose stress R/trade over all earlier years is best."""
    years = sorted({y for t in lists.values() if len(t) for y in t.t_in.dt.year.unique() if y >= WF_FROM})
    out = []; picks = {}
    for y in years:
        best, score = None, -1e9
        for v, t in lists.items():
            if not len(t):
                continue
            past = t[t.t_in.dt.year < y]
            if len(past) < 50:
                continue
            sc = float((past.r - STRESS / past.risk).mean())
            if sc > score:
                best, score = v, sc
        if best is None:
            continue
        picks[int(y)] = best; t = lists[best]; out.append(t[t.t_in.dt.year == y].assign(variant=best))
    return (pd.concat(out, ignore_index=True) if out else pd.DataFrame()), picks


def null_test(k: Mkt, wf: pd.DataFrame, runs: int = 100, seed: int = 7) -> dict:
    """Same entry minutes and stop distances, random direction, same time exits (no target): is the edge the direction?"""
    rng = np.random.default_rng(seed); real = float((wf.r - STRESS / wf.risk).mean()); means = []
    idx = k.idx; pos_in = idx.get_indexer(wf.t_in); pos_out = idx.get_indexer(wf.t_out)
    for _ in range(runs):
        rr = []
        for j in range(len(wf)):
            i, x = int(pos_in[j]), int(pos_out[j]); s = int(rng.choice((-1, 1))); risk = float(wf.risk.iat[j])
            entry = market_fill(k, i, s); res = sim(k, i, s, entry, entry - s * risk, np.nan, max(x, i + 1))
            if res:
                rr.append((res[0] - entry) * s / res[2] - STRESS / res[2])
        means.append(np.mean(rr))
    means = np.array(means)
    return dict(real_stress_r=round(real, 3), null_mean=round(float(means.mean()), 3), null_p95=round(float(np.quantile(means, 0.95)), 3),
                share_null_beats_real=round(float((means >= real).mean()), 3))


def with_bot(base: pd.DataFrame, extra: pd.DataFrame, w: float, name: str) -> pd.DataFrame:
    e = extra[["t_in", "t_out", "side", "entry", "stop", "r"]].assign(name=name, w=w, setup=-2)
    return pd.concat([base[["t_in", "t_out", "side", "entry", "stop", "r", "name", "w", "setup"]], e], ignore_index=True)


def bot_report(name: str, t: pd.DataFrame) -> dict:
    a = LA.account_fixed(t); d = a[a.skip == ""]; last12 = d.t_in.max() - pd.Timedelta(days=365)
    r = dict(all=LA.block(d), max_dd_pct=LA.dd_pct(d))
    for nm, x, y in PERIODS:
        r[nm] = LA.block(d[(d.t_in >= x) & (d.t_in < y)])
    r["last 12m"] = LA.block(d[d.t_in >= last12])
    r["years"] = {int(y): round(float(g.usd.sum()), 0) for y, g in d.groupby(d.t_in.dt.year)}
    r["skipped"] = {k: int(v) for k, v in a.skip.value_counts().items() if k}
    print("BOT", name, {p: {x: r[p].get(x) for x in ("trades", "usd", "pf", "pf_stress", "usd_stress", "max_dd")} for p in ("all", "2016-2020", "2021-2024", "2025 on", "last 12m")}, flush=True)
    return r


def verdict(base: dict, cand: dict) -> dict:
    wins = []
    for p in ("2016-2020", "2021-2024", "2025 on", "last 12m"):
        b, c = base[p], cand[p]
        wins.append(bool(c.get("usd_stress", -1e9) > b.get("usd_stress", 0) and (c.get("pf_stress") or 0) >= (b.get("pf_stress") or 0)))
    dd_ok = cand["all"]["max_dd"] <= base["all"]["max_dd"]
    return dict(periods_better=int(sum(wins)), dd_not_worse=bool(dd_ok), keep=bool(sum(wins) >= 3 and dd_ok))


def vol_scaled(k: Mkt, t: pd.DataFrame) -> pd.DataFrame:
    """Size x (median of past vol / yesterday's 20-day vol), clipped 0.5-1.5. Median uses only days before the trade."""
    v = k.dd.vol20_prev; med = v.expanding(250).median()
    f = (med / v).clip(0.5, 1.5).fillna(1.0)
    day = t.t_in.dt.normalize(); mult = f.reindex(day.values).fillna(1.0).values
    return t.assign(w=t.w * mult)


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    print("DATA", m.index.min(), m.index.max(), flush=True)
    k = Mkt(m, closed)
    a = LA.v17_account(m, closed); t17 = a.drop(columns=["skip", "lot", "usd"])
    v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    res = {"data_end": str(m.index.max()), "baseline": {}, "ideas": {}, "modifiers": {}}
    base = bot_report("v1.8", v18); res["baseline"]["v1.8 (v1.7, EMT off)"] = base
    keep_lists = {}
    for idea, vs in idea_variants(k).items():
        lists = {}; info = {"variants": {}}
        for v, fn in vs.items():
            t = fn()
            lists[v] = t; info["variants"][v] = rstats(t); print("VAR", idea, "|", v, info["variants"][v], flush=True)
        wf, picks = walk_forward(lists)
        info["walk_forward_picks"] = picks; info["walk_forward"] = rstats(wf) if len(wf) else dict(trades=0)
        print("WF", idea, info["walk_forward"], picks, flush=True)
        st = info["walk_forward"]
        info["standalone_pass"] = bool(st.get("trades", 0) >= 200 and st.get("r_stress", -1) > 0)
        if info["standalone_pass"]:
            info["null_test"] = null_test(k, wf); print("NULL", idea, info["null_test"], flush=True)
            info["standalone_pass"] = info["null_test"]["share_null_beats_real"] <= 0.05
        info["bot"] = {}
        for w in (0.5, 1.0):
            r = bot_report(f"v1.8 + {idea} w{w}", with_bot(v18, wf, w, idea[2:]))
            r["verdict"] = verdict(base, r); info["bot"][f"weight {w}"] = r; print("VERDICT", idea, w, r["verdict"], flush=True)
        info["keep"] = bool(info["standalone_pass"] and any(v["verdict"]["keep"] for v in info["bot"].values()))
        print("DECISION", idea, "keep" if info["keep"] else "drop", flush=True)
        res["ideas"][idea] = info; keep_lists[idea] = wf
    # modifiers on v1.8's own trades
    hr = v18.t_in.dt.hour; sd = pd.Series(np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1), index=v18.index)
    mods = {
        "B1 no shorts in Asia hours (00-09 server)": v18[~((sd < 0) & (hr < 9))],
        "B2 no longs in US hours (15-22 server)": v18[~((sd > 0) & (hr >= 15) & (hr < 22))],
        "V volatility-scaled size": vol_scaled(k, v18),
    }
    for nm, t in mods.items():
        r = bot_report(nm, t.reset_index(drop=True)); r["verdict"] = verdict(base, r); res["modifiers"][nm] = r
        print("VERDICT", nm, r["verdict"], flush=True)
    (out / "best-bots-ideas-2026-12-19.json").write_text(json.dumps(res, indent=1, default=str))
    allwf = pd.concat([t.assign(idea=i) for i, t in keep_lists.items() if len(t)], ignore_index=True)
    allwf.round(4).to_csv(out / "best-bots-ideas-walkforward-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
