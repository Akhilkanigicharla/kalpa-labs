"""A360: three ideas from Akhil's Drive folder (review: research/drive-folder-review-2026-12-03.md), written from
scratch (the source files carry no licence; ideas only, no code copied). Research code, not investment advice.

  simulate_trail  long-only zone simulator, identical to src.smc.simulate when trail=None, plus the optional
                  Marubozu trail exit (TRAIL_DEFAULT)
  h4_regime       H4 regime score + direction per H4 bar, stamped at the bar CLOSE (no look-ahead)
  regime_gate     keep a trade only if the last closed H4 regime agrees (score >= min_score, same side)
  sweep_trades    two-sided swing sweep + rejection with an H4 EMA50 bias (H1)
Every decision at bar t uses only bars <= t; changes act from bar t+1."""
from __future__ import annotations

import numpy as np
import pandas as pd

TRAIL_DEFAULT = dict(body=0.8, rng_atr=1.0, prog=0.8, mult=1.0)
REGIME_DEFAULT = dict(slope=0.025, atr_ratio=1.1, band=0.375, min_score=3)
SWEEP_DEFAULT = dict(k=5, look=5, stop_atr=1.5, min_rr=1.5, rej=0.5, hold=48)


def atr(d: pd.DataFrame, n: int = 14) -> np.ndarray:
    pc = d.close.shift()
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n, min_periods=n).mean().values


# ---------------------------------------------------------------- 1. Marubozu trail
def marubozu(o, h, lo, c, a, i, entry, target, body, rng_atr, prog) -> bool:
    """Bar i (closed) is a strong full-body bullish candle and price covered >= prog of entry -> target."""
    rg = h[i] - lo[i]
    if not np.isfinite(a[i]) or rg <= 0 or target is None or target <= entry:
        return False
    return (c[i] > o[i] and (c[i] - o[i]) >= body * rg and rg >= rng_atr * a[i]
            and (c[i] - entry) / (target - entry) >= prog)


def simulate_trail(df: pd.DataFrame, zones, *, wait=10, hold=20, rr=2.0, cost=0.0025, one_at_a_time=True,
                   trail: dict | None = None) -> pd.DataFrame:
    """Same fills/exits as src.smc.simulate; with `trail`, the Marubozu rule may drop the target and ratchet the
    stop at bar closes (effective next bar). Stop is always checked before the target inside a bar."""
    o, h, lo, c = (df[k].values.astype(float) for k in ("open", "high", "low", "close"))
    a = atr(df) if trail else None
    n, rows, busy_until = len(df), [], -1
    for z in sorted(zones, key=lambda z: z.known_at):
        if one_at_a_time and z.known_at <= busy_until:
            continue
        if z.top - z.stop <= 0 or z.top <= 0:
            continue
        entry_bar = None
        for i in range(z.known_at + 1, min(z.known_at + 1 + wait, n)):
            if lo[i] <= z.top:
                entry_bar, px = i, min(z.top, o[i])
                break
        if entry_bar is None:
            continue
        stop, target = z.stop, px + rr * (px - z.stop)
        if px <= stop:
            continue
        risk0, active, tgt0 = px - stop, False, target
        exit_px, reason, ex = None, None, None
        for i in range(entry_bar, min(entry_bar + hold, n)):
            if lo[i] <= stop:
                exit_px, reason, ex = (min(stop, o[i]) if i > entry_bar else stop), ("trail" if active else "stop"), i
                break
            if target is not None and (h[i] >= target and i > entry_bar or (i == entry_bar and c[i] >= target)):
                exit_px, reason, ex = (max(target, o[i]) if i > entry_bar else target), "target", i
                break
            if trail:                                     # bar i closed with the trade open: decide for bar i+1
                if not active and marubozu(o, h, lo, c, a, i, px, tgt0, trail["body"], trail["rng_atr"], trail["prog"]):
                    active, target = True, None
                if active and np.isfinite(a[i]):
                    stop = max(stop, c[i] - trail["mult"] * a[i])
        if exit_px is None:
            ex = min(entry_bar + hold, n) - 1
            exit_px, reason = c[ex], "time"
        ret = exit_px / px - 1 - cost
        rows.append({"kind": z.kind, "known_at": z.known_at, "entry_bar": entry_bar, "exit_bar": ex, "entry": px,
                     "exit": exit_px, "reason": reason, "ret": ret, "r": ret * px / risk0})
        busy_until = ex
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 2. H4 regime score
def _fractals(h, lo, k=2):
    """Pivot flags; a pivot at i is usable from bar i+k (needs k closed bars on the right)."""
    n = len(h)
    ph, pl = np.zeros(n, bool), np.zeros(n, bool)
    for i in range(k, n - k):
        ph[i] = all(h[i] > h[i - j] for j in range(1, k + 1)) and all(h[i] > h[i + j] for j in range(1, k + 1))
        pl[i] = all(lo[i] < lo[i - j] for j in range(1, k + 1)) and all(lo[i] < lo[i + j] for j in range(1, k + 1))
    return ph, pl


