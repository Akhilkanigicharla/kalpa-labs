"""A494 step 2: the bull flag (trial 625, the only one of the 14 patterns that passed A401) added to the v1.2 brain (A442 I1 gate + volume profile + EMT +
strong order blocks) on the five firms, $10K at 0.30%, starts 2012-2023. Pass: mean paid higher, no more lost accounts.
Usage (from 07-trading): python3 research/fourteen_patterns_money.py. Research only, not investment advice."""
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import all_tf_firms as A  # noqa: E402
import final_brain_v11 as F  # noqa: E402
import integrated_brain as I  # noqa: E402
import prop_firms as P  # noqa: E402
import volume_profile_money as VM  # noqa: E402

OUT = HERE.parent / "reports" / "fourteen-patterns-money-2026-12-18.json"


def main():
    base = P.brains()["v1.0.1 + Williams"]; cols = base.columns
    a = pd.read_csv(A.V / "all-timeframes-brain-trades-2009-2026.csv", parse_dates=["t_in", "t_out"]); a["usd_001_one"] = a.usd_001
    gated = I.gate(I.attach(pd.concat([base, a[a.strategy.isin(A.LOWER)][cols]]), I.scores()), "lower")
    vp = VM.vp_trades()[cols]; emt = F.load("EMT 5m", "exhaustion-mean-trades-2009-2026.csv")[cols]
    ob = F.load("OB strong H1", "ob-strength-strong-trades-2009-2026.csv")[cols]; fr = F.load("Bull flag H1", "fourteen-patterns-625-trades-2009-2026.csv")[cols]
    A.LOWER = list(set(A.LOWER) | {"EMT 5m"})
    low = A.one_at_a_time(pd.concat([gated[cols], emt]).sort_values("t_in").reset_index(drop=True))
    v12 = pd.concat([low[cols], vp, ob]).sort_values("t_in").reset_index(drop=True)
    plus = pd.concat([v12, fr]).sort_values("t_in").reset_index(drop=True)
    res = []
    for fn, f in P.FIRMS.items():
        x0, x1 = P.tally(I.run(v12, f)), P.tally(I.run(plus, f)); ok = x1["lost"] <= x0["lost"] and x1["mean_paid"] > x0["mean_paid"]
        res.append(dict(firm=fn, v12=x0, v12_plus_bull_flag=x1, passed=bool(ok))); print(fn, x0["mean_paid"], x0["lost"], "->", x1["mean_paid"], x1["lost"], ok, flush=True)
    OUT.write_text(json.dumps(res, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main())
