"""A661: lot brains side by side on the formula's real entries: how often would the bot pick another lot, and do the picks fit what came after? The trades were in the lessons of all of them, so this shows how far they differ, not which one is better.
Usage: brain_pair.py M1_VOL.parquet FX_DIR OUTSIDE.csv MACRO.csv NAME=FILE ... (the first is the one on the demo). Simulated. Research only."""
import sys

import numpy as np
import pandas as pd

import brain_file as BF
import weekend as W


def main(price, fx, ext, macro, *files):
    rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index(); A, B, C = W.A, W.B, W.C; m = B.prices(price); tp = A.Test(m, rd(ext), rd(macro).ry); A.DAYS = tp.g.days; h1 = C.hourly(m); q = tp.book([tp.play(tp.F[n], name=n) for n in A.CORE])  # noqa: E731
    X = C.inputs(m, h1, q.t_in, q.side.values, q.risk_px.values, A.ctx_for(q, fx, macro)); k = np.flatnonzero(pd.DatetimeIndex(q.t_in) >= "2025-01-01"); net = q.net.values[k]; S, T = {}, {}
    import re
    cut = [float(re.search(rf"FB_CUT{i}\b\s*=?\s*([-+.\de]+)", "".join(p.read_text() for p in sorted((W.EA / "kalpa_gold4").glob("*.mqh"))))[1]) for i in (1, 2)]      # the bot's own two limits
    for f in files: n, p = f.split("=", 1); S[n] = BF.score(BF.read(p), X.values.astype(float)[k])[:, 0]; T[n] = np.where(S[n] < cut[0], .5, np.where(S[n] < cut[1], 1.0, 1.5))
    a = files[0].split("=", 1)[0]
    for n in S: W.say("PAIR", dict(brain=n, trades=len(k), losers=int((net <= 0).sum()), same_order_as_the_demo=round(float(pd.Series(S[n]).corr(pd.Series(S[a]), method="spearman")), 3), same_size=round(float((T[n] == T[a]).mean()), 3), two_steps_apart=int((np.abs(T[n] - T[a]) == 1).sum()), share_half_one_oneandhalf=[round(float((T[n] == x).mean()), 2) for x in (.5, 1, 1.5)], result_in_risk_at_these_sizes=round(float((T[n] * net).sum() / T[n].mean()), 1), at_one_size=round(float(net.sum()), 1)))


if __name__ == "__main__": main(*sys.argv[1:])
