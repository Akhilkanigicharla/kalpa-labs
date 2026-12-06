"""A433: World Cup Trading Championship methods on gold. Larry Williams' volatility breakout with bailout exit, Andrea
Unger's yesterday's-extreme breakout, Kevin Davey's Monte Carlo on the release trade list.

Rules: research/validation/world-cup-methods-2026-12-07.md section 0 (committed before results, 43f71a4).
Usage (from 07-trading): python3 research/world_cup.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import new_families as N  # noqa: E402

OUT = HERE.parent / "reports" / "world-cup-methods-2026-12-07.json"
RELEASE = HERE / "validation" / "release-v1.0.1-trades.csv"
K, STOP_FRAC, BAIL_DAYS, MC_RUNS = 0.5, 0.5, 5, 10_000


def daily(m: pd.DataFrame) -> pd.DataFrame:
    """One row per server day with trading: first M1 index, last M1 index + 1, open, high, low."""
    day = m.index.normalize(); first = np.flatnonzero(np.r_[True, day[1:] != day[:-1]]); end = np.r_[first[1:], len(m)]
    h, l = np.maximum.reduceat(m.high.values, first), np.minimum.reduceat(m.low.values, first)
    return pd.DataFrame(dict(first=first, end=end, open=m.open.values[first], high=h, low=l), index=day[first])


def first_cross(h, l, a, b, up, dn):
    """First index in [a, b) where high >= up or low <= dn: (index, side); side 0 when none or both in the same minute."""
    hu = np.flatnonzero(h[a:b] >= up); ld = np.flatnonzero(l[a:b] <= dn)
    iu = hu[0] if len(hu) else None; il = ld[0] if len(ld) else None
    if iu is None and il is None:
        return -1, 0
    if il is None or (iu is not None and iu < il):
        return a + iu, 1
    if iu is None or il < iu:
        return a + il, -1
    return -1, 0


def williams(m: pd.DataFrame, k: float = K) -> pd.DataFrame:
    d = daily(m); h, l, o = m.high.values, m.low.values, m.open.values; rows = []
    for j in range(1, len(d)):
        rg = d.high.iat[j - 1] - d.low.iat[j - 1]; op = d.open.iat[j]; a, b = d["first"].iat[j], d.end.iat[j]
        x, side = first_cross(h, l, a, b, op + k * rg, op - k * rg)
        if side == 0 or x + 1 >= b:
            continue
        ei = x + 1; en = o[ei] + N.SPREAD if side > 0 else o[ei]; xi = -1
        for q in range(j + 1, min(j + 1 + BAIL_DAYS, len(d))):              # bailout: first profitable open
            op_q = o[d["first"].iat[q]]
            if (side > 0 and op_q > en) or (side < 0 and op_q + N.SPREAD < en):
                xi = d["first"].iat[q]; break
        if xi < 0:
            q = j + 1 + BAIL_DAYS
            if q >= len(d):
                continue
            xi = d["first"].iat[q]
        rows.append((ei, side, xi, max(STOP_FRAC * rg, N.MIN_RISK)))
    e, s, x, sd = (np.array(c) for c in zip(*rows))
    return N._sig(e, s, x, stop_dist=sd.astype(float))


def unger(m: pd.DataFrame) -> pd.DataFrame:
    d = daily(m); h, l = m.high.values, m.low.values; idx = m.index; rows = []
    for j in range(1, len(d)):
        ph, pl = d.high.iat[j - 1], d.low.iat[j - 1]; a, b = d["first"].iat[j], d.end.iat[j]
        cut = int(np.searchsorted(idx.values, (d.index[j] + pd.Timedelta("23:45:00")).to_datetime64()))
        x, side = first_cross(h, l, a, b, ph + 1e-9, pl - 1e-9)
        if side == 0 or x + 1 >= min(cut, b):
            continue
        rows.append((x + 1, side, min(cut, b - 1), max(STOP_FRAC * (ph - pl), N.MIN_RISK)))
    e, s, x, sd = (np.array(c) for c in zip(*rows))
    return N._sig(e, s, x, stop_dist=sd.astype(float))


def test_strategy(m, closed, sig) -> dict:
    t = N.trades(m, closed, sig, N.SPREAD); s = N.stats(t, (m.index[-1] - m.index[0]).days / 7)
    s["r_stress"] = round(float(N.trades(m, closed, sig, N.STRESS).r.mean()), 3); s["passed"] = N.passes(s); return s, t


def monte_carlo(runs: int = MC_RUNS, seed: int = 7) -> dict:
    """Davey: the release's trade results resampled with replacement onto its own timeline, $10K E8 challenge from Jan 2010, 3 years."""
    import e8_funded as F
    t = pd.read_csv(RELEASE, parse_dates=["t_in", "t_out"]).sort_values("t_in"); t = t[t.t_in >= "2010-01-01"].reset_index(drop=True)
    ti, to, dist, _, _ = F.arrays(t); u, u1 = t.usd_001.values, t.usd_001_one.values; rng = np.random.default_rng(seed); out = {}
    for risk in (0.30, 0.50):
        res = []
        for _ in range(runs):
            k = rng.integers(0, len(t), len(t))
            res.append(F.simulate(ti, to, dist[k], u[k], int(ti[0]), 10_000.0, risk, None, False, 0.04, 1095, 60, True, False, 2.0, u1[k])["outcome"])
        c = pd.Series(res).value_counts(); out[f"{risk:.2f}%"] = {k: round(float(c.get(k, 0)) / runs, 4) for k in ("pass", "fail", "idle", "open")}
    return out


def main(path):
    import live_gates as L
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); res = dict(strategies={})
    for name, sig in (("Williams volatility breakout", williams(m)), ("Unger yesterday's-extreme breakout", unger(m))):
        s, t = test_strategy(m, closed, sig); res["strategies"][name] = s; print(name, s, flush=True)
        t.assign(r=t.r.round(3)).to_csv(HERE / "validation" / f"world-cup-{name.split()[0].lower()}-trades-2009-2026.csv", index=False)
    res["monte_carlo"] = monte_carlo(); print("monte carlo", res["monte_carlo"], flush=True)
    res["step2"] = {k: "not run: failed step 1" for k, v in res["strategies"].items() if not v["passed"]}
    OUT.write_text(json.dumps(res, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
