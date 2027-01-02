"""A666: the half-hour part rests unless it ranks at 0.51 or more AND its picks made money after costs over the 92 days before. Simulated, from the saved answers of A660 (run 53153117915). Rule written first: rest-and-bank-2027-01-02.md, part 4.
Usage: rest_rule.py OLD_PREDS FX PRICE EXT MACRO. Research only: no server, no orders."""
import sys

import high_win as H
import high_win_more as M5
import numpy as np
import pandas as pd
import self_update as S

DAY = S.DAY


def main(preds, fx, price, ext, macro):
    m, tp, t, n, Z, _ = M5.ready(fx, price, ext, macro, False); net, tin, end = Z.net.values, S.ns(np.r_[t, t]), S.ns(Z.end.values); win = net > 0; V = S.old(preds, n); u, w = M5.picks(V[:, 0], V[:, 1], t, n)
    months = S.ns(pd.date_range("2011-01-01", "2027-01-01", freq="MS").values); at = np.maximum(np.searchsorted(months, tin, "right") - 1, 0); rk = S.monthly(V[:, 0], win, tin, end, months, 92)
    made = np.array([net[j].mean() if len(j := u[(end[u] < a - 10 * DAY) & (tin[u] >= a - 92 * DAY)]) else np.nan for a in months]); seen = np.isfinite(rk); low = ~(rk >= .51); both = low | ~(made > 0); yr = pd.DatetimeIndex(months).year
    print("RESTS, months of each year: by ranking alone; by both", {int(y): [int(low[(yr == y) & seen].sum()), int(both[(yr == y) & seen].sum())] for y in range(2013, 2027)}, flush=True)
    for name, k in (("0 never rests", np.zeros(len(u), bool)), ("9 rests under 0.51", (low & seen)[at[u]]), ("10 rests under 0.51 or when its picks made nothing", (both & seen)[at[u]])):
        q = Z.iloc[u[~k]].reset_index(drop=True); print(f"REST | {name} | orders, real wins, tiny wins, losers, above zero, real, dollars, worst drop, t, a day", H.show(H.judge(q, w[~k])), flush=True)
    g = np.random.default_rng(666); err = []
    for a in months[(yr >= 2013) & (months < S.ns(np.array(["2026-12-01"], "datetime64[ns]"))[0])][::3]:
        k = np.flatnonzero((end < a - 10 * DAY) & (tin >= a - 92 * DAY) & np.isfinite(V[:, 0])); wk = ((a - tin[k]) // (7 * DAY)).astype(int); parts = [k[wk == x] for x in np.unique(wk)]
        err.append(np.std([S.rank(V[z, 0], win[z]) for _ in range(100) if len(z := np.concatenate([parts[i] for i in g.integers(0, len(parts), len(parts))]))]))
    print("HOW SURE: the usual error of a 13-week ranking, weeks drawn again", round(float(np.mean(err)), 4), "smallest and largest", round(min(err), 4), round(max(err), 4), flush=True)


if __name__ == "__main__": main(*sys.argv[1:])
