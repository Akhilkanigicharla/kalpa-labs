"""A561 pieces that need only numpy/pandas (tests/test_rework_parts.py): what price did inside each v1.9 trade, and the
trade's R when part of it is closed early or its stop moves to entry. Research only, not investment advice."""
from __future__ import annotations

import numpy as np
import pandas as pd

LOT = 0.01


def path_after(m: pd.DataFrame, t: pd.DataFrame, k_r: float, spread: float = 0.20):
    """For each trade: did price reach entry + k_r x risk before the trade's own exit (hit, t_hit), and after that, did
    price come back to the entry price before the exit (back, t_back)? 1-minute highs/lows from the minute after entry.
    Shorts need the bid a spread further to fill a buy-back, and the ask (bid + spread) back at entry to be stopped."""
    idx = m.index.values; hi = m.high.values; lo = m.low.values
    a = np.searchsorted(idx, t.t_in.values, "left") + 1; b = np.searchsorted(idx, t.t_out.values, "right")
    e = t.entry.values; rk = np.abs(e - t.stop.values); s = t.side.values; n = len(t)
    hit = np.zeros(n, bool); back = np.zeros(n, bool); th = t.t_out.values.copy(); tb = t.t_out.values.copy()
    for i in range(n):
        if b[i] <= a[i]:
            continue
        if s[i] > 0:
            j = np.flatnonzero(hi[a[i]:b[i]] >= e[i] + k_r * rk[i])
        else:
            j = np.flatnonzero(lo[a[i]:b[i]] <= e[i] - k_r * rk[i] - spread)
        if not len(j):
            continue
        hit[i] = True; h = a[i] + j[0]; th[i] = idx[h]
        if h + 1 >= b[i]:
            continue
        jj = np.flatnonzero(lo[h + 1:b[i]] <= e[i]) if s[i] > 0 else np.flatnonzero(hi[h + 1:b[i]] + spread >= e[i])
        if len(jj):
            back[i] = True; tb[i] = idx[h + 1 + jj[0]]
    return hit, pd.DatetimeIndex(th), back, pd.DatetimeIndex(tb)


def part_share(lot: np.ndarray, share: float) -> np.ndarray:
    """The share of the position that can really be closed: whole 0.01 lots only (0 when the trade is 0.01 lot)."""
    lot = np.asarray(lot, float)
    part = np.floor(lot * share / LOT + 1e-9) * LOT
    return np.where(lot > 0, part / np.where(lot > 0, lot, 1), 0.0)


def new_r(r, hit, back, risk_px, k_r=1.0, share=0.0, be=False, spread=0.20):
    """R of the whole trade: `share` closed at +k_r when hit; the rest keeps the trade's own exit, or exits at entry
    (losing the spread) if be and price came back to entry after the hit."""
    r = np.asarray(r, float); rest = np.where(be & hit & back, -spread / np.asarray(risk_px, float), r)
    return np.where(hit, share * k_r + (1 - share) * rest, r)


def add_rows(t: pd.DataFrame, hit, th, back, tb, w=0.5, spread=0.20) -> pd.DataFrame:
    """Add-on trade when a v1.9 trade reaches +1R: enters there, stop at the first trade's entry, exits with the first
    trade (R = its R - 1) or at the first trade's entry (R = -1) if price comes back first; it pays its own spread."""
    a = t[hit].copy(); rk = (a.entry - a.stop).abs(); s = a.side
    a["entry"], a["stop"] = a.entry + s * rk, a.entry
    a["t_in"] = th[hit]; a["t_out"] = np.where(back[hit], tb[hit], a.t_out)
    a["r"] = np.where(back[hit], -1.0, a.r - 1.0) - spread / rk; a["w"] = a.w * w; a["name"] = a.name + " (add)"
    return a