def h4_regime(h4: pd.DataFrame, slope=0.025, atr_ratio=1.1, band=0.375, **_) -> pd.DataFrame:
    """Score 0..6 and direction (+1/-1/0) per H4 bar, indexed by the bar's CLOSE time (open + 4h)."""
    o, h, lo, c = (h4[k].values.astype(float) for k in ("open", "high", "low", "close"))
    n = len(c)
    e50 = pd.Series(c).ewm(span=50, adjust=False).mean().values
    e200 = pd.Series(c).ewm(span=200, adjust=False).mean().values
    a = atr(h4)
    aavg = pd.Series(a).rolling(20, min_periods=20).mean().values
    ph, pl = _fractals(h, lo)
    score, dirn = np.zeros(n, int), np.zeros(n, int)
    highs, lows = [], []                                   # usable pivots so far (value)
    for j in range(n):
        if j - 2 >= 0 and ph[j - 2]:
            highs.append(h[j - 2])
        if j - 2 >= 0 and pl[j - 2]:
            lows.append(lo[j - 2])
        if j < 200 or not np.isfinite(a[j]) or not np.isfinite(aavg[j]):
            continue
        sl = e50[j] - e50[j - 1]
        d = 1 if (sl > 0 and c[j] > e200[j]) else (-1 if (sl < 0 and c[j] < e200[j]) else 0)
        if d == 0:
            continue
        s = 0
        s += abs(sl) > slope * a[j]
        s += (c[j] - e200[j]) * d > 0
        s += a[j] > atr_ratio * aavg[j]
        if len(highs) >= 2 and len(lows) >= 2:
            hh, hl = np.sign(highs[-1] - highs[-2]), np.sign(lows[-1] - lows[-2])
            if hh == d and hl == d:
                s += 1
            elif hh != 0 and hl != 0 and hh != hl:
                s -= 2
        ins = sum(h[i] <= h[i - 1] and lo[i] >= lo[i - 1] for i in range(j - 4, j + 1))
        s += ins <= 1
        s += (h[j] - lo[j]) >= a[j]
        s -= a[j] < aavg[j]
        s -= abs(c[j] - e200[j]) < band * a[j]
        score[j], dirn[j] = int(np.clip(s, 0, 6)), d
    return pd.DataFrame(dict(score=score, dir=dirn), index=h4.index + pd.Timedelta("4h"))


def regime_at(times, reg: pd.DataFrame) -> pd.DataFrame:
    """Regime of the last H4 bar CLOSED at or before each time (backward as-of on the close stamp)."""
    q = pd.DataFrame({"t": pd.to_datetime(pd.Series(times)).values.astype("datetime64[ns]")}).reset_index()
    r = reg.reset_index().rename(columns={reg.index.name or "index": "c"})
    r.columns = ["c", "score", "dir"]
    r["c"] = r.c.values.astype("datetime64[ns]")
    m = pd.merge_asof(q.sort_values("t"), r.sort_values("c"), left_on="t", right_on="c", direction="backward")
    return m.sort_values("index").reset_index(drop=True)[["score", "dir"]].fillna(0).astype(int)


