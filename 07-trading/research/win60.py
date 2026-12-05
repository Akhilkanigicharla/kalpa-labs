"""A391: 60% win-rate targets on broker data, a two-year setup-by-setup debug log, and last week's trades.

Rules: research/validation/win60-two-year-debug-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/win60.py /tmp/mq_5m_all_srv.parquet /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import broker_backtest as B  # noqa: E402
import live_gates as L  # noqa: E402
import week_retest as W  # noqa: E402

OUT = HERE.parent / "reports" / "win60-two-year-debug-2026-12-05.json"
CSV = HERE / "validation" / "two-year-setup-log-2024-12-05_to_2026-12-04.csv"
NEW = (0.7, 0.6)
T0, T1, WK = pd.Timestamp("2024-12-05"), pd.Timestamp("2026-12-05"), pd.Timestamp("2026-11-30")


def passes(v: dict) -> bool:
    return bool(v["all"]["win"] >= 0.60 and all(v[k]["r"] > 0 for k in ("2004-2008 (holdout)", "2009-2017", "2018-2026")) and v["stress"]["all"] > 0)


def part1(path5, res):
    m = L.load(path5); gs, ge = L.gates(m, extended=True)
    for rr in NEW:
        t = L.run(m, gs, ge, "fresh_v", "long", "12h", rr=rr, spread=L.SPREAD, cost=0.0)
        s = L.run(m, gs, ge, "fresh_v", "long", "12h", rr=rr, **B.STRESS)
        v = {k: B.block(t[(t.t_in >= a) & (t.t_in < b)]) for k, (a, b) in B.PERIODS.items()}
        v["stress"] = {k: round(float(s.r[(s.t_in >= a) & (s.t_in < b)].mean()), 3) for k, (a, b) in B.PERIODS.items()}
        g = t.groupby(t.t_in.dt.year).r.sum(); v["years_positive"] = f"{int((g > 0).sum())} of {len(g)}"; v["pass"] = passes(v)
        res[f"{rr:g}R broker 2004-2026"] = v
        print(rr, {k: v[k] for k in B.PERIODS}, "| stress", v["stress"], "| years +", v["years_positive"], "| PASS" if v["pass"] else "| fail", flush=True)


def worst_usd(x: pd.Series) -> float:
    return round(B.worst_drop(x), 2)


def part2(path1, res, targets):
    m = L.load(path1); m = m[m.index >= "2020-01-01"]; gs, ge = L.gates(m, extended=True); logs = []
    for rr in targets:
        z = W.trace(m, gs, ge, rr, T0, T1); logs.append(z); tr = z[z.status == "TRADE"]; closed = tr[tr.result != "open at data end"]
        kind = z.status.str.split(":").str[0].str.replace(r" at .*", "", regex=True)
        mon = closed.groupby(pd.to_datetime(closed.closed_ist).dt.to_period("M")).usd_at_001_lot.sum().round(0)
        res[f"{rr:g}R two years"] = dict(setups=int(len(z)), outcomes={k: int(v) for k, v in kind.value_counts().items()}, closed_trades=int(len(closed)),
                                         win=round(float((closed.r > 0).mean()), 3), avg_r=round(float(closed.r.mean()), 3), total_r=round(float(closed.r.sum()), 1),
                                         total_usd=round(float(closed.usd_at_001_lot.sum()), 2), worst_drop_usd=worst_usd(closed.usd_at_001_lot),
                                         avg_stop_usd=round(float(closed.stop_usd.mean()), 1), by_month_usd={str(k): float(v) for k, v in mon.items()})
        print("two years", rr, {k: v for k, v in res[f"{rr:g}R two years"].items() if k != "by_month_usd"}, flush=True)
        wk = z[pd.to_datetime(z.order_time_server) >= WK]
        print("  last week:", wk.drop(columns=["setting", "setup_bar_server", "order_time_server"]).to_string(index=False)[:1500], flush=True)
    pd.concat(logs, ignore_index=True).to_csv(CSV, index=False)


def main(path5, path1):
    res = {}
    part1(path5, res)
    ok = [rr for rr in NEW if res[f"{rr:g}R broker 2004-2026"]["pass"]]
    part2(path1, res, [2.0, 1.0] + ok)
    OUT.write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
