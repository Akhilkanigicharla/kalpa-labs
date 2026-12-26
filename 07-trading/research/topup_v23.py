"""A576 (24 Dec 2026): Akhil asked for "at least 5 trades a day, at most 10". On a typical day the bot's setups fire
about 3 times, so this tests topping a day up to 5 with trades from the bot's own setups under looser rules, only while
fewer than 5 trades have opened that day (no look-ahead), and never past 10. Each pool is also run with random
direction (same entry minutes, stop sizes and exit times) to show whether its direction carries any edge.

Pools (signals the live bot already sees but turns down today):
  P1 counter-trend Donchian H1/M30: breakouts against the H4 trend that the trend filter drops.
  P2 brain-blocked setups: setup 32 and setups 22/29 when the walk-forward brain says skip.
Base: the v1.8 list (same as research/final_bot.py), fixed $10K, 0.25% risk, list's own exits, $0.20 spread;
"cost2" adds $0.20 more on every trade. Usage (from 07-trading): python3 research/topup_v23.py /tmp/oanda_m1.parquet
Research only. Demo only."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import best_bots_ideas as BB  # noqa: E402
import brain_all as BA  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import new_families as N  # noqa: E402
import quick_exits_v15 as Q  # noqa: E402
import scalp_trend as ST  # noqa: E402
import stack_hours_v17 as SH  # noqa: E402

COLS = ["t_in", "t_out", "side", "entry", "stop", "r", "name", "w", "setup"]


def counter_trend(m, closed) -> pd.DataFrame:
    times, state = ST.h4_state(m); hour = m.index.hour.values; out = []
    for name, tf in (("Donchian H1", "1h"), ("Donchian M30", "30min")):
        sig = N.donchian(m, tf); ok = sig.ei.values < len(m)
        t = m.index.values[np.minimum(sig.ei.values, len(m) - 1)]
        k = np.searchsorted(times, t, "right") - 1; s = np.where(k >= 0, state[np.maximum(k, 0)], 0)
        sig = sig[ok & (s != sig.side.values)].reset_index(drop=True)
        sig = sig[hour[sig.ei.values] <= 23].reset_index(drop=True)
        tr = SH.trades_k(m, closed, sig, 2)
        out.append(tr.assign(name=name + " counter-trend", w=Q.LOWER[name], setup=-3))
    return pd.concat(out, ignore_index=True)


def brain_blocked(m) -> pd.DataFrame:
    f = BA.m5(m); t = BA.trades(); x = BA.features(f, t); good = x.notna().all(axis=1) & (t.t_in >= f.index[600])
    t, x = t[good].reset_index(drop=True), x[good].reset_index(drop=True)
    t = BA.walk_forward(t, BA.design(x, t.setup))
    b = t[(t.setup == 32) | ((t.keep_median != 1) & t.setup.isin([22, 29]))].copy()
    b["name"] = b.name.astype(str) + " brain-blocked"
    return b[b.t_in.dt.year >= Q.FIRST][COLS]


def topup(base: pd.DataFrame, pool: pd.DataFrame | None, floor: int, cap: int) -> pd.DataFrame:
    b = base.assign(fill=False)
    m = pd.concat([b, pool.assign(fill=True)], ignore_index=True) if pool is not None and len(pool) else b
    m = m.sort_values("t_in", kind="stable").reset_index(drop=True); cnt = {}; keep = np.zeros(len(m), bool)
    for j in range(len(m)):
        d = m.t_in.iat[j].date(); n = cnt.get(d, 0)
        if n >= cap or (m.fill.iat[j] and n >= floor):
            continue
        keep[j] = True; cnt[d] = n + 1
    return m[keep].reset_index(drop=True)


def stats(t: pd.DataFrame) -> dict:
    a = LA.account_fixed(t[COLS + ["fill"]].copy()); d = a[a.skip == ""].copy()
    cost2 = d.usd - 20.0 * d.lot; eq = d.usd.cumsum().values; days = pd.bdate_range("2016-01-04", d.t_in.max()).size
    yrs = cost2.groupby(d.t_in.dt.year).sum(); f = d[d.fill.astype(bool)]
    per_day = d.groupby(d.t_in.dt.date).size().reindex(pd.bdate_range("2016-01-04", d.t_in.max()).date, fill_value=0)
    return dict(trades=len(d), per_day=round(len(d) / days, 2), days_under5=round(float((per_day < 5).mean()), 3),
                win=round(float((d.r > 0).mean()), 3), usd=round(float(d.usd.sum())), usd_cost2=round(float(cost2.sum())),
                max_dd=round(float((np.maximum.accumulate(eq) - eq).max())), losing_years=int((yrs < 0).sum()),
                years={int(k): round(float(v)) for k, v in yrs.items()},
                fill_trades=len(f), fill_usd=round(float(f.usd.sum())), fill_usd_cost2=round(float((f.usd - 20.0 * f.lot).sum())),
                fill_win=round(float((f.r > 0).mean()), 3) if len(f) else None,
                fill_losing_years=int(((f.usd - 20.0 * f.lot).groupby(f.t_in.dt.year).sum() < 0).sum()) if len(f) else None)


def main(path):
    m = L.load(path); gs, ge = L.gates(m, events_csv=SH.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); base = t17[t17.name != "EMT M5"][COLS].reset_index(drop=True)
    p1 = counter_trend(m, closed); p1 = p1[p1.t_in.dt.year >= Q.FIRST][COLS]
    p2 = brain_blocked(m)
    print("POOLS", json.dumps({"counter_trend": len(p1), "brain_blocked": len(p2)}), flush=True)
    rows = {"base cap 3 (old demo)": topup(base, None, 0, 3), "base cap 10 (demo now)": topup(base, None, 0, 10),
            "cap 10 + counter-trend top-up to 5": topup(base, p1, 5, 10), "cap 10 + brain-blocked top-up to 5": topup(base, p2, 5, 10),
            "cap 10 + both top-up to 5": topup(base, pd.concat([p1, p2]), 5, 10)}
    for k, t in rows.items():
        print("ROW", k, json.dumps(stats(t)), flush=True)
    kk = BB.Mkt(m, closed)
    for k in ("cap 10 + counter-trend top-up to 5", "cap 10 + brain-blocked top-up to 5"):
        f = rows[k]; f = f[f.fill.astype(bool)].reset_index(drop=True); f["risk"] = (f.entry - f.stop).abs()
        print("NULL", k, json.dumps(BB.null_test(kk, f, runs=30)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
