"""A587 (25 Dec 2026): the gold ideas Akhil sent that were never run on gold, each tested ALONE, exact rules first.
List: /mnt/project-files/gold-bot/gold-ideas-list-2026-12-25.xlsx ("Not tested yet").

1. Critical Trading playlist (28 Nov, rules 6 Dec): the 13 daily rules of research/a249_playlist.py, unchanged, on gold
   daily bars (OANDA 1-minute -> server days). Long or flat, as the videos teach. Position from the next day's close
   (no look-ahead). Cost $0.20/oz a side, double $0.40. Baseline: gold held for the same share of days (gold rose a
   lot, so a long-only rule must beat that, not zero).
2. Revelio "Turtle" (14 Nov): Turtle System 1 (20-day breakout in, 10-day opposite breakout out) and System 2 (55/20),
   long and short, stop 2 x ATR(20) from entry, as Faith's "Way of the Turtle" gives them. Result in R and $ at 0.25%
   of $10K a trade.
3. Opening and closing candle (24 Dec): London opening range (the 08:00-09:00 London H1 bar; stop orders at its high
   and low until 16:00 server, stop at the other side, out at 2R or 23:45 server) and the closing candle (a daily bar
   closing in its top/bottom quarter: next day in its direction at the open, stop at its low/high, out at day end).
   Akhil named the idea, not the rule, so these are the textbook versions; nothing tuned here.
Versions tried are counted. 2016-2024 is the main test; 2025-2026 is shown as a weak check (seen before).
Usage (from 07-trading): python3 research/untested_ideas.py /tmp/oanda_m1.parquet. Research only. Demo only."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
SPREAD, RISK_USD = 0.20, 25.0
tried = 0


def daily(m: pd.DataFrame) -> pd.DataFrame:
    return m.resample("1D").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()


def summ(rows: pd.DataFrame, col: str) -> dict:
    out = {}
    for tag, mk in (("2016-2024", rows.year <= 2024), ("2025-2026 weak check", rows.year >= 2025)):
        r = rows[mk]
        if not len(r):
            continue
        yrs = r.groupby("year")[col].sum(); eq = r[col].cumsum().values
        out[tag] = dict(trades=len(r), wins=int((r.r > 0).sum()), losers=int((r.r < 0).sum()), avg_loss_r=round(float(r.r[r.r < 0].mean()), 2) if (r.r < 0).any() else 0,
                        usd=round(float(r.usd.sum())), usd_cost2=round(float(r.usd2.sum())), worst_drop=round(float((np.maximum.accumulate(eq) - eq).max())),
                        losing_years=int((yrs < 0).sum()), years=len(yrs))
    return out


def critical_trading(d: pd.DataFrame):
    global tried
    import a249_playlist as A
    c = d.close; ret = c.pct_change().fillna(0.0)
    for name, idea in A.IDEAS.items():
        for p in idea["grid"]:
            tried += 1
            w = idea["fn"](d, p).reindex(d.index).fillna(0.0).astype(float).shift(1).fillna(0.0)
            ch = w.diff().abs().fillna(w.iloc[0]); cost = ch * SPREAD / c
            out = {}
            for tag, mk in (("2016-2024", (d.index.year >= 2016) & (d.index.year <= 2024)), ("2025-2026 weak check", d.index.year >= 2025)):
                g = (w * ret - cost)[mk]; g2 = (w * ret - 2 * cost)[mk]; inn = float(w[mk].mean())
                eq = (1 + g).cumprod(); yrs = (1 + g).groupby(g.index.year).prod() - 1
                base = (1 + ret[mk] * inn).prod() - 1
                out[tag] = dict(entries=int((w[mk].diff() > 0).sum()), days_in=round(inn, 3), ret_pct=round(100 * float(eq.iloc[-1] - 1), 1),
                                ret_pct_cost2=round(100 * float((1 + g2).prod() - 1), 1), max_drop_pct=round(100 * float((1 - eq / eq.cummax()).max()), 1),
                                losing_years=int((yrs < 0).sum()), same_days_in_gold_pct=round(100 * float(base), 1))
            print("CT", name, json.dumps(p, default=str), json.dumps(out), flush=True)


def turtle(d: pd.DataFrame):
    global tried
    hi, lo, cl, op = d.high.values, d.low.values, d.close.values, d.open.values
    tr = np.maximum(hi[1:] - lo[1:], np.maximum(abs(hi[1:] - cl[:-1]), abs(lo[1:] - cl[:-1])))
    n = pd.Series(np.r_[np.nan, tr]).rolling(20).mean().values
    for sysn, ein, eout in (("S1 20/10", 20, 10), ("S2 55/20", 55, 20)):
        tried += 1
        H = pd.Series(hi).rolling(ein).max().shift(1).values; Lw = pd.Series(lo).rolling(ein).min().shift(1).values
        Xh = pd.Series(hi).rolling(eout).max().shift(1).values; Xl = pd.Series(lo).rolling(eout).min().shift(1).values
        rows = []; pos = 0
        for i in range(60, len(d)):
            if pos == 0:
                for s, lvl in ((1, H[i]), (-1, Lw[i])):
                    if (s > 0 and hi[i] > lvl) or (s < 0 and lo[i] < lvl):
                        e = max(lvl, op[i]) if s > 0 else min(lvl, op[i]); stop = e - s * 2 * n[i - 1]; pos = s; ent, st, t0 = e, stop, i
                        break
                continue
            ex = None
            if (pos > 0 and lo[i] <= st) or (pos < 0 and hi[i] >= st):
                ex = min(st, op[i]) if pos > 0 else max(st, op[i])
            elif (pos > 0 and lo[i] < Xl[i]) or (pos < 0 and hi[i] > Xh[i]):
                ex = min(Xl[i], op[i]) if pos > 0 else max(Xh[i], op[i])
            if ex is not None:
                risk = abs(ent - st); r = (pos * (ex - ent) - SPREAD) / risk; oz = RISK_USD / risk
                rows.append(dict(year=d.index[t0].year, r=r, usd=r * RISK_USD, usd2=r * RISK_USD - SPREAD * oz)); pos = 0
        rows = pd.DataFrame(rows); print("TURTLE", sysn, json.dumps(summ(rows, "usd2")), flush=True)


def candles(m: pd.DataFrame, d: pd.DataFrame):
    global tried
    h1 = m.resample("1h").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    # London opening range: 08:00 London = 10:00 server
    tried += 1; rows = []
    for day, g in m.groupby(m.index.normalize()):
        rb = h1.loc[(h1.index >= day + pd.Timedelta("10h")) & (h1.index < day + pd.Timedelta("11h"))]
        if not len(rb):
            continue
        top, bot = rb.high.iat[0], rb.low.iat[0]; rng = top - bot
        if rng <= 0.5:
            continue
        w = g[(g.index >= day + pd.Timedelta("11h")) & (g.index < day + pd.Timedelta("23h45min"))]
        armed = w[w.index < day + pd.Timedelta("16h")]
        up = np.flatnonzero(armed.high.values > top); dn = np.flatnonzero(armed.low.values < bot)
        if not len(up) and not len(dn):
            continue
        s = 1 if (len(up) and (not len(dn) or up[0] <= dn[0])) else -1; k = up[0] if s > 0 else dn[0]
        e = top if s > 0 else bot; st = bot if s > 0 else top; tp = e + s * 2 * rng; rest = w.iloc[k:]; ex = None
        for hh, ll in zip(rest.high.values, rest.low.values):
            if (s > 0 and ll <= st) or (s < 0 and hh >= st):
                ex = st; break
            if (s > 0 and hh >= tp) or (s < 0 and ll <= tp):
                ex = tp; break
        ex = rest.close.values[-1] if ex is None else ex
        r = (s * (ex - e) - SPREAD) / rng; oz = RISK_USD / rng
        rows.append(dict(year=day.year, r=r, usd=r * RISK_USD, usd2=r * RISK_USD - SPREAD * oz))
    print("OPENING_RANGE London 08:00", json.dumps(summ(pd.DataFrame(rows), "usd2")), flush=True)
    # closing candle: close in the top or bottom quarter -> next day in that direction, stop at its low/high, out at day end
    tried += 1; rows = []
    for i in range(1, len(d) - 1):
        hi, lo, cl = d.high.iat[i], d.low.iat[i], d.close.iat[i]; rg = hi - lo
        if rg <= 0:
            continue
        pos = (cl - lo) / rg; s = 1 if pos >= 0.75 else (-1 if pos <= 0.25 else 0)
        if not s:
            continue
        e = d.open.iat[i + 1]; st = lo if s > 0 else hi; risk = s * (e - st)
        if risk <= 0.5:
            continue
        hit = (d.low.iat[i + 1] <= st) if s > 0 else (d.high.iat[i + 1] >= st)
        ex = st if hit else d.close.iat[i + 1]; r = (s * (ex - e) - SPREAD) / risk; oz = RISK_USD / risk
        rows.append(dict(year=d.index[i + 1].year, r=r, usd=r * RISK_USD, usd2=r * RISK_USD - SPREAD * oz))
    print("CLOSING_CANDLE quarter", json.dumps(summ(pd.DataFrame(rows), "usd2")), flush=True)


def main(path):
    import live_gates as L
    m = L.load(path); m = m[m.index >= "2015-01-01"]; d = daily(m)
    turtle(d); candles(m, d); critical_trading(d)
    print("VERSIONS_TRIED", tried, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
