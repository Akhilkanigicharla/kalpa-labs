"""A406: the trend breakout taken down the timeframes (H1, M30, M15, M5), plain and with the H4 trend, against the v3 benchmark.

Rules: research/validation/scalp-trend-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/scalp_trend.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import brain_v3 as V  # noqa: E402
import live_gates as L  # noqa: E402
import new_families as N  # noqa: E402

OUT = HERE.parent / "reports" / "scalp-trend-2026-12-05.json"
TFS = ("1h", "30min", "15min", "5min")
E8_RISKS = (0.50, 0.25)


def h4_state(m, n_in=20, n_out=10):
    """(times, state): state +1 / -1 from the close of an H4 breakout bar until the close of its exit bar, else 0."""
    b = m.resample("4h").agg(N.AGG).dropna(); c = b.close.values
    up = c > b.high.rolling(n_in).max().shift(1).values; dn = c < b.low.rolling(n_in).min().shift(1).values
    xl = c < b.low.rolling(n_out).min().shift(1).values; xs = c > b.high.rolling(n_out).max().shift(1).values
    st = np.zeros(len(b), np.int64); s = 0
    for i in range(len(b)):
        if s == 1 and xl[i]:
            s = 0
        elif s == -1 and xs[i]:
            s = 0
        if s == 0:
            s = 1 if up[i] else (-1 if dn[i] else 0)
        st[i] = s
    return (b.index + pd.Timedelta("4h")).values, st


def with_trend(m, sig: pd.DataFrame, times, state) -> pd.DataFrame:
    """Signals whose side equals the H4 state known at the entry minute."""
    ok = sig.ei.values < len(m); t = m.index.values[np.minimum(sig.ei.values, len(m) - 1)]
    k = np.searchsorted(times, t, "right") - 1; s = np.where(k >= 0, state[np.maximum(k, 0)], 0)
    return sig[ok & (s == sig.side.values)].reset_index(drop=True)


def more_money(bench: dict, big: dict, bench_e8: dict, big_e8: dict) -> bool:
    return bool(big["total_r"] / big["years"] > bench["total_r"] / bench["years"] and big_e8["passed"] >= bench_e8["passed"])


def main(path):
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); weeks = (m.index[-1] - m.index[0]).days / 7
    times, state = h4_state(m); res = dict(rules={}); lists = {}
    for tf in TFS:
        base = N.donchian(m, tf)
        for name, sig in ((f"{tf} plain", base), (f"{tf} with H4 trend", with_trend(m, base, times, state))):
            t = N.trades(m, closed, sig, N.SPREAD); s = N.stats(t, weeks); s["r_stress"] = N.stats(N.trades(m, closed, sig, N.STRESS), weeks)["r"]
            s["pass"] = N.passes(s); s["median_risk_2026"] = round(float((t.entry - t.stop).abs()[t.t_in >= "2026-01-01"].median()), 1)
            res["rules"][name] = s; lists[name] = t; print(name, s, flush=True)
    join = []
    for tf in TFS:
        ok = [n for n in (f"{tf} plain", f"{tf} with H4 trend") if res["rules"][n]["pass"]]
        if ok:
            join.append(max(ok, key=lambda n: res["rules"][n]["r"]))
    res["joined"] = join; u = V.universe(m, closed); parts = [u]
    for j, n in enumerate(join):
        t = lists[n]; parts.append(pd.DataFrame(dict(strategy=2 + j, t_in=t.t_in.values, t_out=t.t_out.values, side=np.where(t.side == "buy", 1, -1), entry=t.entry.values,
                                                     stop=t.stop.values, usd_001=t.usd_001.values, r=t.r.values)))
    big = pd.concat(parts).sort_values("t_in").reset_index(drop=True)
    res["benchmark"] = V.summary(u); res["enlarged"] = V.summary(big) if join else None
    res["e8"] = {f"{r_:.2f}%": dict(benchmark=V.e8(u, r_), enlarged=V.e8(big, r_) if join else None) for r_ in E8_RISKS}
    res["more_money"] = more_money(res["benchmark"], res["enlarged"], res["e8"]["0.50%"]["benchmark"], res["e8"]["0.50%"]["enlarged"]) if join else False
    print("joined", join); print("benchmark", res["benchmark"]); print("enlarged", res["enlarged"])
    for k, v in res["e8"].items():
        print(k, v, flush=True)
    print("more money:", res["more_money"])
    if join:
        names = {0: "fresh_v long 12h", 1: "Donchian H4", **{2 + j: "Donchian " + n for j, n in enumerate(join)}}
        big.assign(strategy=big.strategy.map(names), side=np.where(big.side > 0, "buy", "sell"), r=big.r.round(3)).to_csv(HERE / "validation" / "scalp-trend-enlarged-trades-2009-2026.csv", index=False)
    OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
