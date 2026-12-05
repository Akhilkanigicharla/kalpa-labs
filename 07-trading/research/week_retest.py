"""A390: last week re-tested with the debugged bot's settings: every 12-hour setup and what happened to it.

Usage (from 07-trading): python3 research/week_retest.py /tmp/gold_m1_stitched_srv.parquet [from] [to]
Settings = presets Demo_Rebuild_10K(.set / _win54.set) after A389: fresh_v long 12h, 0.01 lot, stops up to $120,
orders cancelled on every gate, live gate rules, $0.20 spread, no commission. Research only, not investment advice."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import live_gates as L  # noqa: E402

CSV = HERE / "validation" / "week-retest-debugged-bot-2026-11-23_to_12-04.csv"
MAX_STOP, TF, IST = 120.0, "12h", pd.Timedelta("3h30min")          # server (UTC+2 in winter) to IST


def trace(m, gs, ge, rr, start, end) -> pd.DataFrame:
    """Every setup between start and end with its outcome, following live_gates._sim step by step."""
    import ea_order as EO, scalp14 as S
    d = EO.oriented(m.resample(TF).agg(S.AGG).dropna(), "long"); zk, top, stop = EO.zones(d, "fresh_v")
    step = int(pd.Timedelta(TF).total_seconds()); wait, hold = EO.PARAMS[TF]
    t = L.run(m, gs, ge, "fresh_v", "long", TF, rr=rr, max_stop=MAX_STOP, spread=L.SPREAD, cost=0.0)
    taken = {pd.Timestamp(z): r for z, r in zip(t.zone_bar, t.itertuples())}
    mt = L._sec(m.index); rows = []; busy_until = pd.Timestamp.min
    for k, lv, st in zip(zk, top, stop):
        bar = d.index[k]; placed_at = bar + pd.Timedelta(TF)
        if not (start <= placed_at < end):
            if bar in taken:
                busy_until = max(busy_until, taken[bar].t_out)
            continue
        row = dict(setting=f"{rr:g}R", setup_bar_server=bar, order_time_server=placed_at, order_time_ist=placed_at + IST, entry=round(lv, 2), stop=round(st, 2),
                   target=round(lv + rr * (lv - st), 2), stop_usd=round(lv - st, 2))
        if bar in taken:
            r = taken[bar]; last = r.t_out == m.index[-1]
            why = "open at data end" if last else ("stop" if r.exit <= r.stop else ("target" if r.exit >= r.target else "time limit"))
            row.update(status="TRADE", opened_ist=r.t_in + IST, entry_fill=r.entry, closed_ist=r.t_out + IST, exit=r.exit, result=why, r=round(float(r.r), 2), usd_at_001_lot=r.usd_001)
            busy_until = r.t_out
        else:
            t0 = int(placed_at.value // 10 ** 9); g = np.searchsorted(gs, t0, side="right") - 1
            i = np.searchsorted(mt, t0); px = m.open.values[i] if i < len(mt) else np.nan
            if placed_at < busy_until:
                why = "skipped: strategy already had an order or a trade"
            elif g >= 0 and t0 < ge[g] and ge[g] >= t0 + step:
                why = "skipped: gate shut until after the next bar"
            elif lv - st > MAX_STOP:
                why = f"skipped: stop ${lv - st:.0f} wider than the $120 cap"
            elif px + L.SPREAD <= lv:
                why = "rejected: price already below the buy level"
            else:
                gn = np.searchsorted(gs, max(t0, ge[g] if g >= 0 and t0 < ge[g] else t0), side="right")
                cancel = pd.Timestamp(gs[gn], unit="s") if gn < len(gs) else None
                why = f"order placed, not filled, cancelled by a gate at {cancel + IST:%d %b %H:%M} IST" if cancel is not None and cancel <= m.index[-1] else "order placed, still waiting at data end"
                busy_until = cancel if cancel is not None else busy_until
            row.update(status=why)
        rows.append(row)
    return pd.DataFrame(rows)


def main(path, start="2026-11-23", end="2026-12-05"):
    m = L.load(path); m = m[m.index >= "2022-01-01"]; gs, ge = L.gates(m, extended=True)
    out = pd.concat([trace(m, gs, ge, rr, pd.Timestamp(start), pd.Timestamp(end)) for rr in (2.0, 1.0)], ignore_index=True)
    out.to_csv(CSV, index=False); pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    for rr, g in out.groupby("setting", sort=False):
        print("==", rr); print(g.drop(columns=["setting", "setup_bar_server", "order_time_server"]).to_string(index=False))
    print("data ends (server):", m.index[-1], "last price", m.close.iloc[-1])
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
