"""A363: ideas from trading books and papers (TSMOM, channel trend, gold overnight, NY opening range, RSI(2),
volatility-managed sizing), tested as add-ons to the final E8 bot.

Pre-registered rules and pass rule: research/validation/book-ideas-2026-12-03.md (section 0, written before any run).
Causality: every signal uses bars that closed before the entry bar; entry is at the next 1h bar's OPEN; inside a bar
the stop is checked before the target; a gap through the stop fills at the bar's open (tests/test_book_ideas.py).

Reuses, unchanged: validation/final_e8.py settings via winner_anatomy.Two (2y engine = ea_mix_backtest.portfolio) and
winner_anatomy.Long (21y R-based harness, btc_test.trades). Research only, not investment advice.
Usage (from 07-trading):  python3 research/book_ideas.py [two|long|random|streaks|verdict|all]"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation")); sys.path.insert(0, str(HERE.parent))

OUT = HERE.parent / "reports" / "book-ideas-2026-12-03.json"
START, RISK, W_NEW = 10_000.0, 0.003, 0.5
IS_END_21Y = 2014
PRIOR_TRIALS = 32                      # A360 31 + A362 1
COST_2Y = 0.40                         # $/oz round trip, same as the bot's strategies

P = {  # pre-registered parameters (section 0b)
    "B1": dict(look=252, stop=3.0),
    "B2": dict(chan=50, stop=3.0),
    "B3": dict(stop=1.5),
    "B4": dict(skip=0.1),
    "B5": dict(lo=5.0, hi=95.0, exit_sma=5),
    "B6": dict(floor=0.25, win=21),
}
NEARBY = {
    "B1": [("look", 189), ("look", 315), ("stop", 2.25), ("stop", 3.75)],
    "B2": [("chan", 38), ("chan", 62), ("stop", 2.25), ("stop", 3.75)],
    "B3": [("stop", 1.125), ("stop", 1.875)],
    "B4": [("skip", 0.075), ("skip", 0.125)],
    "B5": [("lohi", 3.75), ("lohi", 6.25), ("exit_sma", 4), ("exit_sma", 6)],
    "B6": [("floor", 0.19), ("floor", 0.31), ("win", 16), ("win", 26)],
}
NAMES = {"B1": "BOOK B1 TSMOM 12m", "B2": "BOOK B2 channel trend", "B3": "BOOK B3 overnight long",
         "B4": "BOOK B4 NY opening range", "B5": "BOOK B5 RSI2"}


def params(key: str, over: dict | None = None) -> dict:
    p = dict(P[key], **(over or {}))
    if "lohi" in p:                                   # RSI level +-25%: long level x, short level 100 - x
        p["lo"], p["hi"] = p["lohi"], 100.0 - p.pop("lohi")
    return p


# ----------------------------------------------------------------- time, bars, indicators
def ny_time(idx: pd.DatetimeIndex, kind: str) -> pd.DatetimeIndex:
    """New York local wall time. kind 'utc' (GC=F) or 'broker' (21y file, broker = New York + 7 h)."""
    if kind == "broker":
        return idx - pd.Timedelta(hours=7)
    return idx.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)


def daily(h1: pd.DataFrame, ny: pd.DatetimeIndex) -> pd.DataFrame:
    """Daily bars, the day ending 17:00 New York. last_i = position of the day's last 1h bar (known at its close)."""
    day = (ny + pd.Timedelta(hours=7)).normalize()
    pos = np.arange(len(h1))
    g = pd.DataFrame(dict(o=h1.open.values, h=h1.high.values, l=h1.low.values, c=h1.close.values, i=pos, d=day))
    a = g.groupby("d", sort=True)
    d = pd.DataFrame(dict(open=a.o.first(), high=a.h.max(), low=a.l.min(), close=a.c.last(), first_i=a.i.min(),
                          last_i=a.i.max()))
    return d


def atr_bars(high, low, close, n: int) -> np.ndarray:
    """Simple-average true range over the last n bars INCLUDING bar k (value at k uses bars <= k)."""
    pc = np.r_[np.nan, close[:-1]]
    tr = np.nanmax(np.c_[high - low, np.abs(high - pc), np.abs(low - pc)], axis=1)
    return pd.Series(tr).rolling(n, min_periods=n).mean().values


