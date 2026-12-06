"""A422: E8 Pro account from the challenge to withdrawals. Adds to research/e8_account.py: any account size, the daily
profit cap removal, and the funded stage (payouts; loss limit moves to the initial balance after the first payout).

Rules: research/validation/funded-withdrawals-2026-12-06.md section 0 (committed before results).
Usage (from 07-trading): python3 research/e8_funded.py
Research only, not investment advice."""
from __future__ import annotations

import heapq
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import brain_v3 as V  # noqa: E402
import e8_account as E  # noqa: E402

OUT = HERE.parent / "reports" / "funded-withdrawals-2026-12-06.json"
ALL = HERE / "validation" / "all-timeframes-brain-trades-2009-2026.csv"
EARNED = HERE / "validation" / "brain-enhance-trades-2009-2026.csv"
SESSION = ("12h buy", "Donchian H4", "News drift")
HORIZON, FIRST, LAST = 1095, "2010-01-01", "2023-11-30"
LAST_5Y = "2021-11-30"
MAX_LOSS, TARGET, DAY_CAP, SHARE, PAID_PART, HANDOVER = 0.08, 0.08, 0.02, 0.80, 0.50, 86400
SIZES, RISKS, PAYOUT_AT, MAX_LOST = (10_000.0, 100_000.0), (0.30, 0.50), (0.01, 0.04, 0.08), 0.10


def lots(balance: float, dist: float, risk_pct: float, max_lots: int) -> int:
    """e8_account.lots with the lot cap as an argument."""
    budget = balance * risk_pct / 100.0; eff = dist + E.SPREAD
    n = int(math.floor(budget / eff + 1e-9))
    return min(n, max_lots) if n > 0 else (1 if eff <= 1.5 * budget else 0)


