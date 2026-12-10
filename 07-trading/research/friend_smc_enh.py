"""A468 section 3: the friend's EA enhanced to our brain's rules (trials 612-614) and money-tested inside v1.2.
Rules: research/validation/friend-smc-2026-12-10.md section 3 (committed before results).
Usage (from 07-trading): python3 research/friend_smc_enh.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import all_tf_firms as A  # noqa: E402
import final_brain_v11 as F  # noqa: E402
import friend_smc as FS  # noqa: E402
import integrated_brain as I  # noqa: E402
import new_families as N  # noqa: E402
import prop_firms as P  # noqa: E402
import scalp_trend as ST  # noqa: E402
import volume_profile_money as VM  # noqa: E402

OUT = HERE.parent / "reports" / "friend-smc-enh-2026-12-10.json"
NAME = "Friend SMC M15"


def variants(m, closed):
    sig = FS.signals(m); idx = m.index.values; N.MIN_RISK = 0.05
    ei = sig.ei.values.astype(np.int64)
    x24 = np.minimum(np.searchsorted(idx, idx[ei] + np.timedelta64(24, "h")) - 1, len(idx) - 1)
    s1 = sig.assign(xi=x24); s1 = s1[s1.xi > s1.ei]
    ht, hs = ST.h4_state(m); k = np.searchsorted(ht, idx[s1.ei.values.astype(np.int64)], "right") - 1
    st = np.where(k >= 0, hs[np.maximum(k, 0)], 0); s2 = s1[st == s1.side.values]
    out = {}
    for name, s, w in (("F1 24h exit, lower-TF member", s1, 1.0), ("F2 F1 + H4 trend", s2, 1.0), ("F3 F2 at half size", s2, 0.5)):
        t = FS.cap_per_day(N.trades(m, closed, s, N.SPREAD)); out[name] = t.assign(strategy=NAME, w=w, usd_001_one=t.usd_001)
    return out


def main(path):
    import live_gates as L
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); V = variants(m, closed)
    base = P.brains()["v1.0.1 + Williams"]; cols = base.columns
    a = pd.read_csv(A.V / "all-timeframes-brain-trades-2009-2026.csv", parse_dates=["t_in", "t_out"]); a["usd_001_one"] = a.usd_001
    gated = I.gate(I.attach(pd.concat([base, a[a.strategy.isin(A.LOWER)][cols]]), I.scores()), "lower")
    vp = VM.vp_trades()[cols]; emt = F.load("EMT 5m", "exhaustion-mean-trades-2009-2026.csv")[cols]; ob = F.load("OB strong H1", "ob-strength-strong-trades-2009-2026.csv")[cols]
    A.LOWER = list(set(A.LOWER) | {"EMT 5m", NAME})

    def brain(extra=None):
        parts = [gated[cols], emt] + ([extra[cols]] if extra is not None else [])
        low = A.one_at_a_time(pd.concat(parts).sort_values("t_in").reset_index(drop=True))
        return pd.concat([low[cols], vp, ob]).sort_values("t_in").reset_index(drop=True)
    res = dict(alone={k: dict(trades=int(len(t)), win=round(float((t.r > 0).mean()), 3), r=round(float(t.r.mean()), 3),
                              r_recent=round(float(t[t.t_in >= N.RECENT].r.mean()), 3)) for k, t in V.items()}, grid=[])
    print(res["alone"], flush=True); v12 = brain()
    for fn, f in P.FIRMS.items():
        x0 = P.tally(I.run(v12, f))
        for vn, t in V.items():
            x1 = P.tally(I.run(brain(t), f)); ok = x1["lost"] <= x0["lost"] and x1["mean_paid"] > x0["mean_paid"]
            res["grid"].append(dict(firm=fn, variant=vn, v12_paid=x0["mean_paid"], v12_lost=x0["lost"], paid=x1["mean_paid"], lost=x1["lost"], passed=bool(ok)))
            print(fn, "|", vn, x0["mean_paid"], x0["lost"], "->", x1["mean_paid"], x1["lost"], ok, flush=True)
    for vn, t in V.items():
        t.assign(r=t.r.round(3)).to_csv(A.V / f"friend-smc-{vn[:2].lower()}-trades-2009-2026.csv", index=False)
    OUT.write_text(json.dumps(res, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
