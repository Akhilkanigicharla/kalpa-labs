"""A585 (25 Dec 2026): trade and account simulator for the quant-grade gold brain, with the demo bot's own rules.

manage3   one trade, minute by minute. Same rules and fills as no_loss_close.manage2 (his rule on: a losing trade ends only
          at its stop; its own exit waits for entry + $0.10 + one more spread, A589; bot closes slip like stops), plus the minute the stop first reaches entry or better (from then on it carries no open risk) and
          an optional Friday close of trades in profit (sensitivity check only).
account   the demo EA's account rules on a fixed $10K: Lot() rounding (0.01 step, 0.01 lot taken only if it risks at most
          2x the budget, else the trade is skipped), 2% open risk, 10 trades a day, 2 losing trades a setup a day,
          2 open trades a setup, 1% day stop. Sizes from the brain multiply the risk budget before rounding, as
          CMixEngine::Lot does.
Costs     spread $0.20 and slippage are inside manage3; swap = the demo broker's logged $12.60 (buy) / $4.60 (sell) per
          lot per night, three nights on Wednesday; "double" adds $0.20 an ounce to every trade.
Tests: tests/test_gq_brain.py. Research only, not investment advice."""
from __future__ import annotations

import numpy as np
import pandas as pd
from numba import njit

SPREAD, BUF = 0.20, 0.10
SWAP_LONG, SWAP_SHORT = 12.60, 4.60
DOUBLE = 0.20                       # extra $ an ounce
EQ, RISK_PCT = 10000.0, 0.25
STEP, MIN_LOT_X, MAX_LOT = 0.01, 2.0, 0.10
OPEN_CAP, MAX_DAY, SETUP_LOSSES, PER_SETUP, DAY_STOP = 200.0, 10, 2, 2, 100.0
N_ = np.nan
# (first lock at R, to R, second at, to, third at, to, keep from R, share)
EXITS = {
    "A": (.5, .05, 1.5, .5, 2.5, 1.5, 4.0, .6),      # Akhil's rule as on the demo
    "C": (.5, .05, N_, 0, N_, 0, N_, 0),             # +0.5R -> breakeven + costs, then the setup's own exit
    "D": (.5, .05, 1.5, .5, N_, 0, N_, 0),           # C, and +0.5R locked at +1.5R
    "B": (1.5, .5, N_, 0, N_, 0, N_, 0),             # v2.2
    "O": (N_, 0, N_, 0, N_, 0, N_, 0),               # the setup's own exit, no lock (reference only)
}


@njit(cache=True)
def manage3(o, h, l, slip, fri, a, x, s, entry, stop, v, spread, buf, friday):
    """-> r, exit bar, peak R, kind (0 own exit, 1 first stop, 2 locked stop, 3 held then closed at entry + costs,
    4 held then stopped, 5 data ended, 6 Friday close in profit), bar where the stop first covered entry (or exit bar)."""
    n = len(o); risk = abs(entry - stop); d = o[a] - (entry - spread if s > 0 else entry)
    cur = stop; peak = 0.0; held = False; lmin = (2.0 * spread + 0.10) / risk; safe = -1
    for i in range(a, n):
        adv = (l[i] if s > 0 else h[i] + spread) - d
        fav = (h[i] if s > 0 else l[i] + spread) - d
        oi = o[i] - d + (0.0 if s > 0 else spread)
        if (s > 0 and adv <= cur) or (s < 0 and adv >= cur):
            px = oi if ((s > 0 and oi < cur) or (s < 0 and oi > cur)) else cur
            r = s * (px - s * slip[i] - entry) / risk
            return r, i, peak, (4 if held else (1 if cur == stop else 2)), (i if safe < 0 else safe)
        need = buf + spread + slip[i]; tgt = entry + s * need                       # the EA waits for one more spread in profit
        if held:
            if (s > 0 and fav >= tgt) or (s < 0 and fav <= tgt):
                px = oi if ((s > 0 and oi > tgt) or (s < 0 and oi < tgt)) else tgt
                return s * (px - s * slip[i] - entry) / risk, i, peak, 3, (i if safe < 0 else safe)
            continue
        if friday and fri[i] and s * (oi - entry) >= need:
            return s * (oi - s * slip[i] - entry) / risk, i, peak, 6, (i if safe < 0 else safe)
        if i == x:
            if s * (oi - entry) < need:
                held = True
                if (s > 0 and fav >= tgt) or (s < 0 and fav <= tgt):
                    return (need - slip[i]) / risk, i, peak, 3, (i if safe < 0 else safe)
                continue
            return s * (oi - s * slip[i] - entry) / risk, i, peak, 0, (i if safe < 0 else safe)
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
            if safe < 0 and s * (cur - entry) >= 0:
                safe = i
    return s * (o[n - 1] - d - entry) / risk, n - 1, peak, 5, (n - 1 if safe < 0 else safe)


@njit(cache=True)
def manage_all(o, h, l, slip, fri, a, x, s, entry, stop, v, spread, buf, friday):
    n = len(a); r = np.empty(n); e = np.empty(n, np.int64); p = np.empty(n); k = np.empty(n, np.int64); sf = np.empty(n, np.int64)
    for j in range(n):
        r[j], e[j], p[j], k[j], sf[j] = manage3(o, h, l, slip, fri, a[j], x[j], s[j], entry[j], stop[j], v, spread, buf, friday)
    return r, e, p, k, sf