def simulate(t_in, t_out, dist, usd_001, start, size: float = E.SIZE, risk_pct: float = E.RISK_PCT, weight=None, cushion: bool = False, payout_at: float = 0.01,
             horizon_days: float = HORIZON, idle_days: float = 60, cap_removal: bool = True, funded: bool = True, open_cap_pct: float | None = None, usd_001_one=None) -> dict:
    """One account from `start`. Times are int64 seconds of server time; trades sorted by t_in. Closed results only."""
    k = size / E.SIZE; max_lots = int(round(E.MAX_LOTS * k)); ea_day_loss = E.EA_DAY_LOSS * k; cap = DAY_CAP * size; room = MAX_LOSS * size
    s = dict(open_risk=0.0, bal=size, floor=size - room, day=-1, day_open=size, day_closed=0.0, last_close=start, phase="challenge", base=size, paid=0.0, n_pay=0, first_pay=None, taken=0)
    open_ = []; end = start + int(horizon_days * 86400); i = int(np.searchsorted(t_in, start)); n = len(t_in); passed = None

    def roll(new_day):
        if cap_removal and s["day"] >= 0:
            s["bal"] -= max(0.0, s["day_closed"] - cap)                              # profit above the daily cap is removed at rollover
        if s["phase"] == "funded":
            new = s["bal"] - s["base"]
            if new >= payout_at * size - 1e-9:                                         # payout requested at the day end
                gross = PAID_PART * new; s["paid"] += SHARE * gross; s["bal"] -= gross; s["base"] = s["bal"]; s["floor"] = size; s["n_pay"] += 1
                if s["first_pay"] is None:
                    s["first_pay"] = (s["day"] + 1) * 86400
        s["day"] = new_day; s["day_open"] = s["bal"]; s["day_closed"] = 0.0

    def settle(until):
        while open_ and open_[0][0] <= until:
            when, pnl, rk = heapq.heappop(open_); s["open_risk"] -= rk
            if idle_days and when - s["last_close"] > idle_days * 86400:
                return "idle", s["last_close"] + int(idle_days * 86400)
            s["last_close"] = when
            if when // 86400 != s["day"]:
                roll(when // 86400)
            s["bal"] += pnl; s["day_closed"] += pnl
            if s["bal"] <= s["floor"] or s["day_closed"] <= -E.FIRM_DAY_LOSS_PCT / 100.0 * s["day_open"]:
                return "fail", when
            if s["phase"] == "challenge" and s["bal"] - (max(0.0, s["day_closed"] - cap) if cap_removal else 0.0) >= size * (1 + TARGET):
                return "pass", when
        return None

    def result(kind, when):
        if not funded:
            return dict(outcome=kind, days=round((when - start) / 86400, 1) if kind != "open" else float(horizon_days), balance=round(s["bal"], 2), trades=s["taken"])
        ch = "pass" if passed is not None else kind
        return dict(challenge=ch, pass_days=round((passed - start) / 86400, 1) if passed is not None else None, funded=({"open": "alive"}.get(kind, kind) if passed is not None else None),
                    payouts=s["n_pay"], paid=round(s["paid"], 2), first_pay_days=round((s["first_pay"] - start) / 86400, 1) if s["first_pay"] else None, balance=round(s["bal"], 2), trades=s["taken"])

    while True:
        nxt = t_in[i] if i < n else end + 1
        hit = settle(min(nxt, end))
        if hit and hit[0] == "pass" and funded:                                        # a fresh funded account, one day later
            passed = hit[1]; open_.clear(); s["open_risk"] = 0.0; t0 = passed + HANDOVER
            s.update(bal=size, floor=size - room, day=-1, day_open=size, day_closed=0.0, last_close=t0, phase="funded", base=size)
            i = int(np.searchsorted(t_in, t0)); continue
        if hit:
            return result(*hit)
        if nxt > end:
            if funded and s["phase"] == "funded":
                roll(end // 86400 + 1)                                                  # the last day end can still earn a payout
            return result("open", end)
        if nxt // 86400 != s["day"]:
            roll(nxt // 86400)
        if -ea_day_loss < s["day_closed"] < E.EA_DAY_PROFIT_PCT / 100.0 * s["day_open"]:
            r_ = risk_pct if weight is None else risk_pct * weight[i]
            if cushion:
                r_ *= min(1.0, max(0.0, (s["bal"] - s["floor"]) / room))
            q = lots(s["bal"], dist[i], r_, max_lots)
            if q:
                rk = q * (float(dist[i]) + E.SPREAD)                                   # A429: the EA's open-risk cap (inp_MixMaxOpenRiskPct)
                if open_cap_pct is not None and s["open_risk"] + rk > open_cap_pct / 100.0 * s["bal"] + 1e-9:
                    q = 0
            if q:
                u_ = usd_001[i] if usd_001_one is None or q > 1 else usd_001_one[i]   # A430: a single 0.01 lot cannot be partly closed
                heapq.heappush(open_, (int(t_out[i]), q * float(u_), rk)); s["open_risk"] += rk; s["taken"] += 1
        i += 1


def arrays(t: pd.DataFrame) -> tuple:
    sec = lambda x: x.values.astype("datetime64[s]").astype("int64"); t = t.sort_values("t_in")
    return sec(t.t_in), sec(t.t_out), (t.entry - t.stop).abs().values, t.usd_001.values, t.w.values


def tally(rows: pd.DataFrame, size: float) -> dict:
    n = len(rows); paid = rows.payouts > 0; lost = (~paid) & (rows.challenge.isin(["fail", "idle"]) | rows.funded.isin(["fail", "idle"]))
    return dict(starts=n, passed=int((rows.challenge == "pass").sum()), paid=int(paid.sum()), lost=int(lost.sum()), waiting=int(n - paid.sum() - lost.sum()), lost_share=round(float(lost.mean()), 3),
                median_days_to_pass=float(rows.pass_days.median()) if rows.pass_days.notna().any() else None, median_days_to_first_payout=float(rows.first_pay_days.median()) if paid.any() else None,
                mean_paid=round(float(rows.paid.mean()), 0), median_paid=round(float(rows.paid.median()), 0), mean_paid_pct=round(float(rows.paid.mean()) / size * 100, 2),
                mean_payouts=round(float(rows.payouts.mean()), 1), funded_lost_after_payout=int((paid & rows.funded.isin(["fail", "idle"])).sum()), alive_at_3y=int((rows.funded == "alive").sum()))


def brains() -> dict:
    a = pd.read_csv(ALL, parse_dates=["t_in", "t_out"]); e = pd.read_csv(EARNED, parse_dates=["t_in", "t_out"])
    return {"session": a[a.strategy.isin(SESSION)].assign(w=1.0), "earned": e, "all-timeframes": a}


def main():
    B = brains(); res = dict(grid=[], correction=[], picks={})
    for name, t in B.items():
        ar = arrays(t); st = [int(x.timestamp()) for x in E.starts(pd.DatetimeIndex(t.t_in), FIRST, LAST)]
        for size, cushion, risk, pay in itertools.product(SIZES, (False, True), RISKS, PAYOUT_AT):
            rows = pd.DataFrame([simulate(*ar[:4], s0, size, risk, ar[4], cushion, pay) for s0 in st])
            res["grid"].append(dict(size=size, brain=name, cushion=cushion, risk=risk, payout_at=pay, **tally(rows, size)))
        old = [int(x.timestamp()) for x in E.starts(pd.DatetimeIndex(t.t_in), V.FIRST, V.LAST)]
        for risk, capr in itertools.product(RISKS, (False, True)):                    # challenge only, the A399-A421 starts: what the cap removal changes
            c = pd.DataFrame([simulate(*ar[:4], s0, E.SIZE, risk, ar[4], False, 0.01, V.NO_LIMIT, 60, capr, False) for s0 in old]).outcome.value_counts()
            res["correction"].append(dict(brain=name, risk=risk, cap_removal=capr, starts=len(old), passed=int(c.get("pass", 0)), failed=int(c.get("fail", 0)), idle=int(c.get("idle", 0))))
        print(name, "done", flush=True)
    t = B["session"]; ar = arrays(t); st = [int(x.timestamp()) for x in E.starts(pd.DatetimeIndex(t.t_in), FIRST, LAST_5Y)]; res["exploratory_5y"] = []
    for cushion, pay in itertools.product((False, True), (0.04, 0.08)):               # looked at after the grid; not part of the pick
        rows = pd.DataFrame([simulate(*ar[:4], s0, 100_000.0, 0.50, ar[4], cushion, pay, 1825) for s0 in st])
        res["exploratory_5y"].append(dict(cushion=cushion, payout_at=pay, **tally(rows, 100_000.0)))
    g = pd.DataFrame(res["grid"])
    for size in SIZES:
        ok = g[(g["size"] == size) & (g.lost_share <= MAX_LOST)]
        res["picks"][str(int(size))] = ok.sort_values("mean_paid", ascending=False).iloc[0].to_dict() if len(ok) else None
    OUT.write_text(json.dumps(res, indent=1)); print(json.dumps(res["picks"], indent=1)); return 0


if __name__ == "__main__":
    sys.exit(main())
