"""A630: one gold trade minute by minute with Akhil's rule and the demo's costs, for the learning loop.

manage() and the swap count are the demo bot's exit rules as written in research/gq_sim.py on branch gold-quant-brain
(A585/A589, commit 61f007f): a losing trade ends only at its stop; the rule's own exit waits for entry + $0.10 + one more
spread; bot closes slip like stops. Copied, not imported, because that branch is not in main. Entry prices of a buy hold
the spread. Results are in R (1R = the first stop's distance) after spread, slippage, overnight fees and, in the hard
test, another $0.20 an ounce."""
from __future__ import annotations

import numpy as np
import pandas as pd

try:
    from numba import njit
except ImportError:                                       # slow but the same numbers (small tests on a machine without it)
    def njit(*a, **k):
        return a[0] if a and callable(a[0]) else (lambda f: f)

SPREAD, BUF, SLIP, SLIP_BAD, DOUBLE = 0.20, 0.10, 0.05, 1.00, 0.20
SWAP_LONG, SWAP_SHORT = 12.60, 4.60                       # $ a lot a night (demo broker's log), three nights on Wednesday
RISK_USD, MIN_LOT_X = 25.0, 2.0                           # 0.25% of $10K; 0.01 lot is taken only up to 2x that
N_ = np.nan
# (first lock at R, to R, second at, to, third at, to, keep from R, share). All start: +0.5R -> entry plus costs.
EXITS = {"A": (.5, .05, 1.5, .5, 2.5, 1.5, 4.0, .6), "C": (.5, .05, N_, 0, N_, 0, N_, 0), "D": (.5, .05, 1.5, .5, N_, 0, N_, 0)}


@njit(cache=True)
def manage(o, h, l, slip, a, x, s, entry, stop, v, spread, buf):
    """-> r, exit index, peak R, kind (0 own exit, 1 first stop, 2 locked stop, 3 held then closed at entry + costs,
    4 held then stopped, 5 data ended)."""
    n = len(o); risk = abs(entry - stop); d = o[a] - (entry - spread if s > 0 else entry)
    cur = stop; peak = 0.0; held = False; lmin = (2.0 * spread + 0.10) / risk
    for i in range(a, n):
        adv = (l[i] if s > 0 else h[i] + spread) - d
        fav = (h[i] if s > 0 else l[i] + spread) - d
        oi = o[i] - d + (0.0 if s > 0 else spread)
        if (s > 0 and adv <= cur) or (s < 0 and adv >= cur):
            px = oi if ((s > 0 and oi < cur) or (s < 0 and oi > cur)) else cur
            return s * (px - s * slip[i] - entry) / risk, i, peak, (4 if held else (1 if cur == stop else 2))
        need = buf + spread + slip[i]; tgt = entry + s * need
        if held:
            if (s > 0 and fav >= tgt) or (s < 0 and fav <= tgt):
                px = oi if ((s > 0 and oi > tgt) or (s < 0 and oi < tgt)) else tgt
                return s * (px - s * slip[i] - entry) / risk, i, peak, 3
            continue
        if i == x:
            if s * (oi - entry) < need:
                held = True
                if (s > 0 and fav >= tgt) or (s < 0 and fav <= tgt):
                    return (need - slip[i]) / risk, i, peak, 3
                continue
            return s * (oi - s * slip[i] - entry) / risk, i, peak, 0
        pk = s * (fav - entry) / risk
        if pk > peak:
            peak = pk
        want = -1e9
        for k in range(3):
            at = v[2 * k]; to = v[2 * k + 1]
            if at == at and peak >= at:
                want = max(want, max(to, lmin) if k == 0 else to)
        if v[6] == v[6] and peak >= v[6]:
            want = max(want, v[7] * peak)
        if want > -1e9:
            lk = entry + s * want * risk
            cur = max(cur, lk) if s > 0 else min(cur, lk)
    return s * (o[n - 1] - d - entry) / risk, n - 1, peak, 5


@njit(cache=True)
def manage_all(o, h, l, slip, a, x, s, entry, stop, v, spread, buf, one_at_a_time):
    """All signals in time order. one_at_a_time: a signal that comes while the rule's last trade is open is left out (kind -1)."""
    n = len(a); r = np.zeros(n); e = np.zeros(n, np.int64); p = np.zeros(n); k = np.full(n, -1, np.int64); busy = -1
    for j in range(n):
        if one_at_a_time and a[j] <= busy:
            continue
        r[j], e[j], p[j], k[j] = manage(o, h, l, slip, a[j], x[j], s[j], entry[j], stop[j], v, spread, buf)
        busy = e[j]
    return r, e, p, k


def slip_array(idx: pd.DatetimeIndex) -> np.ndarray:
    """$0.05 on every stop and bot close, $1.00 after a break in trading and at 8:30 AM / 2:00 PM New York (server = NY + 7 h)."""
    sl = np.full(len(idx), SLIP); gap = np.r_[True, np.diff(idx.values).astype("timedelta64[m]").astype(int) > 30]
    ny = idx - pd.Timedelta("7h"); mins = ny.hour * 60 + ny.minute
    sl[gap | ((ny.weekday < 5) & (((mins >= 510) & (mins < 512)) | ((mins >= 840) & (mins < 842))))] = SLIP_BAD
    return sl


def nights(t_in, t_out) -> np.ndarray:
    """Broker nights held: server midnights crossed on weekdays, the one after Wednesday counts three times."""
    d0 = pd.Timestamp("2000-01-03"); cum = np.r_[0, np.cumsum([1, 1, 3, 1, 1, 0, 0])]

    def upto(d):
        k = np.asarray((d - d0).days); return (k // 7) * 7 + cum[k % 7]
    return (upto(pd.DatetimeIndex(t_out).normalize()) - upto(pd.DatetimeIndex(t_in).normalize())).astype(float)


def net_r(r, risk_px, side, t_in, t_out, double) -> np.ndarray:
    swap = nights(t_in, t_out) * np.where(np.asarray(side) > 0, SWAP_LONG, SWAP_SHORT) / 100.0
    return r - (swap + (DOUBLE if double else 0.0)) / risk_px


def fits_min_lot(risk_px) -> np.ndarray:
    """The EA leaves a trade out when even 0.01 lot (1 ounce) risks more than twice the budget."""
    return (np.asarray(risk_px) + SPREAD) <= MIN_LOT_X * RISK_USD