def rsi(close: np.ndarray, n: int) -> np.ndarray:
    """Wilder RSI; value at k uses closes <= k."""
    d = np.diff(close, prepend=np.nan)
    up = pd.Series(np.where(d > 0, d, 0.0)).ewm(alpha=1 / n, adjust=False).mean().values
    dn = pd.Series(np.where(d < 0, -d, 0.0)).ewm(alpha=1 / n, adjust=False).mean().values
    with np.errstate(divide="ignore", invalid="ignore"):
        out = np.where(dn == 0, 100.0, 100 - 100 / (1 + up / dn))
    out[: n + 1] = np.nan
    return out


# ----------------------------------------------------------------- simulator
def simulate(o, h, l, c, entry_i: int, side: int, stop: float, cost: float, exit_i: int | None = None,
             target: float | None = None, trail: tuple | None = None) -> dict | None:
    """One trade. Entry at open[entry_i]. Each bar: stop first (gap through -> bar open), then target. Time exit at
    open[exit_i]. trail = (eff_bars, cands): from bar eff_bars[k] on, stop = max(stop, cands[k]) for longs (min for
    shorts). Returns None if the stop is already on the wrong side of the entry."""
    n = len(o)
    e = o[entry_i]
    dist = side * (e - stop)
    if not np.isfinite(dist) or dist <= 0:
        return None
    end = n if exit_i is None else min(exit_i, n)
    k = 0
    px, j_out = None, None
    for j in range(entry_i, end):
        if trail is not None:
            eb, cd = trail
            while k < len(eb) and eb[k] <= j:
                if np.isfinite(cd[k]):
                    stop = max(stop, cd[k]) if side > 0 else min(stop, cd[k])
                k += 1
        if side > 0 and l[j] <= stop:
            px, j_out = min(o[j], stop), j
        elif side < 0 and h[j] >= stop:
            px, j_out = max(o[j], stop), j
        elif target is not None and side > 0 and h[j] >= target:
            px, j_out = max(o[j], target), j
        elif target is not None and side < 0 and l[j] <= target:
            px, j_out = min(o[j], target), j
        if px is not None:
            break
    if px is None:
        if exit_i is not None and exit_i < n:
            px, j_out = o[exit_i], exit_i
        else:
            px, j_out = c[n - 1], n - 1
    r = (side * (px - e) - cost) / dist
    return dict(entry_i=entry_i, exit_i=j_out, side=side, r=float(r), dist=float(dist), entry=float(e))


# ----------------------------------------------------------------- strategies (each returns a trades frame)
def _frame(h1, rows, atr1):
    cols = ["t_in", "t_out", "side", "r", "dist", "hold", "dist_atr"]
    if not rows:
        return pd.DataFrame(columns=cols)
    t = pd.DataFrame(rows)
    t["t_in"] = h1.index[t.entry_i.values]
    t["t_out"] = h1.index[t.exit_i.values]
    t["hold"] = (t.exit_i - t.entry_i).clip(lower=1)
    a = atr1[np.maximum(t.entry_i.values - 1, 0)]
    t["dist_atr"] = t.dist / a
    return t[cols + ["entry_i"]]


def _arrays(h1):
    return h1.open.values, h1.high.values, h1.low.values, h1.close.values


def b1_tsmom(h1, ny, cost, p):
    d = daily(h1, ny); o, h, l, c = _arrays(h1)
    dc = d.close.values; atr = atr_bars(d.high.values, d.low.values, dc, 20)
    mon = d.index.to_period("M")
    ends = [k for k in range(len(d) - 1) if mon[k] != mon[k + 1]]
    rows = []
    for a, k in enumerate(ends):
        if k < p["look"] or not np.isfinite(atr[k]):
            continue
        side = int(np.sign(dc[k] - dc[k - p["look"]]))
        if side == 0:
            continue
        ei = int(d.last_i.iloc[k]) + 1
        xi = int(d.last_i.iloc[ends[a + 1]]) + 1 if a + 1 < len(ends) else None
        tr = simulate(o, h, l, c, ei, side, o[ei] - side * p["stop"] * atr[k], cost, exit_i=xi)
        if tr:
            rows.append(tr)
    return rows


