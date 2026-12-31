"""A552 top-down inputs for the gold ML brain (23 Dec 2026, Akhil: "Use this add as additional to ml brain", on a reel
that says: before a trade, 4H = what's the direction, 1H = where is liquidity, 15M = where is my setup, 5M = what's my
confirmation).

Every input is read at the trade's entry minute from bars that had already CLOSED (a bar is indexed by its close time
and looked up with "close time <= entry"), so nothing from the future leaks in. tests/test_topdown_features.py cuts the
prices at each entry and checks every value is unchanged.

Definitions (fixed before any result; sources in research/topdown-brain-2026-12-23.md section 1):
  Swing high/low: a fractal with 2 bars each side (high above the 2 bars before, not below the 2 bars after); it is
  only known once the 2nd bar after it has closed.
  4H direction   td_h4_bos  +1 after an H4 close above the last confirmed H4 swing high, -1 after a close below the
                            last confirmed swing low (break of structure); held until the other side breaks. Signed by the
                            trade's side, so +1 = the trade goes with the 4H direction.
                 td_h4_ema  side of the last H4 close vs its EMA50, signed by the trade's side.
  1H liquidity   td_liq_room  distance from entry to the nearest untaken liquidity in the trade's direction (an H1 swing
                            high that no later H1 bar has traded above, or the previous day's high if today has not traded
                            above it; mirror for sells), in H1 ATR14, capped at 10.
                 td_liq_risk  same for the nearest untaken liquidity behind the trade (where its stop sits), capped at 10.
                 td_sweep   1 if, in the last 4 closed H1 bars, a bar took an opposite-side swing (a low under an H1 swing
                            low for a buy) and closed back beyond it: a liquidity sweep.
  15M setup      td_m15_fvg  1 if entry is inside, or within 0.25 M15 ATR of, an in-direction M15 fair value gap (bar k-2
                            high below bar k low for a buy, gap at least 0.25 ATR) formed in the last 16 closed M15 bars
                            and not yet closed through.
                 td_m15_pos  where entry sits in the last 32 closed M15 bars' range, 0 = the far end against the trade
                            (discount for a buy), 1 = the end in its direction (premium for a buy).
  5M confirm     td_m5_bos  1 if one of the last 6 closed M5 bars closed beyond the last confirmed M5 swing in the
                            trade's direction (break of structure).
                 td_m5_engulf  1 if the last closed M5 bar is an engulfing bar in the trade's direction.
  td_score = [td_h4_bos > 0] + [td_liq_room >= 1] + [td_m15_fvg or td_m15_pos <= 0.5] + [td_m5_bos or td_m5_engulf], 0-4.
Research only, not investment advice."""
from __future__ import annotations

import numpy as np
import pandas as pd

TD = ["td_h4_bos", "td_h4_ema", "td_liq_room", "td_liq_risk", "td_sweep", "td_m15_fvg", "td_m15_pos", "td_m5_bos",
      "td_m5_engulf", "td_score"]
CAP = 10.0
N_SW = 2


def bars(m: pd.DataFrame, rule: str) -> pd.DataFrame:
    """OHLC bars indexed by CLOSE time (start + rule)."""
    b = m.resample(rule, label="left", closed="left").agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                                                           close=("close", "last")).dropna()
    b.index = b.index + pd.Timedelta(rule)
    return b


def atr(b: pd.DataFrame, n: int = 14) -> np.ndarray:
    pc = b.close.shift()
    tr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean().values


def swings(h: np.ndarray, lo: np.ndarray, n: int = N_SW):
    """Boolean arrays: bar k is a swing high / swing low. Known only at bar k+n's close."""
    L = len(h); sh = np.zeros(L, bool); sl = np.zeros(L, bool)
    if L < 2 * n + 1:
        return sh, sl
    k = np.arange(n, L - n)
    hb = np.max([h[k - d] for d in range(1, n + 1)], axis=0); ha = np.max([h[k + d] for d in range(1, n + 1)], axis=0)
    lb = np.min([lo[k - d] for d in range(1, n + 1)], axis=0); la = np.min([lo[k + d] for d in range(1, n + 1)], axis=0)
    sh[k] = (h[k] > hb) & (h[k] >= ha); sl[k] = (lo[k] < lb) & (lo[k] <= la)
    return sh, sl


def last_confirmed(vals: np.ndarray, flag: np.ndarray, n: int = N_SW) -> np.ndarray:
    """At each bar j (after its close): the value of the latest swing confirmed by then (swing k confirmed at k+n)."""
    out = np.full(len(vals), np.nan); idx = np.flatnonzero(flag)
    s = pd.Series(np.nan, index=np.arange(len(vals)))
    conf = idx + n; ok = conf < len(vals)
    s.iloc[conf[ok]] = vals[idx[ok]]
    out[:] = s.ffill().values
    return out


