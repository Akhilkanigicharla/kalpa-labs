"""A485, trial T0039: the "trend reset" stock rule from Akhil's reel (Jordi Visser, 12 Dec 2026) on bias-free Nifty 100 lists.
Rules: research/validation/trend-reset-2026-12-12.md section 1 (pushed before the run, 431aa4d).
Run (cloud only, needs Yahoo): python3 07-trading/research/trend_reset.py   -> reports/trend-reset-2026-12-12.json
Research only, paper only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SMA, SLOPE, ROC, HOLD, COST, STRESS = 200, 21, 63, 63, 0.003, 0.006
PRIMARY = (0.03, 0.15); GRID = [(b, p) for b in (0.03, 0.05) for p in (0.10, 0.15, 0.20)]
SPLIT = pd.Timestamp("2019-01-01"); START = pd.Timestamp("2011-01-01")


def trend_ok(px: pd.DataFrame) -> pd.DataFrame:
    """Close above the 200-day average, and the average higher than 21 trading days ago."""
    ma = px.rolling(SMA, min_periods=SMA).mean()
    return (px > ma) & (ma > ma.shift(SLOPE))


def reset_signal(px: pd.DataFrame, band: float, prior: float) -> pd.DataFrame:
    """Trend OK, 63-day rate of change within +-band, and its high over the 63 days before at least `prior`."""
    roc = px / px.shift(ROC) - 1
    return trend_ok(px) & (roc.abs() <= band) & (roc.shift(1).rolling(ROC, min_periods=ROC).max() >= prior)


def trades(px: pd.DataFrame, sig: pd.DataFrame, member: pd.DataFrame, bench: pd.Series, one_open: bool = True) -> pd.DataFrame:
    """Buy at the next day's close, sell 63 trading days later (last price if prices stop). One open trade per stock."""
    idx = px.index; b = bench.reindex(idx).ffill().values; rows = []
    ok = (sig & member.reindex_like(sig).fillna(False)).values
    for j, c in enumerate(px.columns):
        p = px[c].values; free = 0
        for i in np.flatnonzero(ok[:, j]):
            e = i + 1
            if e >= len(idx) or (one_open and e < free) or np.isnan(p[e]) or idx[i] < START:
                continue
            x = min(e + HOLD, len(idx) - 1); seg = p[e:x + 1]; good = np.flatnonzero(~np.isnan(seg))
            x = e + int(good[-1])                                       # prices stopped: last price
            if x <= e or np.isnan(b[e]) or np.isnan(b[x]):
                continue
            rows.append((c, idx[e], idx[x], p[x] / p[e] - 1, b[x] / b[e] - 1, x - e)); free = x + 1
    return pd.DataFrame(rows, columns=["stock", "t_in", "t_out", "ret", "bench", "days"])


def stats(t: pd.DataFrame, cost: float) -> dict:
    if not len(t):
        return dict(n=0, avg_net=0.0, avg_excess=0.0, win=0.0)
    net = t.ret - cost
    return dict(n=int(len(t)), avg_net=round(float(net.mean()), 5), avg_excess=round(float((net - t.bench).mean()), 5), win=round(float((net > 0).mean()), 4))


def judge(t: pd.DataFrame, base: pd.DataFrame, last2: pd.Timestamp) -> dict:
    a, b_, l = t[t.t_in < SPLIT], t[t.t_in >= SPLIT], t[t.t_in >= last2]; ba, bb = base[base.t_in < SPLIT], base[base.t_in >= SPLIT]
    r = dict(all=stats(t, COST), y2011_18=stats(a, COST), y2019_on=stats(b_, COST), last2=stats(l, COST), stress=stats(t, STRESS),
             base_2011_18=stats(ba, COST), base_2019_on=stats(bb, COST), base_all=stats(base, COST))
    c1 = r["all"]["n"] >= 200; c2 = all(r[k]["n"] > 0 and r[k]["avg_excess"] > 0 for k in ("y2011_18", "y2019_on", "last2"))
    c3 = r["stress"]["avg_excess"] > 0; c4 = r["y2011_18"]["avg_net"] > r["base_2011_18"]["avg_net"] and r["y2019_on"]["avg_net"] > r["base_2019_on"]["avg_net"]
    r.update(checks=dict(trades_200=bool(c1), excess_all_periods=bool(c2), stress=bool(c3), beats_trend_only=bool(c4)), passed=bool(c1 and c2 and c3 and c4))
    return r


def membership(px: pd.DataFrame, mem: dict) -> pd.DataFrame:
    """True where the stock is in the index list in force for that day's month (A290 rule)."""
    months = sorted(mem); out = pd.DataFrame(False, index=px.index, columns=px.columns)
    for (y, mth), days in px.groupby([px.index.year, px.index.month]).groups.items():
        same = [m for m in months if (m.year, m.month) == (y, mth)]; prev = [m for m in months if m <= days[-1].date()]
        if not same and not prev:
            continue
        names = [c for c in mem[same[0] if same else max(prev)] if c in out.columns]
        out.loc[days, names] = True
    return out


def month_ends(px: pd.DataFrame) -> pd.DataFrame:
    last = px.groupby([px.index.year, px.index.month]).tail(1).index
    return pd.DataFrame(px.index.isin(last)[:, None].repeat(px.shape[1], 1), index=px.index, columns=px.columns)


def main() -> int:
    sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
    import a273_multi_strategy as A
    from src import index_membership as im
    mem = im.load_monthly("N100"); ids = sorted({s for v in mem.values() for s in v if not s.startswith("NAME:")})
    px = A.repair(A.yahoo([f"{s}.NS" for s in ids], "a485_pit_stocks")); px.columns = [c.replace(".NS", "") for c in px.columns]
    px = px.loc[px.index >= "2009-06-01", ~px.columns.duplicated()].sort_index()
    bench = A.repair(A.yahoo(["NIFTYBEES.NS"], "a485_bench")).iloc[:, 0]
    member = membership(px, mem); last2 = px.index.max() - pd.DateOffset(years=2)
    base = trades(px, trend_ok(px) & month_ends(px), member, bench, one_open=False)
    t = trades(px, reset_signal(px, *PRIMARY), member, bench); res = judge(t, base, last2)
    res["grid"] = [dict(band=b, prior=p, **{k: v for k, v in stats(trades(px, reset_signal(px, b, p), member, bench), COST).items()}) for b, p in GRID]
    res.update(data=dict(stocks_with_prices=int(px.shape[1]), ids_in_lists=len(ids), first=str(px.index.min().date()), last=str(px.index.max().date())),
               by_year={str(y): stats(g, COST) for y, g in t.groupby(t.t_in.dt.year)})
    out = HERE.parent / "reports"; out.mkdir(exist_ok=True)
    (out / "trend-reset-2026-12-12.json").write_text(json.dumps(res, indent=1)); t.round(5).to_csv(out / "trend-reset-trades-2026-12-12.csv", index=False)
    print(json.dumps({k: res[k] for k in ("all", "y2011_18", "y2019_on", "last2", "stress", "base_all", "checks", "passed", "data")})); return 0


if __name__ == "__main__":
    sys.exit(main())
