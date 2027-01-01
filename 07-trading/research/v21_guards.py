"""A565 (23 Dec 2026): replay check of the v2.1 real-money guards on the v1.8 trade list (v1.9/v2.0 share its setups).
Input: research/validation/final-bot-account-trades.csv (variant v1.8, 2016-2026, fixed $10K, single costs).
Rules are causal: a loss counts only once its trade has closed before the next entry.
Run: python3 research/v21_guards.py research/validation/final-bot-account-trades.csv"""
import heapq
import sys

import pandas as pd


def stats(x, last, tag):
    x = x.sort_values("t_out"); eq = x.usd.cumsum(); dd = (eq.cummax() - eq).max()
    g, l = x.usd[x.usd > 0].sum(), -x.usd[x.usd < 0].sum()
    yrs = x.groupby(x.t_in.dt.year).usd.sum()
    l12 = x[x.t_in >= last - pd.Timedelta(days=365)].usd.sum()
    print(f"{tag:38s} n={len(x):6d} ${x.usd.sum():8.0f} cost+0.20 ${(x.usd - 20 * x.lot).sum():7.0f} PF {g / l:4.2f} "
          f"DD ${dd:5.0f} last12m ${l12:6.0f} worst yr ${yrs.min():6.0f}")


def setup_day_stop(x, k):
    keep, pend, lost = [], [], {}
    for ti, to, nm, u in zip(x.t_in, x.t_out, x["name"], x.usd):
        while pend and pend[0][0] <= ti:
            t, n2, u2 = heapq.heappop(pend)
            if u2 < 0: lost[(n2, t.date())] = lost.get((n2, t.date()), 0) + 1
        ok = lost.get((nm, ti.date()), 0) < k
        keep.append(ok)
        if ok: heapq.heappush(pend, (to, nm, u))
    return x[keep]


def day_stop(x, lim):
    keep, pend, day = [], [], {}
    for ti, to, u in zip(x.t_in, x.t_out, x.usd):
        while pend and pend[0][0] <= ti:
            t, u2 = heapq.heappop(pend); day[t.date()] = day.get(t.date(), 0) + u2
        ok = day.get(ti.date(), 0) > -lim
        keep.append(ok)
        if ok: heapq.heappush(pend, (to, u))
    return x[keep]


def main(path):
    d = pd.read_csv(path, parse_dates=["t_in", "t_out"])
    v = d[d.variant == "v1.8"].sort_values("t_in").reset_index(drop=True); last = v.t_in.max()
    stats(v, last, "v1.8/v2.0 base, 0.30% risk")
    for k in (1, 2, 3): stats(setup_day_stop(v, k), last, f"setup off after {k} losses a day")
    risk = (v.entry - v.stop).abs() * v.lot * 100
    s = v[~((v.lot <= 0.01) & (risk > 50))].copy(); s.loc[s.lot > 0.01, "usd"] *= 0.25 / 0.30
    stats(s, last, "0.25% risk (0.01 lot over $50 skipped)")
    g = day_stop(setup_day_stop(s, 2), 100); stats(g, last, "v2.1: + off after 2, + $100 day stop")
    starts = pd.date_range("2016-02-01", "2026-09-01", freq="MS"); w = []
    for s0 in starts:
        x = g[(g.t_in >= s0) & (g.t_out < s0 + pd.Timedelta(days=90))].sort_values("t_out")
        w.append(((x.usd.cumsum().min() if len(x) else 0), x.usd.sum()))
    w = pd.DataFrame(w, columns=["low", "net"])
    print(f"v2.1, {len(w)} 90-day starts: down 5% at some point {(w.low <= -500).mean():.0%}, 7% {(w.low <= -700).mean():.0%}, "
          f"10% {(w.low <= -1000).mean():.0%}; losing after 90 days {(w.net < 0).mean():.0%}; median 90-day result ${w.net.median():.0f}")


if __name__ == "__main__":
    main(sys.argv[1])
