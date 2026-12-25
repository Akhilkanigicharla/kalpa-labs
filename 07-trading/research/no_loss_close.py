"""A583 (25 Dec 2026): Akhil's rule "if it SL that ok but you can't close a trade in loss", tested before it goes on the demo.

Same entries as the demo (v1.8 list 2016-2026, fixed $10K, OANDA 1-minute). Two ways to end a trade, each with his
profit rule (exit A: +0.5R -> entry + costs, then steps) and with v2.2 (exit B):
  now:    the setup's own exit (time, channel, trend, day-end, bailout) closes the trade at market, in profit or loss.
  v2.5:   the own exit closes only if the trade is at entry + $0.10/oz + one more spread (+ that minute's slippage,
          standing in for the wider spread then) or better; else it is left to its stop and closed the first minute it
          is back there (the EA retries the exit every second; A589).
Own exits fill at the minute's open less the same slippage as a stop.
Stop fills: at the stop, or at the bar's open if price jumped past it, then worse by $0.05/oz, or by $1.00/oz on the
first minute after a market pause over 30 minutes (weekends, holidays) and in the two minutes after 8:30 AM and
2:00 PM New York time on every weekday (US data and Fed times; on most days nothing is released, so this is harsh).
Double costs: another $0.20/oz on every trade. The bar where the own exit fires is checked for a stop first, which
fixes the leftover cases where the replay let a trade with its stop at entry + costs end below entry. The first lock is
at least entry + spread x2 + $0.10, as the EA does (A570, CProfitLock), not only entry + 0.05R.
The research list has no Friday cut, news de-risk or daily stop, so those are not in either column; the report counts
how many losing trades v2.5 would hold over a weekend and through 8:30 AM / 2:00 PM, and what the gap cost them.
Usage (from 07-trading): python3 research/no_loss_close.py /tmp/oanda_m1.parquet. Research only. Demo only."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import exit_brain as EB  # noqa: E402
import exits_v23 as X  # noqa: E402

BUF, SLIP, SLIP_BAD = 0.10, 0.05, 1.00


@njit(cache=True)
def manage2(o, h, l, slip, a, x, s, entry, stop, r_orig, v, spread, nlc, buf):
    """-> r, exit bar, peak R, kind (0 own exit, 1 first stop, 2 locked stop, 3 held then closed at entry+buf,
    4 held then stopped, 5 data ended while held), R lost past the stop."""
    n = len(o); risk = abs(entry - stop)
    d = o[a] - (entry - spread if s > 0 else entry)
    cur = stop; peak = 0.0; best = entry; held = False; lmin = (2.0 * spread + 0.10) / risk   # A570 EA floor
    for i in range(a, n):
        adv = (l[i] if s > 0 else h[i] + spread) - d
        fav = (h[i] if s > 0 else l[i] + spread) - d
        oi = o[i] - d + (0.0 if s > 0 else spread)
        if (s > 0 and adv <= cur) or (s < 0 and adv >= cur):
            px = cur
            if (s > 0 and oi < cur) or (s < 0 and oi > cur):
                px = oi
            px -= s * slip[i]
            r = s * (px - entry) / risk; lim = s * (cur - entry) / risk
            k = 4 if held else (1 if cur == stop else 2)
            return r, i, peak, k, max(0.0, lim - r)
        need = buf + spread + slip[i]                                  # A589: EA waits for one more spread in profit
        if held:
            tgt = entry + s * need
            if (s > 0 and fav >= tgt) or (s < 0 and fav <= tgt):
                px = tgt
                if (s > 0 and oi > tgt) or (s < 0 and oi < tgt):
                    px = oi
                return s * (px - s * slip[i] - entry) / risk, i, peak, 3, 0.0
            continue
        if i == x:
            fill = oi - s * slip[i]                                   # a market close slips like a stop (A583 check 5)
            r_own = s * (fill - entry) / risk
            if nlc and s * (oi - entry) < need:
                held = True
                tgt = entry + s * need
                if (s > 0 and fav >= tgt) or (s < 0 and fav <= tgt):
                    return (need - slip[i]) / risk, i, peak, 3, 0.0
                continue
            return r_own, i, peak, 0, 0.0
        pk = s * (fav - entry) / risk
        if pk > peak:
            peak = pk; best = fav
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
    return s * (o[n - 1] - d - entry) / risk, n - 1, peak, 5, 0.0


def slip_array(idx: pd.DatetimeIndex) -> np.ndarray:
    sl = np.full(len(idx), SLIP)
    gap = np.r_[True, np.diff(idx.values).astype("timedelta64[m]").astype(int) > 30]
    ny = (idx - pd.Timedelta("7h"))                       # server = New York + 7 h
    mins = ny.hour * 60 + ny.minute; wk = ny.weekday < 5
    news = wk & (((mins >= 510) & (mins < 512)) | ((mins >= 840) & (mins < 842)))
    sl[gap | news] = SLIP_BAD
    return sl


def stats(t, r, e, lot_mult, beyond, kind, idx):
    lotk = t.risk_px.values * t.lot.values * 100.0 * lot_mult
    usd = r * lotk; c2 = usd - 20.0 * t.lot.values * lot_mult
    s = pd.Series(c2, index=pd.DatetimeIndex(idx[e])).sort_index(); eq = s.cumsum().values
    yrs = pd.Series(c2, index=t.t_in.dt.year.values).groupby(level=0).sum()
    own_loss = int(((kind == 0) & (r < 0) & (r > -0.98)).sum())         # own exit at market in loss (not a stop)
    return dict(trades=len(t), usd=round(float(usd.sum())), usd_cost2=round(float(c2.sum())),
                max_dd_cost2=round(float((np.maximum.accumulate(eq) - eq).max())), losing_years=int((yrs < 0).sum()),
                wins=int((r > 0).sum()), losers=int((r < 0).sum()), avg_loss_usd=round(float(usd[r < 0].mean()), 2),
                worst_trade_usd=round(float(usd.min()), 2), bot_closed_in_loss=own_loss,
                stop_losses=int(((kind == 1) | (kind == 2) | (kind == 4)).sum()),
                past_stop_trades=int((beyond * t.risk_px.values >= 0.50).sum()), past_stop_usd=round(float((beyond * lotk).sum())),
                worst_past_stop_usd=round(float((beyond * lotk).max()), 2),
                held_then_closed_flat=int((kind == 3).sum()), held_then_stopped=int((kind == 4).sum()),
                held_at_data_end=int((kind == 5).sum()),
                profit_to_loss=int(0), by_year={int(k): round(float(v)) for k, v in yrs.items()})


def overlap(t, a_idx, e_idx, idx, lot_mult):
    """Most stop-risk open at once ($, as at entry) and most trades open at once."""
    risk = t.risk_px.values * t.lot.values * 100.0 * lot_mult
    ev = np.r_[a_idx, e_idx]; dv = np.r_[risk, -risk]; cv = np.r_[np.ones(len(t)), -np.ones(len(t))]
    o = np.lexsort((dv, ev)); return round(float(np.cumsum(dv[o]).max())), int(np.cumsum(cv[o]).max())


def main(path):
    import live_gates as L
    m = L.load(path); o, h, l = m.open.values, m.high.values, m.low.values; idx = m.index
    d = pd.read_csv(HERE / "validation" / "final-bot-account-trades.csv", parse_dates=["t_in", "t_out"])
    t = d[d.variant == "v1.8"].sort_values("t_in").reset_index(drop=True)
    t = t[(t.t_in >= idx[0]) & (t.t_out <= idx[-1])].reset_index(drop=True); t["risk_px"] = (t.entry - t.stop).abs()
    a = np.searchsorted(idx.values, t.t_in.values); x = np.minimum(np.searchsorted(idx.values, t.t_out.values), len(idx) - 1)
    s = np.where(t.side.astype(str).isin(["1", "buy", "1.0"]), 1, -1); slip = slip_array(idx)
    out = {}
    for ex, nm in (("A his rule", EB.A_NAME), ("B v2.2", EB.B_NAME)):
        v = np.array(X.VARIANTS[nm], dtype=np.float64)
        for mode, nlc in (("now", False), ("v2.5 no loss close", True)):
            res = [manage2(o, h, l, slip, int(a[j]), int(x[j]), int(s[j]), float(t.entry.iat[j]), float(t.stop.iat[j]),
                           float(t.r.iat[j]), v, X.SPREAD, nlc, BUF) for j in range(len(t))]
            r, e, pk, kind, bey = (np.array(z) for z in zip(*res)); e = e.astype(int); kind = kind.astype(int)
            st = stats(t, r, e, np.ones(len(t)), bey, kind, idx)
            st["profit_to_loss"] = int(((pk >= 0.5) & (r < 0)).sum())
            st["profit_to_loss_causes"] = {"stop jumped past entry+costs (gap)": int(((pk >= 0.5) & (r < 0) & (kind == 2)).sum()),
                                           "other": int(((pk >= 0.5) & (r < 0) & (kind != 2)).sum())}
            st["most_open_risk_usd"], st["most_open_trades"] = overlap(t, a, e, idx, np.ones(len(t)))
            held = kind >= 3
            wk = (pd.DatetimeIndex(idx[e]).isocalendar().week.values != t.t_in.dt.isocalendar().week.values)
            st["held_over_weekend"] = int((held & wk).sum())
            st["held_over_weekend_past_stop_usd"] = round(float((bey * t.risk_px.values * t.lot.values * 100)[held & wk].sum()))
            st["days_held_median"] = round(float(np.median((pd.DatetimeIndex(idx[e][held]) - pd.DatetimeIndex(t.t_in[held])).total_seconds() / 86400)) if held.any() else 0.0, 2)
            out[(ex, mode)] = (r, e, kind)
            print("ROW", ex, "|", mode, json.dumps(st), flush=True)
    # days where losses past the stop were largest (the account floor is $9,300 against about $9,748 now)
    r, e, kind = out[("A his rule", "v2.5 no loss close")]
    lotk = t.risk_px.values * t.lot.values * 100.0
    day = pd.Series(np.minimum(r, 0) * lotk, index=pd.DatetimeIndex(idx[e]).normalize()).groupby(level=0).sum().sort_values()
    print("WORST_DAYS_v2.5_A", json.dumps({str(k.date()): round(float(v)) for k, v in day.head(5).items()}), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
