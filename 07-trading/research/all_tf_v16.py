"""A496: v1.6 demo, every time frame trades on its own every day (17 Dec 2026).

Akhil: "take trades in all the time frames every day, fix that as a priority". v1.5 lets few lower-timeframe trades
through: one lower-timeframe trade open at a time (A438), weights 0.5/0.35/0.25/0.125 on Donchian H1/M30 and
pullback M15/M5 (on $10K most of their stops need more than 0.01 lot allows, so the EA skips them), and the E8 2% day
profit cap. Picked for v1.6 (A496): each time frame independent (no one-at-a-time) and no day profit cap, weights as
v1.5 (weight 1.0 on the four lower frames replayed to about 4x the v1.5 drawdown). Kept: 0.30% risk a trade x weight, the $150 day loss stop, the 2% open-risk cap, one trade per setup at a time, the ML checks.

Replay: the v1.5 trade list (research/quick_exits_v15.v15_entries, 2016 to today) through an account model that
applies, in time order, the min-lot skip, the open-risk cap, the day loss stop, the day profit cap (v1.5 only) and the
one-at-a-time rule (v1.5 only). Exits as in the research lists; cost 0.20 per oz on entry and exit (in the lists).
Not modelled: the A443 tree gate on Donchian H1/M30 and pullbacks (it skips some of their trades in both versions).
Usage (from 07-trading): python3 research/all_tf_v16.py /tmp/oanda_m1.parquet
Demo only. Research only, not investment advice."""
from __future__ import annotations

import heapq
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import quick_exits_v15 as Q  # noqa: E402

START_BAL, RISK_PCT, OPEN_CAP_PCT, DAY_LOSS, DAY_CAP_PCT = 10_000.0, 0.30, 2.0, 150.0, 2.0
TF = {"MSNR fresh_v long H12": "H12", "Donchian H4": "H4", "News drift": "news M5", "Williams breakout": "daily (M1 entry)",
      "Volume profile H1": "H1", "EMT M5": "M5", "Order block strong": "H1 zone (M1 entry)", "Donchian H1": "H1",
      "Donchian M30": "M30", "Pullback M15": "M15", "Pullback M5": "M5"}
SCENARIOS = {
    "v1.5 (live now)": dict(lower_w=None, one_at_a_time=True, day_cap=True),
    "v1.6 all time frames": dict(lower_w=1.0, one_at_a_time=False, day_cap=False),
    "v1.6 but keep 2% day cap": dict(lower_w=1.0, one_at_a_time=False, day_cap=True),
    "v1.6 but keep one-at-a-time": dict(lower_w=1.0, one_at_a_time=True, day_cap=False),
    "each frame free, v1.5 weights, no day cap": dict(lower_w=None, one_at_a_time=False, day_cap=False),
    "each frame free, v1.5 weights, keep day cap": dict(lower_w=None, one_at_a_time=False, day_cap=True),
    "each frame free, weights 0.5, no day cap": dict(lower_w=0.5, one_at_a_time=False, day_cap=False),
    "each frame free, weights 0.25, no day cap": dict(lower_w=0.25, one_at_a_time=False, day_cap=False),
}


def lots(risk_px: float, budget: float) -> float:
    lot = np.floor(budget / ((risk_px + Q.SPREAD) * 100.0) * 100.0) / 100.0
    lot = min(lot, 0.10)                                                  # inp_MixMaxLot
    return lot if lot >= 0.01 else (0.01 if (risk_px + Q.SPREAD) <= 1.5 * budget else 0.0)


def account(t: pd.DataFrame, lower_w, one_at_a_time: bool, day_cap: bool) -> pd.DataFrame:
    t = t.copy()
    if lower_w is not None:
        t.loc[t.name.isin(Q.LOWER), "w"] = lower_w
    bal = START_BAL; open_ = []; day_pnl = {}; rows = []; lower_open = 0
    for j in range(len(t)):
        tin = t.t_in.iat[j]
        while open_ and open_[0][0] <= tin:
            end, usd, risk_usd, low = heapq.heappop(open_)
            bal += usd; d = end.normalize(); day_pnl[d] = day_pnl.get(d, 0.0) + usd; lower_open -= low
        why = ""
        today = day_pnl.get(tin.normalize(), 0.0)
        low = int(t.name.iat[j] in Q.LOWER_NAMES)
        risk_px = abs(t.entry.iat[j] - t.stop.iat[j]); lot = lots(risk_px, bal * RISK_PCT / 100.0 * t.w.iat[j])
        risk_usd = (risk_px + Q.SPREAD) * lot * 100.0
        if today <= -DAY_LOSS:
            why = "day loss stop"
        elif day_cap and today >= DAY_CAP_PCT / 100.0 * START_BAL:
            why = "day profit cap"
        elif one_at_a_time and low and lower_open > 0:
            why = "one at a time"
        elif lot <= 0:
            why = "min lot"
        elif sum(o[2] for o in open_) + risk_usd > bal * OPEN_CAP_PCT / 100.0:
            why = "open-risk cap"
        usd = float(t.r.iat[j]) * risk_px * lot * 100.0 if not why else 0.0
        if not why:
            heapq.heappush(open_, (t.t_out.iat[j], usd, risk_usd, low)); lower_open += low
        rows.append((why, lot, usd))
    t["skip"], t["lot"], t["usd"] = zip(*rows)
    return t


def score(t: pd.DataFrame) -> dict:
    d = t[t.skip == ""]
    s = pd.Series(d.usd.values, index=d.t_out.values).sort_index(); eq = s.cumsum(); day = s.groupby(s.index.normalize()).sum()
    days = pd.bdate_range(t.t_in.min().normalize(), t.t_in.max().normalize())
    per_tf = {}
    for tf in sorted(set(TF.values())):
        x = d[d.name.map(TF) == tf]
        per_tf[tf] = dict(trades=int(len(x)), per_day=round(len(x) / len(days), 2), days_with_trade=round(x.t_in.dt.normalize().nunique() / len(days), 3),
                          win=round(float((x.r > 0).mean()), 3) if len(x) else None, usd=round(float(x.usd.sum()), 0))
    return dict(trades=int(len(d)), per_day=round(len(d) / len(days), 2), days_with_trade=round(d.t_in.dt.normalize().nunique() / len(days), 3),
                win=round(float((d.r > 0).mean()), 3), usd=round(float(d.usd.sum()), 0), max_dd=round(float((eq.cummax() - eq).max()), 0),
                worst_day=round(float(day.min()), 0), skipped={k: int(v) for k, v in t.skip.value_counts().items() if k}, per_tf=per_tf)


def main(path, out_dir=None):
    import live_gates as L
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); t = Q.v15_entries(m)
    res = {}
    for name, sc in SCENARIOS.items():
        a = account(t, **sc); res[name] = score(a)
        r = res[name]
        print("ROW", name, [r[k] for k in ("trades", "per_day", "days_with_trade", "win", "usd", "max_dd", "worst_day")], "SKIPS", r["skipped"])
        for tf, v in r["per_tf"].items():
            print("TF", name, tf, v)
        for y in range(Q.FIRST, 2027):
            ay = a[a.t_in.dt.year == y]
            print("YEAR", name, y, round(float(ay.usd.sum()), 0), int((ay.skip == "").sum()))
    (out / "all-tf-v16-2026-12-17.json").write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