def b2_channel(h1, ny, cost, p):
    d = daily(h1, ny); o, h, l, c = _arrays(h1)
    dc = d.close.values; atr = atr_bars(d.high.values, d.low.values, dc, 100)
    e50 = pd.Series(dc).ewm(span=50, adjust=False).mean().values
    e100 = pd.Series(dc).ewm(span=100, adjust=False).mean().values
    hh = pd.Series(dc).shift(1).rolling(p["chan"]).max().values
    ll = pd.Series(dc).shift(1).rolling(p["chan"]).min().values
    li = d.last_i.values
    rows, busy = [], -1
    for k in range(100, len(d) - 1):
        if li[k] + 1 <= busy or not np.isfinite(atr[k]):
            continue
        side = 1 if (dc[k] > hh[k] and e50[k] > e100[k]) else -1 if (dc[k] < ll[k] and e50[k] < e100[k]) else 0
        if side == 0:
            continue
        ei = int(li[k]) + 1
        fut = slice(k + 1, len(d))
        ext = np.maximum.accumulate(dc[fut]) if side > 0 else np.minimum.accumulate(dc[fut])
        cands = ext - side * p["stop"] * atr[fut]
        tr = simulate(o, h, l, c, ei, side, o[ei] - side * p["stop"] * atr[k], cost,
                      trail=(li[fut] + 1, cands))
        if tr:
            rows.append(tr); busy = tr["exit_i"]
    return rows


def b3_overnight(h1, ny, cost, p, atr1):
    o, h, l, c = _arrays(h1)
    hr, dt, wd = ny.hour.values, ny.normalize(), ny.dayofweek.values
    rows = []
    starts = np.where((hr == 14) & (wd <= 3))[0]
    eight = np.where(hr == 8)[0]
    for i in starts:
        j = eight[np.searchsorted(eight, i)] if np.searchsorted(eight, i) < len(eight) else None
        if j is None or (dt[j] - dt[i]).days < 1 or (dt[j] - dt[i]).days > 4 or not np.isfinite(atr1[i - 1]):
            continue
        tr = simulate(o, h, l, c, i, 1, o[i] - p["stop"] * atr1[i - 1], cost, exit_i=int(j))
        if tr:
            rows.append(tr)
    return rows


def b4_orb(h1, ny, cost, p, atr1):
    o, h, l, c = _arrays(h1)
    hr, dt, wd = ny.hour.values, ny.normalize(), ny.dayofweek.values
    rows = []
    for q in np.where((hr == 8) & (wd <= 4))[0]:
        if q + 1 >= len(o) or hr[q + 1] != 9 or dt[q + 1] != dt[q] or not np.isfinite(atr1[q]):
            continue
        body = c[q] - o[q]
        if abs(body) < p["skip"] * atr1[q]:
            continue
        side = 1 if body > 0 else -1
        same = np.where((dt[q + 1: q + 12] == dt[q]) & (hr[q + 1: q + 12] >= 16))[0]
        if not len(same):
            continue
        xi = q + 1 + int(same[0])
        stop = l[q] if side > 0 else h[q]
        e = o[q + 1]
        tr = simulate(o, h, l, c, q + 1, side, stop, cost, exit_i=xi, target=e + 10 * (e - stop))   # 10 x risk
        if tr:
            rows.append(tr)
    return rows


