"""A435: one simulator for several prop firms' rules (E8 Pro, FTMO 2-Step and 1-Step, The5ers Hyper Growth and High
Stakes), from the challenge through funded payouts. Closed results only, like research/e8_funded.py.

Rules: research/validation/prop-firms-2026-12-07.md section 0 (committed before results, 993941c).
Usage (from 07-trading): python3 research/prop_firms.py
Research only, not investment advice."""
from __future__ import annotations

import heapq
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import e8_account as E  # noqa: E402
import e8_funded as EF  # noqa: E402

OUT = HERE.parent / "reports" / "prop-firms-2026-12-07.json"
V = HERE / "validation"
SIZE, HORIZON, FIRST, LAST, MAX_LOST, OPEN_CAP = 10_000.0, 1095, "2010-01-01", "2023-11-30", 0.10, 2.0
DAY = 86400

FIRMS = {
    "E8 Pro": dict(targets=[0.08], day_loss=0.025, day_base="day", day_mode="terminate", max_loss=0.08, max_mode="static", profit_cap=0.02, best_day=None,
                   min_days=0, profit_days=None, idle=60, first_after=0, every=0, part=0.5, share=0.80, min_usd=0.0, min_pct=0.01, floor_to_start=True),
    "FTMO 2-Step": dict(targets=[0.10, 0.05], day_loss=0.05, day_base="initial", day_mode="terminate", max_loss=0.10, max_mode="static", profit_cap=None, best_day=None,
                        min_days=4, profit_days=None, idle=0, first_after=14, every=14, part=1.0, share=0.80, min_usd=0.0, min_pct=0.0, floor_to_start=False),
    "FTMO 1-Step": dict(targets=[0.10], day_loss=0.03, day_base="initial", day_mode="terminate", max_loss=0.10, max_mode="eod_trailing", profit_cap=None, best_day=0.5,
                        min_days=4, profit_days=None, idle=0, first_after=14, every=14, part=1.0, share=0.90, min_usd=0.0, min_pct=0.0, floor_to_start=False),
    "The5ers Hyper Growth": dict(targets=[0.10], day_loss=0.03, day_base="day", day_mode="pause", max_loss=0.06, max_mode="static", profit_cap=None, best_day=None,
                                 min_days=0, profit_days=None, idle=30, first_after=14, every=14, part=1.0, share=0.50, min_usd=150.0, min_pct=0.0, floor_to_start=False),
    "The5ers High Stakes": dict(targets=[0.08, 0.05], day_loss=0.05, day_base="day", day_mode="terminate", max_loss=0.10, max_mode="static", profit_cap=None, best_day=None,
                                min_days=0, profit_days=(3, 0.005), idle=30, first_after=14, every=14, part=1.0, share=0.80, min_usd=150.0, min_pct=0.0, floor_to_start=False),
}


