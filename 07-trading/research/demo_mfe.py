"""A566 (24 Dec 2026): best and worst point of every closed demo trade since 11 Dec (Yahoo GC=F 1-minute, futures
basis removed at the entry minute). Times are the MT5 terminal journal's (UTC). Prints one row per trade. Research only."""
import datetime as dt

import pandas as pd
import yfinance as yf

# t_in UTC, t_out UTC, setup, side, entry, stop, exit price, pnl $ (MT5 journal + EA log, oracle-inspect 24 Dec)
TRADES = [
    ("2026-12-11 09:30", "2026-12-11 09:36", "EMT M5", -1, 3726.66, 3733.49, 3722.96, 14.80),
    ("2026-12-11 13:40", "2026-12-11 13:40", "EMT M5", -1, 3726.43, 3733.82, 3725.60, 2.49),
    ("2026-12-14 11:00", "2026-12-15 11:00", "Volume profile H1", -1, 3680.58, 3721.25, 3700.87, -20.29),
    ("2026-12-16 09:00", "2026-12-17 09:00", "Volume profile H1", -1, 3665.76, 3696.25, 3678.45, -12.69),
    ("2026-12-17 02:35", "2026-12-17 02:48", "EMT M5", -1, 3678.15, 3684.87, 3677.38, 3.08),
    ("2026-12-18 09:01", "2026-12-21 23:00", "Williams breakout", -1, 3660.59, 3693.74, 3622.65, 37.84),
    ("2026-12-18 14:00", "2026-12-18 20:00", "Volume profile H1", -1, 3637.62, 3677.75, 3654.71, -17.09),
    ("2026-12-22 10:00", "2026-12-23 11:39", "Donchian H4", -1, 3587.34, 3643.64, 3604.36, -17.07),
    ("2026-12-22 10:00", "2026-12-22 11:15", "Donchian H1", -1, 3587.60, 3615.55, 3590.56, -2.96),
    ("2026-12-22 10:00", "2026-12-22 11:15", "Volume profile H1", -1, 3587.54, 3614.25, 3590.60, -3.06),
    ("2026-12-22 19:10", "2026-12-22 20:50", "Pullback M5", -1, 3594.35, 3599.55, 3599.55, -5.20),
    ("2026-12-22 19:40", "2026-12-22 23:00", "Pullback M5", -1, 3595.84, 3601.15, 3601.15, -5.36),
    ("2026-12-22 23:30", "2026-12-23 20:30", "Pullback M15", -1, 3606.85, 3617.27, 3617.27, -10.42),
    ("2026-12-23 05:55", "2026-12-23 07:37", "Pullback M5", -1, 3597.18, 3603.93, 3603.93, -6.75),
    ("2026-12-23 07:30", "2026-12-23 07:45", "Pullback M5", -1, 3601.04, 3608.17, 3608.17, -7.13),
    ("2026-12-23 07:40", "2026-12-23 07:58", "Pullback M5", -1, 3603.63, 3610.55, 3610.55, -6.92),
    ("2026-12-23 07:55", "2026-12-23 11:39", "Pullback M5", -1, 3609.32, 3616.17, 3604.36, 4.96),
    ("2026-12-23 08:00", "2026-12-23 11:39", "Pullback M15", -1, 3609.95, 3622.26, 3604.36, 5.59),
    ("2026-12-23 19:55", "2026-12-23 20:17", "Pullback M5", -1, 3611.23, 3615.47, 3615.47, -4.24),
    ("2026-12-23 20:00", "2026-12-23 20:17", "Pullback M5", -1, 3611.19, 3615.52, 3615.52, -4.33),
    ("2026-12-23 23:15", "2026-12-24 04:15", "Pullback M15", -1, 3627.28, 3638.80, 3638.80, -11.52),
    ("2026-12-24 05:05", "2026-12-24 06:00", "Pullback M5", -1, 3645.31, 3650.90, 3649.19, -3.88),
]

RULES = {"v2.2 (+1.5R -> +0.5R)": [(1.5, 0.5)], "v2.2b Akhil (+0.5R -> BE+costs, 1.5->0.5, 2.5->1.5)": [(0.5, 0.0001), (1.5, 0.5), (2.5, 1.5)]}
end = dt.datetime.utcnow() + dt.timedelta(days=1); parts = []
for k in range(3):
    e = end - dt.timedelta(days=7 * k); s = e - dt.timedelta(days=7)
    d = yf.download("GC=F", start=s.strftime("%Y-%m-%d"), end=e.strftime("%Y-%m-%d"), interval="1m", progress=False, auto_adjust=False)
    d.columns = [c[0] if isinstance(c, tuple) else c for c in d.columns]; parts.append(d)
m = pd.concat(parts).sort_index(); m = m[~m.index.duplicated()]
m.index = m.index.tz_convert("UTC").tz_localize(None)
print("PRICES", len(m), m.index.min(), m.index.max())
for t_in, t_out, name, s, entry, stop, px_out, pnl in TRADES:
    seg = m[(m.index >= pd.Timestamp(t_in)) & (m.index <= pd.Timestamp(t_out))]
    if seg.empty:
        print("MFE", t_in, name, "no prices"); continue
    gap = float(seg.Open.iloc[0]) - entry; risk = abs(entry - stop)
    best = (seg.High.max() - gap) if s > 0 else (seg.Low.min() - gap)
    fav = s * (best - entry); when = (seg.High.idxmax() if s > 0 else seg.Low.idxmin())
    print("MFE", t_in, name, f"pnl {pnl:+.2f}", f"best +${fav:.2f}/oz = {fav / risk:+.2f}R at {when}", f"risk ${risk:.2f}", f"gap {gap:+.2f}")
    lot = abs(pnl / ((px_out - entry) * 100)) if px_out != entry else 0.01
    for rule, steps in RULES.items():
        cur = stop; peak = 0.0; out = None
        for ts, row in seg.iterrows():
            lo, hi = row.Low - gap, row.High - gap
            adv, fv = (lo, hi) if s > 0 else (hi + 0.15, lo + 0.15)
            if cur != stop and ((s > 0 and adv <= cur) or (s < 0 and adv >= cur)):
                out = s * (cur - entry); break
            peak = max(peak, s * (fv - entry) / risk); lk = None
            for at, to in steps:
                if peak >= at: lk = to if lk is None else max(lk, to)
            if lk is not None:
                lvl = entry + s * max(lk * risk, 0.40) if lk > 0 else entry + s * lk * risk
                cur = max(cur, lvl) if s > 0 else min(cur, lvl)
        res = round(out * lot * 100, 2) if out is not None else pnl
        print("RULE", rule, t_in, name, f"actual {pnl:+.2f}", f"with rule {res:+.2f}", "stopped by rule" if out is not None else "same exit")
