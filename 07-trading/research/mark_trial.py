"""A667: is the weekend mark right more often than a coin? The mark keeps the old half-hour brain when 95% of the redrawn weeks of the last quarter say the renewed brain's picks did worse. Trial on old quarter ends, from saved answers (A653 quarterly, A660 monthly). Rule written first: weekend-relearn-2027-01-02.md, "Trial of the mark".
Usage: mark_trial.py QUARTERLY_PREDS MONTHLY_PREDS FX PRICE EXT MACRO. Simulated, research only: no server, no orders."""
import sys
from pathlib import Path

import high_win_more as M5
import numpy as np
import pandas as pd
import self_update as S


def worse(new, old, draws=10000):
    """The bot's own test (weekend.py, clearly_worse), and the share of draws in which the new one does worse."""
    a, b = (np.array([[len(w), float(np.sum(w))] for w in z]) for z in (new, old))
    if a[:, 0].sum() == 0: return True, 1.0
    if b[:, 0].sum() == 0: return False, 0.0
    i = np.random.default_rng(666).integers(0, len(a), (draws, len(a))); A, B = a[i].sum(1), b[i].sum(1); ok = (A[:, 0] > 0) & (B[:, 0] > 0); p = float((A[ok, 1] / A[ok, 0] < B[ok, 1] / B[ok, 0]).mean()); return p >= .95, p


def main(quarterly, monthly, fx, price, ext, macro):
    m, tp, t, n, Z, _ = M5.ready(fx, price, ext, macro, False); net, tin = Z.net.values, S.ns(np.r_[t, t]); V = {"stands": S.old(quarterly, n), "renewed": np.full((2 * n, 2), np.nan)}
    for f in sorted(Path(monthly).rglob("*.npz")): z = np.load(f); V["renewed"][z["k"]] = z["1"]
    P = {k: np.sort(M5.picks(v[:, 0], v[:, 1], t, n)[0]) for k, v in V.items()}; Q = S.ns(pd.date_range("2012-10-01", "2025-01-01", freq="QS").values); week = np.timedelta64(7, "D"); rows = []
    part = lambda k, a, b: P[k][(tin[P[k]] >= a) & (tin[P[k]] < b)]  # noqa: E731
    for a, b in zip(Q[:-1], Q[1:]):
        fired, p = worse(*[[net[part(k, a + w * week, min(a + (w + 1) * week, b))] for w in range(14)] for k in ("renewed", "stands")]); g = [net[part(k, a, b)] for k in ("renewed", "stands")]; d = float(g[0].mean() - g[1].mean()) if min(map(len, g)) else np.nan; rows.append((b, fired, p, d))
    T = pd.DataFrame(rows, columns=["end", "fired", "share", "diff"]); T["next"] = T["diff"].shift(-1); T["old_mark"] = T["diff"] < -.03; T = T.iloc[:-1]
    for name, k in (("2013 to 2021", T.end.between("2013-01-01", "2021-10-01")), ("2022 to 2024, looked at once", T.end.between("2021-12-31", "2024-10-01"))):
        q = T[k].dropna(); say = lambda c: f"{int(c.sum())} times, right {int((q.next[c] < 0).sum())}"  # noqa: E731
        print(f"MARK | {name} | quarter ends {len(q)} | 95% of the weeks: {say(q.fired)} | the old 0.03R: {say(q.old_mark)} | any worse at all: {say(q['diff'] < 0)} | the renewed one was worse in the next quarter {int((q.next < 0).sum())} of {len(q)} | last quarter against the next, rank link {q['diff'].corr(q.next, method='spearman'):.2f}", flush=True)
    print(T.round(4).to_string(index=False), flush=True)


if __name__ == "__main__": main(*sys.argv[1:])