def b5_rsi2(h1, ny, cost, p):
    d = daily(h1, ny); o, h, l, c = _arrays(h1)
    dc = d.close.values; atr = atr_bars(d.high.values, d.low.values, dc, 10)
    r2 = rsi(dc, 2); s200 = pd.Series(dc).rolling(200).mean().values
    sx = pd.Series(dc).rolling(int(p["exit_sma"])).mean().values
    li = d.last_i.values
    rows, busy = [], -1
    for k in range(200, len(d) - 1):
        if li[k] + 1 <= busy or not np.isfinite(atr[k]):
            continue
        side = 1 if (dc[k] > s200[k] and r2[k] <= p["lo"]) else -1 if (dc[k] < s200[k] and r2[k] >= p["hi"]) else 0
        if side == 0:
            continue
        fut = np.arange(k + 1, len(d))
        hit = fut[(dc[fut] > sx[fut]) if side > 0 else (dc[fut] < sx[fut])]
        xi = int(li[hit[0]]) + 1 if len(hit) else None
        ei = int(li[k]) + 1
        tr = simulate(o, h, l, c, ei, side, o[ei] - side * 3.0 * atr[k], cost, exit_i=xi)
        if tr:
            rows.append(tr); busy = tr["exit_i"]
    return rows


def build(key: str, h1: pd.DataFrame, kind: str, cost: float, over: dict | None = None) -> pd.DataFrame:
    p = params(key, over)
    ny = ny_time(h1.index, kind)
    atr1 = atr_bars(h1.high.values, h1.low.values, h1.close.values, 14)
    fn = {"B1": lambda: b1_tsmom(h1, ny, cost, p), "B2": lambda: b2_channel(h1, ny, cost, p),
          "B3": lambda: b3_overnight(h1, ny, cost, p, atr1), "B4": lambda: b4_orb(h1, ny, cost, p, atr1),
          "B5": lambda: b5_rsi2(h1, ny, cost, p)}[key]
    return _frame(h1, fn(), atr1).assign(strategy=NAMES[key])


def vol_mult(h1: pd.DataFrame, kind: str, t_in: pd.Series, is_end: pd.Timestamp, floor: float, win: int) -> np.ndarray:
    """B6 (Moreira & Muir): m = clip(v*/v, floor, 1); v = variance of the last `win` daily returns known at entry
    (daily close known at its last 1h bar's close), v* = median of v over days ending before is_end."""
    d = daily(h1, ny_time(h1.index, kind))
    v = pd.Series(np.log(d.close.values)).diff().rolling(win).var().values
    known = h1.index[d.last_i.values] + pd.Timedelta("1h")
    vstar = float(np.nanmedian(v[known < is_end]))
    k = np.searchsorted(known.values, pd.to_datetime(t_in).values, side="right") - 1
    vv = np.where(k >= 0, v[np.maximum(k, 0)], np.nan)
    m = np.where(np.isfinite(vv) & (vv > 0), np.minimum(1.0, vstar / np.where(vv > 0, vv, 1)), 1.0)
    return np.maximum(m, floor)


class MStr(str):
    """Strategy name carrying a per-trade size multiplier; hashes and compares as the plain name, so the engine's
    per-strategy state (last result x1.5/x0.75) is unchanged."""
    m = 1.0


class MWeights(dict):
    def get(self, key, default=None):
        return dict.get(self, str(key), default) * getattr(key, "m", 1.0)


def with_mult(t: pd.DataFrame, m: np.ndarray) -> pd.DataFrame:
    t = t.copy()
    out = []
    for s, x in zip(t.strategy.values, m):
        z = MStr(s); z.m = float(x); out.append(z)
    t["strategy"] = pd.Series(out, index=t.index, dtype=object)
    return t