def slip_array(idx: pd.DatetimeIndex) -> np.ndarray:
    import no_loss_close as NL
    return NL.slip_array(idx)


def friday_cut(idx: pd.DatetimeIndex) -> np.ndarray:
    return np.asarray((idx.weekday == 4) & (idx.hour >= 22))


def nights(t_in, t_out) -> np.ndarray:
    """Broker nights held: server midnights crossed on weekdays, the one after Wednesday counts three times."""
    a = pd.DatetimeIndex(t_in).normalize(); b = pd.DatetimeIndex(t_out).normalize()
    d0 = pd.Timestamp("2000-01-03")                                                       # a Monday
    w = np.array([1, 1, 3, 1, 1, 0, 0]); cum = np.r_[0, np.cumsum(w)]                     # midnight ending Mon..Sun

    def upto(d):
        k = (d - d0).days.values
        return (k // 7) * 7 + cum[k % 7]
    return (upto(b) - upto(a)).astype(float)


def net_r(r, risk_px, side, t_in, t_out, double=True) -> np.ndarray:
    """R after swap (and the extra $0.20 an ounce when double)."""
    sw = nights(t_in, t_out) * np.where(np.asarray(side) > 0, SWAP_LONG, SWAP_SHORT) / 100.0
    return r - (sw + (DOUBLE if double else 0.0)) / risk_px


def ea_lot(risk_usd: float, dist: float, keep_min: bool = False, base_usd: float = 0.0) -> float:
    """CMixEngine::Lot. keep_min: a down-sized trade falls back to 0.01 lot if 0.01 lot would be allowed at the normal
    size (base_usd), instead of being skipped."""
    eff = dist + SPREAD; lot = np.floor(risk_usd / (eff * 100.0) / STEP + 1e-9) * STEP
    if lot < STEP - 1e-9:
        ok = STEP * eff * 100.0 <= MIN_LOT_X * (max(risk_usd, base_usd) if keep_min else risk_usd)
        lot = STEP if ok else 0.0
    return round(min(lot, MAX_LOT), 2)


def account(t: pd.DataFrame, r, t_out, t_safe, mult, keep_min: bool, double: bool = True) -> pd.DataFrame:
    """t: t_in, name, side, w, risk_px sorted by t_in. r is the trade's R before swap and extra cost. mult 0 = skipped by
    the brain. Returns one row per trade: why skipped ('' = taken), lot, usd (net)."""
    import heapq
    ti = t.t_in.values.astype("datetime64[ns]"); to = np.asarray(t_out).astype("datetime64[ns]"); ts = np.asarray(t_safe).astype("datetime64[ns]")
    nm = t.name.values; w = t.w.values.astype(float); rp = t.risk_px.values.astype(float); sd = t.side.values
    nr = net_r(np.asarray(r, float), rp, sd, ti, to, double); day = ti.astype("datetime64[D]")
    out_day = to.astype("datetime64[D]"); live = []; why = np.empty(len(t), dtype=object); lots = np.zeros(len(t)); usd = np.zeros(len(t))
    pnl: dict = {}; taken: dict = {}; losses: dict = {}; opened: list = []
    for j in range(len(t)):
        while live and live[0][0] <= ti[j]:
            _, q = heapq.heappop(live); pnl[out_day[q]] = pnl.get(out_day[q], 0.0) + usd[q]
            if usd[q] < 0:
                losses[(nm[q], out_day[q])] = losses.get((nm[q], out_day[q]), 0) + 1
        opened = [q for q in opened if to[q] > ti[j]]
        base = EQ * RISK_PCT / 100.0 * w[j]; lot = ea_lot(base * mult[j], rp[j], keep_min, base) if mult[j] > 0 else 0.0
        risk = (rp[j] + SPREAD) * lot * 100.0
        if mult[j] <= 0:
            why[j] = "brain"
        elif lot <= 0:
            why[j] = "min lot"
        elif taken.get(day[j], 0) >= MAX_DAY:
            why[j] = "10 a day"
        elif pnl.get(day[j], 0.0) <= -DAY_STOP:
            why[j] = "day stop"
        elif losses.get((nm[j], day[j]), 0) >= SETUP_LOSSES:
            why[j] = "setup 2 losses"
        elif sum(nm[q] == nm[j] for q in opened) >= PER_SETUP:
            why[j] = "2 open"
        elif sum((rp[q] + SPREAD) * lots[q] * 100.0 for q in opened if ts[q] > ti[j]) + risk > OPEN_CAP:
            why[j] = "open risk"
        else:
            why[j] = ""; lots[j] = lot; usd[j] = nr[j] * rp[j] * lot * 100.0
            taken[day[j]] = taken.get(day[j], 0) + 1; opened.append(j); heapq.heappush(live, (to[j], j))
    return pd.DataFrame(dict(t_in=t.t_in.values, t_out=to, name=nm, side=sd, why=why, lot=lots, usd=usd, r=np.asarray(r, float)))
