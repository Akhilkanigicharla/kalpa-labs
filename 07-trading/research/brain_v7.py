"""A414: brain v7: 12h buy + Donchian H4 at full risk, H1 at half and M30 at a quarter (H4 trend, Asia/London), and a new
M15/M5 strategy (pullback entry on the small chart, exit when the H4 trend ends); E8 replay with risk weights.

Rules: research/validation/brain-v7-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/brain_v7.py /tmp/gold_m1_stitched_srv.parquet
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
import e8_account as E  # noqa: E402
import live_gates as L  # noqa: E402
import new_families as N  # noqa: E402
import scalp_trend as S  # noqa: E402
import trend_session as T  # noqa: E402

OUT = HERE.parent / "reports" / "brain-v7-2026-12-05.json"
CSV = HERE / "validation" / "brain-v7-trades-2009-2026.csv"
WEIGHTS = {"12h buy": 1.0, "Donchian H4": 1.0, "Donchian H1 (H4 trend, Asia/London)": 0.5, "Donchian M30 (H4 trend, Asia/London)": 0.25}
X_WEIGHT, X_TFS = 0.25, ("15min", "5min")


def trend_end(times, state) -> np.ndarray:
    """For each H4 bar: index of the first later bar whose state differs (len = never)."""
    n = len(state); out = np.full(n, n); last = n
    for i in range(n - 1, -1, -1):
        if i + 1 < n and state[i + 1] != state[i]:
            last = i + 1
        out[i] = last
    return out


def entry_exit(m, tf, times, state, n=20, k=2.0) -> pd.DataFrame:
    """Small-chart pullback entry with the H4 trend (as A413), stop 2 x ATR(20) of that chart, exit when that H4 trend ends."""
    b = m.resample(tf).agg(N.AGG).dropna(); step = pd.Timedelta(tf); sma = b.close.rolling(n).mean(); sd = b.close.rolling(n).std(ddof=0); pc = b.close.shift(1)
    atr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1).rolling(20).mean().values; end = (b.index + step)
    j = np.searchsorted(times, end.values, "right") - 1; jj = np.maximum(j, 0); st = np.where(j >= 0, state[jj], 0); nxt = trend_end(times, state)[jj]
    stop_at = np.append(N._at(m, times), len(m))[nxt]                     # the minute the H4 bar that ends the trend closes
    parts = []
    for flag, side in (((b.close < sma - k * sd).values & (st == 1), 1), ((b.close > sma + k * sd).values & (st == -1), -1)):
        i = np.flatnonzero(flag & ~np.isnan(atr)); parts.append(N._sig(N._at(m, end[i]), side, stop_at[i], stop_dist=2.0 * atr[i]))
    return pd.concat(parts).sort_values("ei").reset_index(drop=True)


def as_list(t: pd.DataFrame, name: str, w: float) -> pd.DataFrame:
    return pd.DataFrame(dict(strategy=name, w=w, t_in=t.t_in.values, t_out=t.t_out.values, side=np.where(t.side == "buy", 1, -1), entry=t.entry.values, stop=t.stop.values, usd_001=t.usd_001.values, r=t.r.values))


def wsummary(t: pd.DataFrame) -> dict:
    """Risk-weighted: one unit = the risk of a full-size trade."""
    wr = t.r * t.w; eq = wr.cumsum(); yr = wr.groupby(t.t_in.dt.year).sum(); years = int(len(yr))
    return dict(trades=int(len(t)), per_year=round(len(t) / ((t.t_in.max() - t.t_in.min()).days / 365.25), 1), total_r=round(float(wr.sum()), 1), years=years, r_a_year=round(float(wr.sum()) / years, 1),
                worst_drop_r=round(float((eq.cummax() - eq).max()), 1), years_up=int((yr > 0).sum()), r_2026=round(float(wr[t.t_in >= "2026-01-01"].sum()), 1))


def e8w(t: pd.DataFrame, risk: float) -> dict:
    sec = lambda s: s.values.astype("datetime64[s]").astype("int64"); t = t.sort_values("t_in")
    rows = pd.DataFrame([E.replay(sec(t.t_in), sec(t.t_out), (t.entry - t.stop).abs().values, t.usd_001.values, int(s.timestamp()), risk, V.NO_LIMIT, V.IDLE, t.w.values)
                         for s in E.starts(pd.DatetimeIndex(t.t_in), V.FIRST, V.LAST)])
    d = E.tally(rows); d["idle"] = int((rows.outcome == "idle").sum()); return d


def more_money(bench: dict, v7: dict, be: dict, ve: dict) -> bool:
    return bool(v7["r_a_year"] > bench["r_a_year"] and ve["passed"] >= be["passed"])


def main(path):
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); weeks = (m.index[-1] - m.index[0]).days / 7; times, state = S.h4_state(m)
    u = V.universe(m, closed); names = list(WEIGHTS); parts = [as_list(u[u.strategy == 0].assign(side=lambda x: np.where(x.side > 0, "buy", "sell")), names[0], 1.0),
                                                               as_list(u[u.strategy == 1].assign(side=lambda x: np.where(x.side > 0, "buy", "sell")), names[1], 1.0)]
    bench = pd.concat(parts).sort_values("t_in").reset_index(drop=True); res = dict(rules={})
    for name, tf in ((names[2], "1h"), (names[3], "30min")):
        t = N.trades(m, closed, T.in_session(m, S.with_trend(m, N.donchian(m, tf), times, state)), N.SPREAD); parts.append(as_list(t, name, WEIGHTS[name]))
    for tf in X_TFS:
        sig = T.in_session(m, entry_exit(m, tf, times, state)); t = N.trades(m, closed, sig, N.SPREAD); s = N.stats(t, weeks); s["r_stress"] = N.stats(N.trades(m, closed, sig, N.STRESS), weeks)["r"]
        s["pass"] = N.passes(s); s["median_risk_2026"] = round(float((t.entry - t.stop).abs()[t.t_in >= "2026-01-01"].median()), 1); s["median_hours_held"] = round(float((t.t_out - t.t_in).dt.total_seconds().median() / 3600), 1)
        s["best_r"] = round(float(t.r.max()), 1); s["share_of_gain_from_top_5pct"] = round(float(t.r.nlargest(max(1, len(t) // 20)).sum() / max(t.r[t.r > 0].sum(), 1e-9)), 2)
        name = f"X {tf} entry, H4 exit"; res["rules"][name] = s; print(name, s, flush=True)
        if s["pass"]:
            parts.append(as_list(t, name, X_WEIGHT))
    v7 = pd.concat(parts).sort_values("t_in").reset_index(drop=True); res["members"] = {k: [int((v7.strategy == k).sum()), float(v7.w[v7.strategy == k].iloc[0]), round(float(v7.r[v7.strategy == k].mean()), 3)] for k in v7.strategy.unique()}
    res["benchmark"] = wsummary(bench); res["v7"] = wsummary(v7); res["e8"] = {f"{r_:.2f}%": dict(benchmark=e8w(bench, r_), v7=e8w(v7, r_)) for r_ in (0.50, 0.25)}
    res["more_money"] = more_money(res["benchmark"], res["v7"], res["e8"]["0.50%"]["benchmark"], res["e8"]["0.50%"]["v7"])
    print("members", res["members"]); print("benchmark", res["benchmark"]); print("v7", res["v7"])
    for k, v in res["e8"].items():
        print(k, v, flush=True)
    print("more money:", res["more_money"])
    v7.assign(side=np.where(v7.side > 0, "buy", "sell"), r=v7.r.round(3)).to_csv(CSV, index=False); OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