# ----------------------------------------------------------------- random-entry baseline (Aronson)
def random_baseline(h1: pd.DataFrame, t: pd.DataFrame, cost: float, reps: int = 200, seed: int = 7,
                    lo: int = 0, hi: int | None = None) -> dict:
    o, h, l, c = _arrays(h1)
    atr1 = atr_bars(h, l, c, 14)
    hi = len(o) - 1 if hi is None else hi
    t = t[np.isfinite(t.dist_atr)]
    if len(t) < 5:
        return dict(n=len(t), note="too few trades")
    rng = np.random.default_rng(seed)
    hold, da = t.hold.values.astype(int), t.dist_atr.values
    long_share = float((t.side > 0).mean())
    H = int(hold.max()); n = len(o); ar = np.arange(H)
    means = []
    for _ in range(reps):                          # vectorised: stop first, else time exit at open[i + hold]
        i = rng.integers(max(lo, 15), np.maximum(hi - hold, max(lo, 15) + 1))
        s = np.where(rng.random(len(i)) < long_share, 1, -1)
        e = o[i]; a = atr1[i - 1]; stop = e - s * da * a; dist = s * (e - stop)
        idx = np.minimum(i[:, None] + ar[None, :], n - 1)
        valid = ar[None, :] < hold[:, None]
        hit = np.where(s[:, None] > 0, l[idx] <= stop[:, None], h[idx] >= stop[:, None]) & valid
        has = hit.any(axis=1); first = hit.argmax(axis=1)
        jo = idx[np.arange(len(i)), first]
        px_stop = np.where(s > 0, np.minimum(o[jo], stop), np.maximum(o[jo], stop))
        px_time = o[np.minimum(i + hold, n - 1)]
        px = np.where(has, px_stop, px_time)
        r = (s * (px - e) - cost) / dist
        ok = np.isfinite(r) & (dist > 0)
        means.append(float(r[ok].mean()))
    means = np.asarray(means)
    real = float(t.r.mean())
    return dict(n=int(len(t)), avg_r=round(real, 4), random_mean=round(float(means.mean()), 4),
                random_p95=round(float(np.percentile(means, 95)), 4),
                pct_rank=round(float((means < real).mean() * 100), 1), beats_p95=bool(real > np.percentile(means, 95)))


def r_stats(t: pd.DataFrame) -> dict:
    if not len(t):
        return dict(trades=0)
    r = t.r.values
    se = r.std(ddof=1) / np.sqrt(len(r)) if len(r) > 1 else np.nan
    return dict(trades=int(len(r)), win_pct=round(float((r > 0.05).mean() * 100), 1), avg_r=round(float(r.mean()), 4),
                ci95=[round(float(r.mean() - 1.96 * se), 4), round(float(r.mean() + 1.96 * se), 4)],
                total_r=round(float(r.sum()), 1))


# ----------------------------------------------------------------- losing streaks (live-result question)
def p_at_least(k: int, n: int, p_loss: float) -> float:
    from math import comb
    return float(sum(comb(n, j) * p_loss ** j * (1 - p_loss) ** (n - j) for j in range(k, n + 1)))


def longest_run(loss: np.ndarray) -> int:
    best = cur = 0
    for x in loss:
        cur = cur + 1 if x else 0
        best = max(best, cur)
    return best


def streaks(pnl: np.ndarray, months: np.ndarray) -> dict:
    loss = pnl < 0
    pl = float(loss.mean())
    win7 = np.lib.stride_tricks.sliding_window_view(loss.astype(int), 7).sum(axis=1)
    per_m = pd.Series(loss).groupby(months).apply(lambda s: longest_run(s.values))
    tpm = pd.Series(loss).groupby(months).size()
    rng = np.random.default_rng(1)
    sim = [longest_run(rng.random(int(tpm.median())) < pl) for _ in range(20000)]
    return dict(trades=int(len(pnl)), loss_rate=round(pl, 3), win_rate=round(1 - pl, 3),
                p_4plus_losses_in_7_binomial=round(p_at_least(4, 7, pl), 3),
                p_4plus_losses_in_7_backtest=round(float((win7 >= 4).mean()), 3),
                trades_per_month_median=int(tpm.median()),
                longest_losing_streak_per_month=dict(median=int(per_m.median()), p90=int(per_m.quantile(0.9)),
                                                     max=int(per_m.max())),
                longest_streak_sim_iid=dict(median=int(np.median(sim)), p90=int(np.percentile(sim, 90))),
                longest_streak_whole_period=int(longest_run(loss)))


def kelly(r: np.ndarray) -> dict:
    fs = np.linspace(0.001, 0.5, 500)
    g = [np.mean(np.log1p(f * r)) if (1 + f * r).min() > 0 else -np.inf for f in fs]
    f = float(fs[int(np.argmax(g))])
    return dict(full_kelly_pct=round(f * 100, 2), half_kelly_pct=round(f * 50, 2), bot_risk_pct=0.30,
                fraction_of_kelly=round(0.30 / (f * 100), 3))


# ----------------------------------------------------------------- runners
def _save(res):
    OUT.write_text(json.dumps(res, indent=1, default=str))