def regime_gate(trades: pd.DataFrame, h4: pd.DataFrame, params: dict | None = None,
                tfs=("1h", "2h")) -> pd.DataFrame:
    """Drop H1/H2 trades whose entry-time regime is weak (< min_score) or points the other way."""
    p = dict(REGIME_DEFAULT, **(params or {}))
    reg = h4_regime(h4, **p)
    g = regime_at(trades.t_in, reg)
    tf = trades.strategy.str.extract(r"(\dh)")[0].fillna("1h").values
    gated = np.isin(tf, tfs)
    ok = (g.score.values >= p["min_score"]) & (g.dir.values == trades.side.values)
    return trades[~gated | ok].reset_index(drop=True)


# ---------------------------------------------------------------- 3. two-sided swing sweep
def sweep_signals(h1: pd.DataFrame, h4: pd.DataFrame, k=5, look=5, stop_atr=1.5, min_rr=1.5, rej=0.5, **_):
    """Signals decided at the CLOSE of bar t (entry at open[t+1]): list of (t, side, stop, target)."""
    o, h, lo, c = (h1[x].values.astype(float) for x in ("open", "high", "low", "close"))
    n, a = len(c), atr(h1)
    e50 = pd.Series(h4.close.values, index=h4.index + pd.Timedelta("4h")).ewm(span=50, adjust=False).mean()
    hc = pd.Series(h4.close.values, index=h4.index + pd.Timedelta("4h"))
    bias = (hc - e50)                                      # >= 0 bull, < 0 bear, at each H4 close
    close_t = h1.index + (h1.index.to_series().diff().median() if n > 1 else pd.Timedelta("1h"))
    bpos = np.searchsorted(bias.index.values, close_t.values, side="right") - 1
    swH = swL = None
    out = []
    for t in range(n):
        i = t - k                                          # pivot at i becomes usable at bar i+k
        if i - k >= 0:
            win_h, win_l = h[i - k:i + k + 1], lo[i - k:i + k + 1]
            if h[i] == win_h.max() and (win_h == h[i]).sum() == 1:
                swH = h[i]
            if lo[i] == win_l.min() and (win_l == lo[i]).sum() == 1:
                swL = lo[i]
        if swH is None or swL is None or t < look or not np.isfinite(a[t]) or bpos[t] < 49:
            continue
        rg = h[t] - lo[t]
        if rg <= 0:
            continue
        b = bias.values[bpos[t]]
        sl_low, sw_high = lo[t - look:t + 1].min(), h[t - look:t + 1].max()
        if b >= 0 and sl_low < swL and c[t] > swL and c[t] > o[t] and (c[t] - lo[t]) / rg >= rej:
            out.append((t, 1, sl_low - stop_atr * a[t], swH))
        elif b < 0 and sw_high > swH and c[t] < swH and c[t] < o[t] and (h[t] - c[t]) / rg >= rej:
            out.append((t, -1, sw_high + stop_atr * a[t], swL))
    return out


def sweep_trades(h1: pd.DataFrame, h4: pd.DataFrame, cost_usd=0.40, params: dict | None = None,
                 name="SWEEP2 1h") -> pd.DataFrame:
    p = dict(SWEEP_DEFAULT, **(params or {}))
    o, h, lo, c = (h1[x].values.astype(float) for x in ("open", "high", "low", "close"))
    n, rows, busy = len(c), [], -1
    for t, side, stop, tgt in sweep_signals(h1, h4, **p):
        e = t + 1
        if e >= n or t < busy:
            continue
        en = o[e]
        risk, reward = (en - stop) * side, (tgt - en) * side
        if risk <= 0 or reward / risk < p["min_rr"]:
            continue
        ex, px = None, None
        for i in range(e, min(e + p["hold"], n)):
            if (lo[i] <= stop) if side > 0 else (h[i] >= stop):
                ex, px = i, (min(stop, o[i]) if side > 0 else max(stop, o[i]))
                break
            if (h[i] >= tgt) if side > 0 else (lo[i] <= tgt):
                ex, px = i, (max(tgt, o[i]) if side > 0 else min(tgt, o[i])) if i > e else tgt
                break
        if ex is None:
            ex = min(e + p["hold"], n) - 1
            px = c[ex]
        rows.append(dict(t_in=h1.index[e], t_out=h1.index[ex], side=side, r=((px - en) * side - cost_usd) / risk,
                         strategy=name, dist=risk))
        busy = ex
    return pd.DataFrame(rows, columns=["t_in", "t_out", "side", "r", "strategy", "dist"])
