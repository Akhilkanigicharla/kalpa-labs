"""A569 (24 Dec 2026): screen of new gold concepts Akhil asked for before real money (session opens and closes, day and
week opens, previous-day levels, London PM fix, Sunday gaps, round numbers, closing candles, day of week, real yields and
the dollar). Rules are fixed in advance with no parameters tuned, so nothing is fitted to the holdout.
Every trade: 0.30% of a fixed $10K risked, 0.01-lot minimum (taken only if it risks <= 2x budget), cost $0.40 an ounce
(double the $0.20 used elsewhere). Holdout: 2024-07-01 to the end of the data, reported apart and never used to choose.
Pass (pre-declared): >= 150 trades, average R > 0 before AND in the holdout, t-stat above the Bonferroni line for the
number of concepts, and v2.2 + it makes more money than v2.2 alone without a deeper worst drop.
Usage (from 07-trading): python3 research/concept_screen.py /tmp/oanda_m1.parquet [fred_dir]. Simulated test, not advice."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
COST, BUDGET, HOLD = 0.40, 30.0, pd.Timestamp("2024-07-01")


@njit(cache=True)
def sim(o, h, l, c, a, s, stop, tgt, xmax, cost):
    """R of one trade entered at the open of minute a; stop first inside a minute; time exit at the close of xmax."""
    entry = o[a]; risk = abs(entry - stop)
    if risk <= 0:
        return np.nan, a
    for i in range(a, xmax + 1):
        if (s > 0 and l[i] <= stop) or (s < 0 and h[i] >= stop):
            return -1.0 - cost / risk, i
        if tgt == tgt and ((s > 0 and h[i] >= tgt) or (s < 0 and l[i] <= tgt)):
            return s * (tgt - entry) / risk - cost / risk, i
    return s * (c[xmax] - entry) / risk - cost / risk, xmax


def load(path):
    d = pd.read_parquet(path)
    t = pd.DatetimeIndex(pd.to_datetime(d["time_utc"], utc=True)).tz_convert(None)
    return pd.DataFrame(dict(open=d.open.values, high=d.high.values, low=d.low.values, close=d.close.values), index=t).sort_index()


def first(idx, ts):
    k = idx.searchsorted(ts); return k if k < len(idx) else None


def concepts(m: pd.DataFrame, atr_d: pd.Series, bias: dict):
    """Yield (concept, entry_ts, side, stop_px, target_px or nan, exit_ts). Prices are OANDA mid; times UTC."""
    days = m.groupby(m.index.normalize()); prev = None; week_open = None; fri_close = None
    for day, g in days:
        if len(g) < 600:
            prev = g; continue
        dow = day.dayofweek; a = atr_d.get(day, np.nan)
        if not a == a:
            prev = g; continue
        if dow == 0 or week_open is None or (prev is not None and (day - prev.index[0].normalize()).days > 1):
            week_open = g.open.iloc[0]
            if fri_close is not None:                                      # Sunday-to-Monday gap fill
                gap = g.open.iloc[0] - fri_close
                if abs(gap) > 0.25 * a:
                    s = -1 if gap > 0 else 1
                    yield "gap fill", g.index[0], s, g.open.iloc[0] - s * 0.5 * a, fri_close, g.index[0] + pd.Timedelta(hours=12)
        asia = g.between_time("00:00", "06:59")
        lon = g.between_time("07:00", "15:59"); ny = g.between_time("13:30", "20:59")
        if len(asia) > 300 and len(lon) > 300:
            hi, lo = asia.high.max(), asia.low.min(); rng = hi - lo
            if 0.2 * a < rng < 1.5 * a:
                up = lon[lon.high > hi]; dn = lon[lon.low < lo]
                tu = up.index[0] if len(up) else None; td = dn.index[0] if len(dn) else None
                if tu is not None and (td is None or tu < td):
                    yield "Asia range break at London", tu, 1, lo, hi + rng, day + pd.Timedelta(hours=20)
                    back = lon[(lon.index > tu) & (lon.close < hi)]
                    if len(back): yield "Asia range false-break fade", back.index[0], -1, lon.high[lon.index <= back.index[0]].max() + 0.1 * a, lo, day + pd.Timedelta(hours=20)
                elif td is not None:
                    yield "Asia range break at London", td, -1, hi, lo - rng, day + pd.Timedelta(hours=20)
                    back = lon[(lon.index > td) & (lon.close > lo)]
                    if len(back): yield "Asia range false-break fade", back.index[0], 1, lon.low[lon.index <= back.index[0]].min() - 0.1 * a, hi, day + pd.Timedelta(hours=20)
        o_ny = g.between_time("13:30", "13:59")
        if len(o_ny) > 20 and len(ny) > 200:
            hi, lo = o_ny.high.max(), o_ny.low.min(); after = ny[ny.index >= day + pd.Timedelta(hours=14)]
            up = after[after.high > hi]; dn = after[after.low < lo]
            tu = up.index[0] if len(up) else None; td = dn.index[0] if len(dn) else None
            if tu is not None and (td is None or tu < td): yield "New York opening range break", tu, 1, lo, np.nan, day + pd.Timedelta(hours=20, minutes=55)
            elif td is not None: yield "New York opening range break", td, -1, hi, np.nan, day + pd.Timedelta(hours=20, minutes=55)
        if prev is not None and len(lon):
            ph, pl, pc = prev.high.max(), prev.low.min(), prev.close.iloc[-1]
            up = lon[lon.high > ph]; dn = lon[lon.low < pl]
            if len(up): yield "previous-day high break", up.index[0], 1, ph - 0.5 * a, np.nan, day + pd.Timedelta(hours=20)
            if len(dn): yield "previous-day low break", dn.index[0], -1, pl + 0.5 * a, np.nan, day + pd.Timedelta(hours=20)
            if len(up): yield "previous-day high fade", up.index[0], -1, ph + 0.5 * a, pc, day + pd.Timedelta(hours=20)
            if len(dn): yield "previous-day low fade", dn.index[0], 1, pl - 0.5 * a, pc, day + pd.Timedelta(hours=20)
            rng = ph - pl                                                   # closing candle near its high / low
            if rng > 0 and (pc - pl) / rng >= 0.8: yield "strong close: follow next day", g.index[0], 1, g.open.iloc[0] - a, np.nan, day + pd.Timedelta(hours=20)
            if rng > 0 and (pc - pl) / rng <= 0.2: yield "strong close: follow next day", g.index[0], -1, g.open.iloc[0] + a, np.nan, day + pd.Timedelta(hours=20)
        noon = g[g.index >= day + pd.Timedelta(hours=12)]
        if len(noon) > 300:
            p = noon.open.iloc[0]; s = 1 if p > g.open.iloc[0] else -1        # side of the day's open at noon
            yield "with the daily open at noon", noon.index[0], s, p - s * 0.5 * a, np.nan, day + pd.Timedelta(hours=20)
            if week_open is not None:
                s = 1 if p > week_open else -1
                yield "with the weekly open at noon", noon.index[0], s, p - s * 0.5 * a, np.nan, day + pd.Timedelta(hours=20)
            fix = g[(g.index >= day + pd.Timedelta(hours=15)) & (g.index < day + pd.Timedelta(hours=15, minutes=5))]
            pre = g[(g.index >= day + pd.Timedelta(hours=13)) & (g.index < day + pd.Timedelta(hours=15))]
            if len(fix) and len(pre) > 60:
                mv = fix.open.iloc[0] - pre.open.iloc[0]
                if abs(mv) > 0.2 * a:
                    s = -1 if mv > 0 else 1
                    yield "London PM fix reversal", fix.index[0], s, fix.open.iloc[0] - s * 0.5 * a, np.nan, day + pd.Timedelta(hours=20)
        rn = g.between_time("07:00", "19:59")                                # first touch of a $50 level in the day
        if len(rn) > 300:
            lvl = round(rn.open.iloc[0] / 50.0) * 50.0
            for lv in (lvl - 50, lvl, lvl + 50):
                hit = rn[(rn.low <= lv) & (rn.high >= lv)]
                if len(hit) and hit.index[0] > rn.index[0]:
                    s = 1 if rn.open.iloc[0] > lv else -1                      # came down to it: buy; came up: sell
                    yield "round-number first-touch fade", hit.index[0], s, lv - s * 0.4 * a, lv + s * 0.8 * a, day + pd.Timedelta(hours=20)
                    break
        if dow == 0:
            yield "Monday long (day-of-week)", g.index[0] + pd.Timedelta(hours=7), 1, g.open.iloc[0] - a, np.nan, day + pd.Timedelta(hours=20)
        if dow == 4:
            yield "Friday short (day-of-week)", g.index[0] + pd.Timedelta(hours=7), -1, g.open.iloc[0] + a, np.nan, day + pd.Timedelta(hours=20)
        for name, b in bias.items():                                         # fundamental daily bias, value known 2 days earlier
            v = b.get(day, np.nan)
            if v == v and len(lon):
                s = 1 if v < 0 else -1                                        # falling real yield / dollar -> gold up
                yield name, lon.index[0], s, lon.open.iloc[0] - s * a, np.nan, day + pd.Timedelta(hours=20)
        if len(g): fri_close = g.close.iloc[-1] if dow == 4 else fri_close
        prev = g


def fred_bias(fred_dir):
    out = {}
    for sid, name in (("DFII10", "real yield falling 20d -> long"), ("DTWEXBGS", "dollar falling 20d -> long")):
        p = Path(fred_dir or "") / f"{sid}.csv"
        if not p.exists():
            print("FRED missing", sid); continue
        d = pd.read_csv(p); d.columns = ["date", "v"]; d["v"] = pd.to_numeric(d.v, errors="coerce")
        s = d.dropna().set_index(pd.to_datetime(d.dropna().date)).v
        ch = (s - s.shift(20)).shift(2)                                       # known two days later (publication lag)
        out[name] = ch.reindex(pd.date_range(s.index[0], s.index[-1] + pd.Timedelta(days=5)), method="ffill")
    return out


def summary(df):
    r = df.r.values; usd = df.usd.values
    s = pd.Series(usd, index=df.t_out).sort_index(); eq = s.cumsum()
    t = r.mean() / (r.std(ddof=1) / math.sqrt(len(r))) if len(r) > 2 and r.std() > 0 else 0.0
    yrs = df.groupby(df.t_in.dt.year).usd.sum()
    return dict(trades=len(df), per_week=round(len(df) / max(1, (df.t_in.max() - df.t_in.min()).days / 7), 1),
                win=round(float((r > 0).mean()), 3), avg_r=round(float(r.mean()), 3), t=round(float(t), 2),
                usd=round(float(usd.sum())), max_dd=round(float((eq.cummax() - eq).max())),
                losing_years=int((yrs < 0).sum()), years={int(k): round(float(v)) for k, v in yrs.items()})


def main(path, fred_dir=None):
    m = load(path); m = m[m.index >= "2015-06-01"]
    o, h, l, c = (m[k].values for k in ("open", "high", "low", "close")); idx = m.index
    dd = m.resample("1D").agg({"high": "max", "low": "min", "close": "last"}).dropna()
    tr = pd.concat([dd.high - dd.low, (dd.high - dd.close.shift()).abs(), (dd.low - dd.close.shift()).abs()], axis=1).max(axis=1)
    atr_d = tr.rolling(14).mean().shift(1)                                   # yesterday's daily ATR
    rows = []
    for name, ts, s, stop, tgt, xt in concepts(m, atr_d, fred_bias(fred_dir)):
        a = first(idx, ts); x = first(idx, xt)
        if a is None or x is None or x <= a:
            continue
        x = min(x, len(idx) - 1)
        if (s > 0 and stop >= o[a]) or (s < 0 and stop <= o[a]):
            continue
        r, e = sim(o, h, l, c, a, s, float(stop), float(tgt) if tgt == tgt else np.nan, x, COST)
        if not r == r:
            continue
        risk = abs(o[a] - stop); lot = math.floor(BUDGET / (risk * 100) * 100) / 100
        if lot < 0.01:
            if risk * 1.0 > 2 * BUDGET: continue
            lot = 0.01
        rows.append((name, idx[a], idx[e], s, r, r * risk * lot * 100, risk))
    t = pd.DataFrame(rows, columns=["name", "t_in", "t_out", "side", "r", "usd", "risk_px"])
    names = sorted(t.name.unique()); line = 0.0
    from statistics import NormalDist
    line = float(NormalDist().inv_cdf(1 - 0.05 / max(1, len(names))))
    print("CONCEPTS_TRIED", len(names), "bonferroni_t", round(line, 2))
    res = {}
    for nm in names:
        d = t[t.name == nm]; pre, post = d[d.t_in < HOLD], d[d.t_in >= HOLD]
        res[nm] = dict(all=summary(d), before=summary(pre) if len(pre) > 2 else {}, holdout=summary(post) if len(post) > 2 else {})
        ok = (len(d) >= 150 and res[nm]["before"].get("avg_r", -1) > 0 and res[nm]["holdout"].get("avg_r", -1) > 0 and res[nm]["all"]["t"] > line)
        res[nm]["passes_screen"] = bool(ok)
        print("CONCEPT", nm, json.dumps(res[nm]), flush=True)
    base = pd.read_csv(HERE / "validation" / "final-bot-account-trades.csv", parse_dates=["t_in", "t_out"])
    base = base[base.variant == "v1.8"]; bd = base.groupby(base.t_out.dt.normalize()).usd.sum()
    def dd_of(x): eq = x.sort_index().cumsum(); return float((eq.cummax() - eq).max())
    print("BASE v2.1 list (no lock)", dict(usd=round(float(bd.sum())), max_dd=round(dd_of(bd))))
    rng = np.random.default_rng(7)
    for nm in names:
        d = t[t.name == nm]; cd = d.groupby(d.t_out.dt.normalize()).usd.sum()
        both = bd.add(cd[(cd.index >= bd.index.min()) & (cd.index <= bd.index.max())], fill_value=0.0)
        corr = float(bd.reindex(cd.index).fillna(0).corr(cd)) if len(cd) > 30 else float("nan")
        n_yr = max(1, int(len(d) / max(1, (d.t_in.max() - d.t_in.min()).days / 365)))
        mc = [(lambda x: float((np.maximum.accumulate(np.cumsum(x)) - np.cumsum(x)).max()))(rng.choice(d.usd.values, n_yr)) for _ in range(2000)]
        res[nm]["with_base"] = dict(usd=round(float(both.sum())), max_dd=round(dd_of(both)), corr_daily=round(corr, 2),
                                   adds=bool(both.sum() > bd.sum() and dd_of(both) <= dd_of(bd)), mc_1yr_drop_p95=round(float(np.quantile(mc, 0.95))))
        print("COMBO", nm, json.dumps(res[nm]["with_base"]), flush=True)
    t.to_csv("/tmp/concept_trades.csv", index=False)
    small = (t.risk_px * 100 * 0.01 <= 0.02 * 100.0).mean()                 # ₹10,000 ~ $100: 0.01 lot within 2% of it
    print("INR10K share of trades a 0.01 lot can size at <=2% of $100:", round(float(small), 3))
    return res


if __name__ == "__main__":
    main(*sys.argv[1:])