def _load():
    return json.loads(OUT.read_text()) if OUT.exists() else {}


class Engine2y:
    """final_e8 engine (winner_anatomy.Two) with the BOOK strategies sized by their own stop distance."""

    def __init__(self):
        import winner_anatomy as WA
        self.two = WA.Two()
        self.h1 = self.two.fr["1h"]
        em = self.two.V.em
        self.W = dict(em.WEIGHTS_2026_11_21)
        if not getattr(em, "_book_patch", False):
            orig = em.stop_dist
            em.stop_dist = lambda s, row, a: float(row.dist) if str(s).startswith("BOOK") else orig(s, row, a)
            em._book_patch = True
        self._base = {}

    def base(self, cm):
        if cm not in self._base:
            self._base[cm] = self.two.trades(cm).assign(dist=np.nan)
        return self._base[cm].copy()

    def variant(self, key, cm=1.0, over=None):
        t = self.base(cm)
        if key == "base":
            return t
        if key == "B6":
            p = params("B6", over)
            return with_mult(t, vol_mult(self.h1, "utc", t.t_in, self.two.mid, p["floor"], int(p["win"])))
        new = build(key, self.h1, "utc", COST_2Y * cm, over)
        return pd.concat([t, new[["t_in", "t_out", "side", "r", "strategy", "dist"]]], ignore_index=True)

    def metrics(self, key, cm=1.0, over=None, floor=True):
        """Same numbers as winner_anatomy.Two.metrics, plus how many BOOK trades the engine actually took."""
        t = self.variant(key, cm, over)
        w = MWeights(self.W, **{v: W_NEW for v in NAMES.values()})
        p, mt, ck = self.two.run(t, self.two.kw(cm, weights=w, floor=floor))
        d = self.two.V.S.daily_table(ck)
        eq = ck["eq"].values
        peak = np.maximum.accumulate(np.r_[START, eq])[1:]
        tc = pd.to_datetime(p.t_close)
        sr = float(d.pnl.mean() / d.pnl.std()) if d.pnl.std() > 0 else 0.0
        bk = p.strategy.astype(str).isin(list(NAMES.values())).values
        return dict(trades=int(len(p)), net=round(float(p.pnl.sum())), win_pct=round(float((p.r_real > 0.05).mean() * 100), 1),
                    worst_day=round(float(d.low.min())), worst_drop=round(float((peak - eq).max())),
                    is_net=round(float(p.pnl[tc < self.two.mid].sum())), oos_net=round(float(p.pnl[tc >= self.two.mid].sum())),
                    sr_daily=round(sr, 4), book_trades_taken=int(bk.sum()), book_usd=round(float(p.pnl[bk].sum())),
                    _daily=d.pnl.round(2).tolist())


class Engine21y:
    def __init__(self):
        import winner_anatomy as WA
        self.L = WA.Long()
        self.cost_usd = self.L.cost * float(self.L.h.close.mean())

    def variant(self, key, cm=1.0, over=None):
        t = self.L.trades(cm)
        if key == "base":
            return t
        if key == "B6":
            p = params("B6", over)
            m = vol_mult(self.L.h, "broker", t.t_in, pd.Timestamp(f"{IS_END_21Y + 1}-01-01"), p["floor"], int(p["win"]))
            return t.assign(w=t.w * m)
        new = build(key, self.L.h, "broker", self.cost_usd * cm, over).assign(w=W_NEW)
        return pd.concat([t, new[["t_in", "t_out", "side", "r", "strategy", "w"]]], ignore_index=True)

    def metrics(self, key, cm=1.0, over=None):
        return self.L.metrics(self.variant(key, cm, over))