def bos_state(b: pd.DataFrame) -> np.ndarray:
    """+1 / -1 / 0 structure state after each bar's close."""
    h, lo, c = b.high.values, b.low.values, b.close.values
    sh, sl = swings(h, lo)
    lsh = last_confirmed(h, sh); lsl = last_confirmed(lo, sl)
    # the level a close is judged against is the one confirmed by the PREVIOUS bar's close
    ph = np.r_[np.nan, lsh[:-1]]; pl = np.r_[np.nan, lsl[:-1]]
    st = np.zeros(len(c)); cur = 0.0
    for j in range(len(c)):
        if ph[j] == ph[j] and c[j] > ph[j]:
            cur = 1.0
        elif pl[j] == pl[j] and c[j] < pl[j]:
            cur = -1.0
        st[j] = cur
    return st


def next_beyond(vals: np.ndarray, up: bool) -> np.ndarray:
    """For each k: first index j > k with vals[j] > vals[k] (up) or < vals[k] (down); len(vals) if none."""
    nx = np.full(len(vals), len(vals)); stack = []
    for j in range(len(vals)):
        v = vals[j]
        while stack and ((v > vals[stack[-1]]) if up else (v < vals[stack[-1]])):
            nx[stack.pop()] = j
        stack.append(j)
    return nx


def at(b: pd.DataFrame, ti: pd.DatetimeIndex) -> np.ndarray:
    """Index of the last bar CLOSED at or before each time (-1 if none)."""
    return np.searchsorted(b.index.values, ti.values, "right") - 1


