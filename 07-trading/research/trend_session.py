"""A413: H4 trend + Asia/London entries taken down the timeframes: Donchian breakouts (H1, M30, M15, M5) and
Bollinger pullbacks (M30, M15, M5).

Rules: research/validation/trend-session-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/trend_session.py /tmp/gold_m1_stitched_srv.parquet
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
import scalp_trend as S  # noqa: E402

OUT = HERE.parent / "reports" / "trend-session-2026-12-05.json"
LAST_HOUR = 15                                              # entries 00:00-15:59 server time = Asia + London
T_TFS, P_TFS = ("1h", "30min", "15min", "5min"), ("30min", "15min", "5min")


def in_session(m, sig: pd.DataFrame) -> pd.DataFrame:
    """Signals whose entry minute is in the Asia or London session."""
    ok = sig.ei.values < len(m); hour = m.index.hour.values[np.minimum(sig.ei.values, len(m) - 1)]
    return sig[ok & (hour <= LAST_HOUR)].reset_index(drop=True)


def pullback(m, tf, times, state, n=20, k=2.0, hold=12) -> pd.DataFrame:
    """In an H4 uptrend a close under the lower band is a buy (mirror in a downtrend); target = the 20-bar average, stop mirrored."""
    b = m.resample(tf).agg(N.AGG).dropna(); step = pd.Timedelta(tf); sma = b.close.rolling(n).mean(); sd = b.close.rolling(n).std(ddof=0); end = (b.index + step)
    j = np.searchsorted(times, end.values, "right") - 1; st = np.where(j >= 0, state[np.maximum(j, 0)], 0)
    parts = []
    for flag, side in (((b.close < sma - k * sd).values & (st == 1), 1), ((b.close > sma + k * sd).values & (st == -1), -1)):
        i = np.flatnonzero(flag); parts.append(N._sig(N._at(m, end[i]), side, N._at(m, end[i] + hold * step), tgt_px=sma.values[i]))
    return pd.concat(parts).sort_values("ei").reset_index(drop=True)


def main(path):
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); weeks = (m.index[-1] - m.index[0]).days / 7; times, state = S.h4_state(m)
    res = dict(rules={}); lists = {}
    rules = [(f"T breakout {tf}", lambda tf=tf: S.with_trend(m, N.donchian(m, tf), times, state)) for tf in T_TFS] + [(f"P pullback {tf}", lambda tf=tf: pullback(m, tf, times, state)) for tf in P_TFS]
    for name, make in rules:
        sig = in_session(m, make()); t = N.trades(m, closed, sig, N.SPREAD); s = N.stats(t, weeks); s["r_stress"] = N.stats(N.trades(m, closed, sig, N.STRESS), weeks)["r"]; s["pass"] = N.passes(s)
        s["median_risk_2026"] = round(float((t.entry - t.stop).abs()[t.t_in >= "2026-01-01"].median()), 1) if (t.t_in >= "2026-01-01").any() else None
        res["rules"][name] = s; lists[name] = t; print(name, s, flush=True)
    join = []
    for tf in T_TFS:
        ok = [n for n in (f"T breakout {tf}", f"P pullback {tf}") if n in res["rules"] and res["rules"][n]["pass"]]
        if ok:
            join.append(max(ok, key=lambda n: res["rules"][n]["r"]))
    res["joined"] = join; u = V.universe(m, closed); parts = [u]
    for j, n in enumerate(join):
        t = lists[n]; parts.append(pd.DataFrame(dict(strategy=2 + j, t_in=t.t_in.values, t_out=t.t_out.values, side=np.where(t.side == "buy", 1, -1), entry=t.entry.values, stop=t.stop.values, usd_001=t.usd_001.values, r=t.r.values)))
    big = pd.concat(parts).sort_values("t_in").reset_index(drop=True); res["benchmark"] = V.summary(u); res["enlarged"] = V.summary(big) if join else None
    res["e8"] = {f"{r_:.2f}%": dict(benchmark=V.e8(u, r_), enlarged=V.e8(big, r_) if join else None) for r_ in (0.50, 0.25)}
    res["more_money"] = S.more_money(res["benchmark"], res["enlarged"], res["e8"]["0.50%"]["benchmark"], res["e8"]["0.50%"]["enlarged"]) if join else False
    print("joined", join); print("benchmark", res["benchmark"]); print("enlarged", res["enlarged"])
    for k, v in res["e8"].items():
        print(k, v, flush=True)
    print("more money:", res["more_money"])
    if join:
        names = {0: "fresh_v long 12h", 1: "Donchian H4", **{2 + j: n for j, n in enumerate(join)}}
        big.assign(strategy=big.strategy.map(names), side=np.where(big.side > 0, "buy", "sell"), r=big.r.round(3)).to_csv(HERE / "validation" / "trend-session-enlarged-trades-2009-2026.csv", index=False)
    OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
