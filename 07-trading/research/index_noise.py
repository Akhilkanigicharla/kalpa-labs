"""A377: noise-area intraday momentum on US index CFDs (S&P 500, Nasdaq), market orders at fixed clock times.

Pass rules: research/validation/index-noise-test-2026-12-05.md section 0 (committed before results).
`day_trades()` is the single rule set (market orders at fixed clock times, filled at the next minute's open), so a
live trade could be compared with this file bar for bar. Result: all 3 trials failed, so no EA was built.
Usage (from 07-trading): python3 research/index_noise.py /dir/with/spxusd/ticks.parquet [--noedge]
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))

N_MIN = 390                                     # 09:30 .. 15:59 New York
LOOKBACK = 14
SPLIT = pd.Timestamp("2018-01-01")
N_TRIALS = 148
COSTS = {"spxusd": (0.5, 2e-4), "nsxusd": (1.5, 2e-4)}      # round trip: max(points, fraction of price)


def load(folder: str, sym: str) -> pd.DataFrame:
    d = pd.read_parquet(Path(folder) / sym / "ticks.parquet", columns=["ts", "open", "close"])
    d.index = pd.DatetimeIndex(d.pop("ts")).tz_localize(None) - pd.Timedelta("5h")     # New York wall clock (see the md)
    return d[~d.index.duplicated()].sort_index()


def session_matrices(d: pd.DataFrame):
    """(days, O, C): one row per session, one column per minute 09:30..15:59; gaps filled from the last close."""
    m = (d.index.hour * 60 + d.index.minute) - 570
    s = d[(m >= 0) & (m < N_MIN) & (d.index.dayofweek < 5)]
    mm = ((s.index.hour * 60 + s.index.minute) - 570).values
    day = s.index.normalize()
    days = pd.DatetimeIndex(sorted(set(day)))
    di = days.get_indexer(day)
    O = np.full((len(days), N_MIN), np.nan); C = np.full((len(days), N_MIN), np.nan)
    O[di, mm] = s.open.values; C[di, mm] = s.close.values
    ok = (np.isfinite(C).sum(axis=1) >= 300) & np.isfinite(O[:, 0])
    days, O, C = days[ok], O[ok], C[ok]
    Cf = pd.DataFrame(C).ffill(axis=1).values
    prev = np.c_[O[:, 0], Cf[:, :-1]]
    O = np.where(np.isfinite(O), O, prev)
    return days, O, Cf


def checks(step: int):
    return list(range(step - 1, 360, step))      # close of the bar that ends at 10:00, 10:30 .. 15:30 for step 30


def day_trades(o, c, up, lo, chk, cost_pts, cost_frac):
    """One session. Returns a list of (side, entry_minute, entry, exit_minute, exit, net return on notional)."""
    out = []; pos = 0; entry = 0.0; em = 0
    for m in chk:
        px = c[m]; want = pos
        if pos == 0:
            want = 1 if px > up[m] else -1 if px < lo[m] else 0
        elif pos > 0 and px < up[m]:
            want = -1 if px < lo[m] else 0
        elif pos < 0 and px > lo[m]:
            want = 1 if px > up[m] else 0
        if want != pos:
            fill = o[m + 1]
            if pos != 0:
                out.append((pos, em, entry, m + 1, fill, pos * (fill / entry - 1) - max(cost_pts, cost_frac * entry) / entry))
            if want != 0:
                entry = fill; em = m + 1
            pos = want
    if pos != 0:
        fill = c[N_MIN - 1]
        out.append((pos, em, entry, N_MIN - 1, fill, pos * (fill / entry - 1) - max(cost_pts, cost_frac * entry) / entry))
    return out


def run(days, O, C, sym: str, step: int = 30, cost_mult: float = 1.0) -> pd.DataFrame:
    cp, cf = COSTS[sym]; cp *= cost_mult; cf *= cost_mult
    move = np.abs(C / O[:, [0]] - 1)
    chk = checks(step); rows = []
    for d in range(LOOKBACK, len(days)):
        sig = move[d - LOOKBACK:d].mean(axis=0)
        ref_hi = max(O[d, 0], C[d - 1, -1]); ref_lo = min(O[d, 0], C[d - 1, -1])
        for side, em, en, xm, ex, r in day_trades(O[d], C[d], ref_hi * (1 + sig), ref_lo * (1 - sig), chk, cp, cf):
            rows.append((days[d], side, em, en, xm, ex, r))
    return pd.DataFrame(rows, columns=["day", "side", "entry_min", "entry", "exit_min", "exit", "r"])


def daily(t: pd.DataFrame, days) -> pd.Series:
    return t.groupby("day").r.sum().reindex(days[LOOKBACK:], fill_value=0.0)


def sharpe(d) -> float:
    return float(d.mean() / d.std() * np.sqrt(252)) if d.std() > 0 else 0.0


def stats(t, d, d2) -> dict:
    eq = d.cumsum(); dd = float((eq - eq.cummax()).min())
    yr = d.groupby(d.index.year).sum()
    return dict(trades=int(len(t)), days_traded_pct=round(float((d != 0).mean() * 100), 1), win_pct=round(float((t.r > 0).mean() * 100), 1),
                avg_trade_bp=round(float(t.r.mean() * 1e4), 2), sharpe=round(sharpe(d), 2),
                sharpe_2010_2017=round(sharpe(d[d.index < SPLIT]), 2), sharpe_2018_2025=round(sharpe(d[d.index >= SPLIT]), 2),
                sharpe_2x_cost=round(sharpe(d2), 2), avg_year_pct=round(float(d.mean() * 252 * 100), 2),
                worst_drawdown_pct=round(dd * 100, 2), worst_day_pct=round(float(d.min() * 100), 2),
                years_positive=f"{int((yr > 0).sum())}/{len(yr)}", by_year_pct={int(k): round(float(v) * 100, 1) for k, v in yr.items()})


def no_edge(d: pd.DataFrame, sym: str, seeds=(0, 1, 2)):
    lr = np.diff(np.log(d.close.values)); out = []
    for s in seeds:
        rng = np.random.default_rng(s)
        p = np.exp(np.log(d.close.values[0]) + np.r_[0.0, np.cumsum(lr * rng.choice([-1.0, 1.0], size=len(lr)))])
        x = pd.DataFrame({"open": np.r_[p[0], p[:-1]], "close": p}, index=d.index)
        days, O, C = session_matrices(x)
        t = run(days, O, C, sym, cost_mult=0.0)
        out.append(round(sharpe(daily(t, days)), 2))
    return out


def main(folder: str, *flags) -> int:
    from winner_anatomy import dsr
    res = {"no_edge_sharpe": {}, "trials": {}, "info": {}}
    data = {s: load(folder, s) for s in COSTS}
    for s, d in data.items():
        res["no_edge_sharpe"][s] = no_edge(d, s)
    ne = float(np.mean([v for x in res["no_edge_sharpe"].values() for v in x]))
    res["no_edge_ok"] = bool(-0.4 <= ne <= 0.4)
    print("no-edge daily Sharpe (zero cost):", res["no_edge_sharpe"], "ok" if res["no_edge_ok"] else "FAIL", flush=True)
    if "--noedge" in flags:
        return 0
    D, D2, T = {}, {}, {}
    for s, d in data.items():
        days, O, C = session_matrices(d)
        t = run(days, O, C, s); t2 = run(days, O, C, s, cost_mult=2.0)
        D[s], D2[s], T[s] = daily(t, days), daily(t2, days), t
        name = "N-SPX" if s == "spxusd" else "N-NAS"
        res["trials"][name] = stats(t, D[s], D2[s])
        for step in (15, 60):
            ti = run(days, O, C, s, step=step)
            res["info"][f"{name} {step}-min checks"] = {k: v for k, v in stats(ti, daily(ti, days), daily(run(days, O, C, s, step=step, cost_mult=2.0), days)).items() if k != "by_year_pct"}
        for side, lab in ((1, "long only"), (-1, "short only")):
            ts = t[t.side == side]
            res["info"][f"{name} {lab}"] = dict(trades=len(ts), avg_trade_bp=round(float(ts.r.mean() * 1e4), 2), sharpe=round(sharpe(daily(ts, days)), 2))
        res["info"][f"{name} zero cost"] = dict(avg_trade_bp=round(float(run(days, O, C, s, cost_mult=0.0).r.mean() * 1e4), 2))
    j = pd.concat(D, axis=1).fillna(0.0); j2 = pd.concat(D2, axis=1).fillna(0.0)
    both, both2 = 0.5 * j.sum(axis=1), 0.5 * j2.sum(axis=1)
    tb = pd.concat(T.values())
    res["trials"]["N-BOTH"] = stats(tb.assign(r=tb.r * 0.5), both, both2)
    res["corr_spx_nas_daily"] = round(float(j.corr().iloc[0, 1]), 2)
    series = {"N-SPX": D["spxusd"], "N-NAS": D["nsxusd"], "N-BOTH": both}
    var_sr = max(float(np.var([x.mean() / x.std() for x in series.values()])), 1e-4)
    for k, x in series.items():
        o = res["trials"][k]
        o["deflated_sharpe_prob"] = dsr(x.values, N_TRIALS, var_sr)["dsr"]
        yp, yn = (int(v) for v in o["years_positive"].split("/"))
        o["pass"] = bool(res["no_edge_ok"] and o["trades"] >= 300 and o["sharpe_2010_2017"] >= 0.8 and o["sharpe_2018_2025"] >= 0.8
                         and o["sharpe_2x_cost"] > 0 and o["deflated_sharpe_prob"] >= 0.95 and yp >= 10)
        lev = min(1.25 / abs(o["worst_day_pct"]), 4.0 / abs(o["worst_drawdown_pct"]))
        o["e8"] = dict(size_x_account=round(lev, 2), avg_year_pct=round(o["avg_year_pct"] * lev, 2),
                       worst_drawdown_pct=round(o["worst_drawdown_pct"] * lev, 2), worst_day_pct=round(o["worst_day_pct"] * lev, 2))
        print(k, {a: b for a, b in o.items() if a != "by_year_pct"}, flush=True)
        print("   by year %:", o["by_year_pct"], flush=True)
    for k, v in res["info"].items():
        print("info", k, v, flush=True)
    (HERE.parent / "reports" / "index-noise-2026-12-05.json").write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