def topdown_features(m: pd.DataFrame, t: pd.DataFrame) -> pd.DataFrame:
    """Add the TD columns to trade list t (needs t_in, side, entry). m = 1-minute OHLC indexed by minute start."""
    t = t.copy(); ti = pd.DatetimeIndex(t.t_in); s = np.where(t.side.values.astype(float) > 0, 1.0, -1.0)
    e = t.entry.values.astype(float); n = len(t)

    # ---- 4H direction
    b4 = bars(m, "4h"); k4 = at(b4, ti); st4 = bos_state(b4)
    ema = b4.close.ewm(span=50, adjust=False).mean().values; side4 = np.sign(b4.close.values - ema)
    ok4 = k4 >= 0
    t["td_h4_bos"] = np.where(ok4, st4[np.maximum(k4, 0)] * s, 0.0)
    t["td_h4_ema"] = np.where(ok4 & (k4 >= 49), side4[np.maximum(k4, 0)] * s, 0.0)

    # ---- 1H liquidity
    b1 = bars(m, "1h"); k1 = at(b1, ti); h1, l1, c1 = b1.high.values, b1.low.values, b1.close.values; a1 = atr(b1)
    sh, sl = swings(h1, l1); nxh = next_beyond(h1, True); nxl = next_beyond(l1, False)
    ish = np.flatnonzero(sh); isl = np.flatnonzero(sl)
    d1 = bars(m, "1D"); kd = at(d1, ti)
    pdh = np.where(kd >= 0, d1.high.values[np.maximum(kd, 0)], np.nan); pdl = np.where(kd >= 0, d1.low.values[np.maximum(kd, 0)], np.nan)
    day = m.index.normalize()                                        # today's high/low from minutes BEFORE the entry minute
    hcm = m.high.groupby(day).cummax().values; lcm = m.low.groupby(day).cummin().values
    jm = np.searchsorted(m.index.values, ti.values, "left") - 1; jj = np.maximum(jm, 0)
    same = (jm >= 0) & (day.values[jj] == ti.normalize().values)
    dh_v = np.where(same, hcm[jj], np.nan); dl_v = np.where(same, lcm[jj], np.nan)
    room = np.full(n, CAP); risk = np.full(n, CAP); sweep = np.zeros(n)
    for i in range(n):
        c = k1[i]
        if c < 20 or not a1[c] == a1[c] or a1[c] <= 0:
            room[i] = np.nan; risk[i] = np.nan; continue
        lo_k = c - 300
        hs = ish[(ish >= lo_k) & (ish + N_SW <= c)]; hs = hs[nxh[hs] > c]          # confirmed, not yet traded above
        ls = isl[(isl >= lo_k) & (isl + N_SW <= c)]; ls = ls[nxl[ls] > c]
        up = list(h1[hs]); dn = list(l1[ls])
        if pdh[i] == pdh[i] and not (dh_v[i] == dh_v[i] and dh_v[i] > pdh[i]):
            up.append(pdh[i])
        if pdl[i] == pdl[i] and not (dl_v[i] == dl_v[i] and dl_v[i] < pdl[i]):
            dn.append(pdl[i])
        up = np.array(up); dn = np.array(dn)
        a_up = up[up > e[i]] - e[i]; a_dn = e[i] - dn[dn < e[i]]
        d_up = a_up.min() / a1[c] if len(a_up) else CAP; d_dn = a_dn.min() / a1[c] if len(a_dn) else CAP
        room[i], risk[i] = (d_up, d_dn) if s[i] > 0 else (d_dn, d_up)
        # sweep of the opposite side in the last 4 closed H1 bars: swing taken by bar j, close back beyond it
        if s[i] > 0:
            cand = isl[(isl >= lo_k) & (nxl[isl] <= c) & (nxl[isl] > c - 4)]
            cand = cand[cand + N_SW < nxl[cand]]                                     # confirmed before it was taken
            sweep[i] = float(np.any(c1[nxl[cand]] > l1[cand])) if len(cand) else 0.0
        else:
            cand = ish[(ish >= lo_k) & (nxh[ish] <= c) & (nxh[ish] > c - 4)]
            cand = cand[cand + N_SW < nxh[cand]]
            sweep[i] = float(np.any(c1[nxh[cand]] < h1[cand])) if len(cand) else 0.0
    t["td_liq_room"] = np.minimum(room, CAP); t["td_liq_risk"] = np.minimum(risk, CAP); t["td_sweep"] = sweep

    # ---- 15M setup
    b15 = bars(m, "15min"); k15 = at(b15, ti); h, lo, c = b15.high.values, b15.low.values, b15.close.values; a15 = atr(b15)
    fvg = np.zeros(n); pos = np.full(n, np.nan)
    for i in range(n):
        k = k15[i]
        if k < 40 or not a15[k] == a15[k] or a15[k] <= 0:
            continue
        hh = h[k - 31:k + 1].max(); ll = lo[k - 31:k + 1].min()
        if hh > ll:
            p = (e[i] - ll) / (hh - ll); pos[i] = p if s[i] > 0 else 1.0 - p
        tol = 0.25 * a15[k]
        for j in range(k - 15, k + 1):                                              # gap made by bars j-2, j-1, j
            if s[i] > 0:
                bot, top = h[j - 2], lo[j]
                if top - bot >= tol and not (c[j + 1:k + 1] < bot).any() and bot - tol <= e[i] <= top + tol:
                    fvg[i] = 1.0; break
            else:
                top, bot = lo[j - 2], h[j]
                if top - bot >= tol and not (c[j + 1:k + 1] > top).any() and bot - tol <= e[i] <= top + tol:
                    fvg[i] = 1.0; break
    t["td_m15_fvg"] = fvg; t["td_m15_pos"] = np.clip(pos, 0.0, 1.0)

    # ---- 5M confirmation
    b5 = bars(m, "5min"); k5 = at(b5, ti); o5, h5, l5, c5 = b5.open.values, b5.high.values, b5.low.values, b5.close.values
    sh5, sl5 = swings(h5, l5); lsh = last_confirmed(h5, sh5); lsl = last_confirmed(l5, sl5)
    ph = np.r_[np.nan, lsh[:-1]]; pl = np.r_[np.nan, lsl[:-1]]
    bu = (c5 > ph).astype(float); bd = (c5 < pl).astype(float)
    bu6 = pd.Series(bu).rolling(6, min_periods=1).max().values; bd6 = pd.Series(bd).rolling(6, min_periods=1).max().values
    po, pc = np.r_[np.nan, o5[:-1]], np.r_[np.nan, c5[:-1]]
    eng_u = (c5 > o5) & (pc < po) & (c5 >= po) & (o5 <= pc)
    eng_d = (c5 < o5) & (pc > po) & (c5 <= po) & (o5 >= pc)
    ok5 = k5 >= 1; kk = np.maximum(k5, 0)
    t["td_m5_bos"] = np.where(ok5, np.where(s > 0, bu6[kk], bd6[kk]), 0.0)
    t["td_m5_engulf"] = np.where(ok5, np.where(s > 0, eng_u[kk], eng_d[kk]).astype(float), 0.0)

    t["td_score"] = ((t.td_h4_bos > 0).astype(int) + (t.td_liq_room >= 1.0).astype(int)
                     + ((t.td_m15_fvg > 0) | (t.td_m15_pos <= 0.5)).astype(int)
                     + ((t.td_m5_bos > 0) | (t.td_m5_engulf > 0)).astype(int)).astype(float)
    return t