def run_two(keys=None):
    res = _load(); res.setdefault("two", {})
    E = Engine2y()
    h1 = E.h1
    res["meta"] = dict(data=f"GC=F 1h {h1.index[0]} to {h1.index[-1]}", oos_split=str(E.two.mid),
                       engine="final_e8 settings via winner_anatomy.Two; BOOK strategies weight 0.5")
    for key in (keys or ["base", "B1", "B2", "B3", "B4", "B5", "B6"]):
        r = dict(two=E.metrics(key), two_2x=E.metrics(key, 2.0), two_2x_nofloor=E.metrics(key, 2.0, floor=False))
        if key != "base":
            r["nearby"] = {f"{a}={v}": E.metrics(key, over={a: v}) for a, v in NEARBY[key]}
        res["two"][key] = r
        print(key, {k: v for k, v in r["two"].items() if k != "_daily"}, "| 2x", r["two_2x"]["net"],
              "| 2x no floor", r["two_2x_nofloor"]["net"], flush=True)
        _save(res)


def run_long():
    res = _load(); res.setdefault("long", {})
    E = Engine21y()
    for key in ["base", "B1", "B2", "B3", "B4", "B5", "B6"]:
        r = dict(long=E.metrics(key), long_2x=E.metrics(key, 2.0))
        if key != "base":
            r["nearby"] = {f"{a}={v}": E.metrics(key, over={a: v}) for a, v in NEARBY[key]}
        res["long"][key] = r
        print(key, {k: v for k, v in r["long"].items() if k != "oos_years"}, "| 2x OOS", r["long_2x"]["oos_profit"],
              flush=True)
    _save(res)


def run_random():
    """P0: each new strategy alone, IS/OOS stats and random-entry baseline (200 runs) on 21y OOS and 2y."""
    import winner_anatomy as WA
    res = _load(); res["standalone"] = {}
    L = WA.Long(); h21 = L.h; c21 = L.cost * float(h21.close.mean())
    h2 = pd.read_parquet("/tmp/gc_h1_730d.parquet") if Path("/tmp/gc_h1_730d.parquet").exists() else Engine2y().h1
    mid2 = h2.index[0] + (h2.index[-1] - h2.index[0]) / 2
    lo21 = int(np.searchsorted(h21.index.values, np.datetime64(f"{IS_END_21Y + 1}-01-01")))
    for key in ["B1", "B2", "B3", "B4", "B5"]:
        t21 = build(key, h21, "broker", c21); t2 = build(key, h2, "utc", COST_2Y)
        o21 = t21[pd.to_datetime(t21.t_in).dt.year > IS_END_21Y]
        res["standalone"][key] = dict(
            name=NAMES[key],
            y21_is=r_stats(t21[pd.to_datetime(t21.t_in).dt.year <= IS_END_21Y]), y21_oos=r_stats(o21),
            y21_oos_random=random_baseline(h21, o21, c21, lo=lo21),
            y2_is=r_stats(t2[t2.t_in < mid2]), y2_oos=r_stats(t2[t2.t_in >= mid2]),
            y2_random=random_baseline(h2, t2, COST_2Y),
            dist_usd_2y_median=round(float(t2.dist.median()), 1) if len(t2) else None,
            min_lot_risk_pct_2y=round(float(0.01 * 100 * t2.dist.median() / START * 100), 2) if len(t2) else None)
        print(key, res["standalone"][key], flush=True)
        _save(res)


def run_streaks():
    E = Engine2y()
    t = E.base(1.0)
    p, _, _ = E.two.run(t, E.two.kw(1.0))
    p = p.sort_values("t_close")
    res = _load()
    res["streaks_2y"] = streaks(p.pnl.values, pd.to_datetime(p.t_close).dt.to_period("M").astype(str).values)
    res["kelly_2y"] = kelly(p.r_real.values)
    import winner_anatomy as WA
    L = WA.Long(); t21 = L.trades(1.0).sort_values("t_out")
    res["streaks_21y"] = streaks((t21.r * t21.w).values, pd.to_datetime(t21.t_out).dt.to_period("M").astype(str).values)
    live = np.array([60.25, 47.29, 20.04, -26.67, -29.04, -22.87, -11.19])
    res["live_demo"] = dict(trades=7, wins=3, losses=4, net=round(float(live.sum()), 2),
                            avg_win=round(float(live[live > 0].mean()), 2), avg_loss=round(float(live[live < 0].mean()), 2),
                            payoff=round(float(live[live > 0].mean() / -live[live < 0].mean()), 2),
                            backtest_avg_win=round(float(p.pnl[p.pnl > 0].mean()), 2),
                            backtest_avg_loss=round(float(p.pnl[p.pnl < 0].mean()), 2))
    print(res["streaks_2y"], res["kelly_2y"], res["streaks_21y"], res["live_demo"], flush=True)
    _save(res)


