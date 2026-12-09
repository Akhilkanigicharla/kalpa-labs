"""Akhil 9 Dec 13:23 "enhance the whole brain with all the things I given": money test of the v1.1 candidates on the five
firms, $10K at 0.30%, starts 2012-2023 (ML test years). Research only, not investment advice.
Usage (from 07-trading): python3 research/final_brain_v11.py"""
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import all_tf_firms as A  # noqa: E402
import integrated_brain as I  # noqa: E402
import prop_firms as P  # noqa: E402
import volume_profile_money as VM  # noqa: E402

V = A.V
OUT = HERE.parent / "reports" / "final-brain-v11-2026-12-09.json"


def load(name, f):
    t = pd.read_csv(V / f, parse_dates=["t_in", "t_out"]); return t.assign(strategy=name, w=1.0, usd_001_one=t.usd_001)


def main():
    base = P.brains()["v1.0.1 + Williams"]; cols = base.columns
    a = pd.read_csv(V / "all-timeframes-brain-trades-2009-2026.csv", parse_dates=["t_in", "t_out"]); a["usd_001_one"] = a.usd_001
    every = I.attach(pd.concat([base, a[a.strategy.isin(A.LOWER)][cols]]), I.scores()); gated = I.gate(every, "lower")
    vp = VM.vp_trades()[cols]; emt = load("EMT 5m", "exhaustion-mean-trades-2009-2026.csv")[cols]
    ob = load("OB strong H1", "ob-strength-strong-trades-2009-2026.csv")[cols]
    fails = [load(n, f)[cols] for n, f in (("VWAP fade", "vwap-wave-twap-trades-2009-2026.csv"), ("VWAP break fail", "vwap-breakout-fail-trades-2009-2026.csv"),
                                           ("IB fade", "initial-balance-madonna-trades-2009-2026.csv"), ("IB breakout", "initial-balance-breakout-trades-2009-2026.csv"),
                                           ("Candle group", "candle-group-trades-2009-2026.csv"), ("3 candle", "three-candle-trades-2009-2026.csv"))]
    A.LOWER = list(set(A.LOWER) | {"EMT 5m"})

    def build(extra_low=(), extra=()):
        low = A.one_at_a_time(pd.concat([gated[cols], *extra_low]).sort_values("t_in").reset_index(drop=True))
        return pd.concat([low[cols], *extra]).sort_values("t_in").reset_index(drop=True)
    V_ = {"now (brain + ML gate + volume profile)": build(extra=[vp]),
          "v1.1 = now + EMT (Akhil's pick)": build([emt], [vp]),
          "v1.1 + strong order blocks": build([emt], [vp, ob]),
          "everything incl. the failed reels": build([emt], [vp, ob, *fails])}
    res = []
    for fn, f in P.FIRMS.items():
        for vn, t in V_.items():
            x = P.tally(I.run(t, f)); res.append(dict(firm=fn, variant=vn, **x)); print(fn, "|", vn, x["mean_paid"], x["lost"], flush=True)
    OUT.write_text(json.dumps(res, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main())