def simulate(t_in, t_out, dist, usd, usd_one, start, f: dict, risk_pct: float, weight=None, size: float = SIZE, horizon_days: float = HORIZON) -> dict:
    k_ = size / E.SIZE; max_lots = int(round(E.MAX_LOTS * k_)); ea_day_loss = E.EA_DAY_LOSS * k_
    end = start + int(horizon_days * DAY); n = len(t_in); i = int(np.searchsorted(t_in, start)); open_ = []
    s = dict(phase=0, bal=size, peak_eod=size, day=-1, day_open=size, day_closed=0.0, paused=False, last_close=start, trade_days=set(), day_pnl={},
             funded_at=None, first_trade=None, next_pay=None, base=size, paid=0.0, n_pay=0, first_pay=None, open_risk=0.0, floor=size * (1 - f["max_loss"]), period_days={})
    passed_at = []

    def floor_now():
        if f["max_mode"] == "eod_trailing":
            return max(s["floor"], s["peak_eod"] - f["max_loss"] * size)
        return s["floor"]

    def best_ok(days: dict) -> bool:
        if f["best_day"] is None:
            return True
        pos = [v for v in days.values() if v > 0]
        return bool(pos) and max(pos) <= f["best_day"] * sum(pos) + 1e-9

    def profit_days_ok(days: dict) -> bool:
        if f["profit_days"] is None:
            return True
        n_, pct = f["profit_days"]; return sum(v >= pct * size for v in days.values()) >= n_

    def roll(new_day):
        if s["day"] >= 0:
            if f["profit_cap"] is not None:
                ex = max(0.0, s["day_closed"] - f["profit_cap"] * size); s["bal"] -= ex
                s["day_pnl"][s["day"]] = s["day_pnl"].get(s["day"], 0.0) - ex
            s["peak_eod"] = max(s["peak_eod"], s["bal"])
            if s["phase"] == "funded" and s["first_trade"] is not None and (s["day"] + 1) * DAY >= s["next_pay"]:
                prof = s["bal"] - s["base"]
                if prof >= max(f["min_usd"], f["min_pct"] * size) - 1e-9 and prof > 0 and best_ok(s["period_days"]):
                    gross = f["part"] * prof; s["paid"] += f["share"] * gross; s["bal"] -= gross; s["base"] = s["bal"]; s["n_pay"] += 1; s["period_days"] = {}
                    s["peak_eod"] = s["bal"]
                    if f["floor_to_start"]:
                        s["floor"] = size
                    if s["first_pay"] is None:
                        s["first_pay"] = (s["day"] + 1) * DAY
                    s["next_pay"] = (s["day"] + 1) * DAY + f["every"] * DAY
        s["day"] = new_day; s["day_open"] = s["bal"]; s["day_closed"] = 0.0; s["paused"] = False

    def settle(until):
        while open_ and open_[0][0] <= until:
            when, pnl, rk = heapq.heappop(open_); s["open_risk"] -= rk
            if f["idle"] and when - s["last_close"] > f["idle"] * DAY:
                return "idle", s["last_close"] + f["idle"] * DAY
            s["last_close"] = when
            if when // DAY != s["day"]:
                roll(when // DAY)
            s["bal"] += pnl; s["day_closed"] += pnl; d = when // DAY
            s["day_pnl"][d] = s["day_pnl"].get(d, 0.0) + pnl
            if s["phase"] == "funded":
                s["period_days"][d] = s["period_days"].get(d, 0.0) + pnl
            if s["bal"] <= floor_now() + 1e-9:
                return "fail", when
            lim = f["day_loss"] * (size if f["day_base"] == "initial" else s["day_open"])
            if s["day_closed"] <= -lim:
                if f["day_mode"] == "terminate":
                    return "fail", when
                s["paused"] = True
            if s["phase"] != "funded":
                tgt = f["targets"][s["phase"]]; cnt = s["bal"] - (max(0.0, s["day_closed"] - f["profit_cap"] * size) if f["profit_cap"] is not None else 0.0)
                if cnt >= size * (1 + tgt) and len(s["trade_days"]) >= f["min_days"] and best_ok(s["day_pnl"]) and profit_days_ok(s["day_pnl"]):
                    return "pass", when
        return None

    def reset(t0):
        open_.clear(); s.update(bal=size, peak_eod=size, day=-1, day_open=size, day_closed=0.0, paused=False, last_close=t0, trade_days=set(), day_pnl={},
                                open_risk=0.0, floor=size * (1 - f["max_loss"]), base=size, period_days={})

    while True:
        nxt = t_in[i] if i < n else end + 1
        hit = settle(min(nxt, end))
        if hit and hit[0] == "pass":
            passed_at.append(hit[1]); t0 = hit[1] + DAY; reset(t0)
            if s["phase"] + 1 < len(f["targets"]):
                s["phase"] += 1
            else:
                s["phase"] = "funded"; s["funded_at"] = t0
            i = int(np.searchsorted(t_in, t0)); continue
        if hit:
            return _result(hit[0], start, passed_at, f, s)
        if nxt > end:
            if s["phase"] == "funded":
                roll(end // DAY + 1)
            return _result("open", start, passed_at, f, s)
        if nxt // DAY != s["day"]:
            roll(nxt // DAY)
        ok_day = -ea_day_loss < s["day_closed"] and not s["paused"] and (f["profit_cap"] is None or s["day_closed"] < f["profit_cap"] * s["day_open"])
        if ok_day:
            r_ = risk_pct if weight is None else risk_pct * weight[i]; q = EF.lots(s["bal"], dist[i], r_, max_lots)
            if q:
                rk = q * (float(dist[i]) + E.SPREAD)
                if s["open_risk"] + rk > OPEN_CAP / 100.0 * s["bal"] + 1e-9:
                    q = 0
            if q:
                u_ = usd[i] if q > 1 else usd_one[i]
                heapq.heappush(open_, (int(t_out[i]), q * float(u_), rk)); s["open_risk"] += rk; s["trade_days"].add(int(t_in[i]) // DAY)
                if s["phase"] == "funded" and s["first_trade"] is None:
                    s["first_trade"] = int(t_in[i]); s["next_pay"] = int(t_in[i]) + f["first_after"] * DAY
        i += 1


def _result(kind, start, passed_at, f, s) -> dict:
    funded = s["phase"] == "funded"
    return dict(challenge="pass" if funded else kind, funded=({"open": "alive"}.get(kind, kind) if funded else None), phases_passed=len(passed_at),
                pass_days=round((passed_at[-1] - start) / DAY, 1) if funded else None, payouts=s["n_pay"], paid=round(s["paid"], 2),
                first_pay_days=round((s["first_pay"] - start) / DAY, 1) if s["first_pay"] else None)


def tally(rows: pd.DataFrame) -> dict:
    n = len(rows); paid = rows.payouts > 0; lost = (~paid) & (rows.challenge.isin(["fail", "idle"]) | rows.funded.isin(["fail", "idle"]))
    fp = rows.first_pay_days
    return dict(starts=n, passed=int((rows.challenge == "pass").sum()), paid=int(paid.sum()), lost=int(lost.sum()), lost_share=round(float(lost.mean()), 3),
                paid_8_weeks=int((fp <= 56).sum()), paid_6_months=int((fp <= 182).sum()), median_days_to_first_payout=float(fp.median()) if paid.any() else None,
                mean_paid=round(float(rows.paid.mean()), 0), median_paid=round(float(rows.paid.median()), 0))


def brains() -> dict:
    rel = pd.read_csv(V / "release-v1.0.1-trades.csv", parse_dates=["t_in", "t_out"])
    w = pd.read_csv(V / "world-cup-williams-trades-2009-2026.csv", parse_dates=["t_in", "t_out"]).assign(strategy="Williams", w=1.0)
    w["usd_001_one"] = w.usd_001
    run = pd.read_csv(V / "exits-let-the-12h-buy-run-trades.csv", parse_dates=["t_in", "t_out"])
    return {"v1.0.1": rel, "v1.0.1 + Williams": pd.concat([rel, w[rel.columns]]).sort_values("t_in").reset_index(drop=True), "v1.0.1, 12h buy runs": run}


def arrays(t):
    t = t.sort_values("t_in"); sec = lambda x: x.values.astype("datetime64[s]").astype("int64")
    return sec(t.t_in), sec(t.t_out), (t.entry - t.stop).abs().values, t.usd_001.values, t.usd_001_one.values, t.w.values


def main():
    B = brains(); res = dict(grid=[])
    for (bn, t), (fn, f), risk in itertools.product(B.items(), FIRMS.items(), (0.30, 0.50)):
        ti, to, d, u, u1, w = arrays(t); st = [int(x.timestamp()) for x in E.starts(pd.DatetimeIndex(t.t_in), FIRST, LAST)]
        rows = pd.DataFrame([simulate(ti, to, d, u, u1, s0, f, risk, w) for s0 in st]); x = tally(rows)
        res["grid"].append(dict(brain=bn, firm=fn, risk=risk, **x)); print(bn, fn, risk, x["passed"], x["paid"], x["lost"], x["paid_8_weeks"], x["mean_paid"], flush=True)
    g = pd.DataFrame(res["grid"]); ok = g[g.lost_share <= MAX_LOST]
    res["pick"] = ok.sort_values("mean_paid", ascending=False).iloc[0].to_dict() if len(ok) else None
    res["fastest"] = ok.sort_values("median_days_to_first_payout").iloc[0].to_dict() if len(ok) else None
    OUT.write_text(json.dumps(res, indent=1, default=float)); print("pick", res["pick"]); print("fastest", res["fastest"]); return 0


if __name__ == "__main__":
    sys.exit(main())