def dsr(dr, n_trials, var_sr):
    import winner_anatomy as WA
    return WA.dsr(dr, n_trials, var_sr)


def verdict():
    res = _load()
    T, L = res["two"], res["long"]
    a360 = json.loads((OUT.parent / "drive-ideas-test-2026-12-03.json").read_text())
    a362 = json.loads((OUT.parent / "winner-anatomy-2026-12-03.json").read_text())["candidates"]["runs"]
    srs = [a360[k]["sr_daily"] for k in ("base", "T", "G", "S", "T+G", "T+S", "G+S", "T+G+S")]
    srs += [v["sr_daily"] for v in a360.get("nearby", {}).values()]
    srs += [v["two"]["sr_daily"] for k, v in a362.items() if k != "base"]
    mine = []
    for k, r in T.items():
        if k != "base":
            mine.append(r["two"]["sr_daily"]); mine += [x["sr_daily"] for x in r["nearby"].values()]
    n_trials = PRIOR_TRIALS + len(mine)
    var = float(np.var(srs + mine, ddof=1))
    b2, bl = T["base"], L["base"]
    bd = dsr(b2["two"]["_daily"], n_trials, var)
    rows = {}
    ys = sorted(bl["long"]["oos_years"])
    for k in ["B1", "B2", "B3", "B4", "B5", "B6"]:
        v, lv = T[k], L[k]
        p0 = res["standalone"][k]["y21_oos_random"]["beats_p95"] and res["standalone"][k]["y21_oos"]["avg_r"] > 0 \
            if k in res.get("standalone", {}) else "n/a"
        p1 = v["two"]["oos_net"] > b2["two"]["oos_net"] and lv["long"]["oos_profit"] > bl["long"]["oos_profit"]
        p2 = (v["two"]["worst_day"] >= b2["two"]["worst_day"] - 1 and v["two"]["worst_drop"] <= b2["two"]["worst_drop"] + 1
              and lv["long"]["oos_worst_drop"] >= bl["long"]["oos_worst_drop"] - 1)
        p3 = (v["two_2x_nofloor"]["net"] > b2["two_2x_nofloor"]["net"]
              and lv["long_2x"]["oos_profit"] > bl["long_2x"]["oos_profit"])
        p4 = all(v["nearby"][n]["oos_net"] > b2["two"]["oos_net"] and lv["nearby"][n]["oos_profit"] > bl["long"]["oos_profit"]
                 for n in v["nearby"])
        better = sum(lv["long"]["oos_years"].get(str(y), lv["long"]["oos_years"].get(y, 0)) > bl["long"]["oos_years"][y]
                     for y in ys)
        cd = dsr(v["two"]["_daily"], n_trials, var)
        rows[k] = dict(name=NAMES.get(k, "B6 volatility-managed sizing"), P0_standalone=p0, P1_oos_profit=p1, P2_risk=p2,
                       P3_2x_cost=p3, P4_nearby=p4, P5_years=f"{better}/{len(ys)}", P5_ok=better >= 7, P6_dsr=cd,
                       P6_ok=cd["dsr"] > bd["dsr"],
                       passes=bool(p0 in (True, "n/a") and p1 and p2 and p3 and p4 and better >= 7 and cd["dsr"] > bd["dsr"]))
    res["verdict"] = rows
    res["multiple_testing"] = dict(trials_total=n_trials, prior_trials=PRIOR_TRIALS, this_study=len(mine), base_dsr=bd)
    print(json.dumps(rows, indent=0, default=str), res["multiple_testing"], flush=True)
    _save(res)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    keys = sys.argv[2:] or None
    if mode in ("random", "all"):
        run_random()
    if mode in ("streaks", "all"):
        run_streaks()
    if mode in ("long", "all"):
        run_long()
    if mode in ("two", "all"):
        run_two(keys)
    if mode in ("verdict", "all"):
        verdict()
