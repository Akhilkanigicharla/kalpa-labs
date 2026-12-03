"""A297: NSE Nifty200 Momentum 30 ETFs on a Rs 5-10k budget. Paper research, not advice.

Rule fixed before running (log 2026-12-03):
- Pick = lowest first-year cost (TER + typical spread, justticks.in from AMFI/NSE) among the ETFs whose
  60-day median traded value is at least Rs 25 lakh/day (a Rs 10k order is < 0.5% of a day).
- Gate the two timing rules the tournament already uses on index ETFs (tsmom, ma_filter) on the
  pick's own history. If the pick is too young for the gate (756 + 252 bars), also run the gate on
  the oldest ETF on the same index as a stand-in and say so.
- Only a "paper" verdict adds a tournament agent. Otherwise nothing is added.
Run: cd 07-trading && python3 -m research.momentum_etf_a297
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from src import data, gate, trials
from src.strategies import param_grid

# Checked 3 Dec 2026: justticks.in/etf/index/nifty-200-momentum-30 (TER + tracking error from AMFI,
# spread from NSE 5-minute data) + fund pages (hdfcfund.com TER 0.30; etmoney MOM30IETF 0.64 / TE 0.25).
FACTS = {  # symbol: (fund house, TER %, tracking error %, typical spread bps)
    "HDFCMOMENT": ("HDFC", 0.30, 0.22, 13.2),
    "MOM30IETF": ("ICICI Prudential", 0.64, 0.25, 6.6),
    "MOMENTUM30": ("Kotak", 0.58, 0.24, 17.1),
    "MOMENTUM": ("Aditya Birla Sun Life", 0.59, 0.26, 23.1),
    "MOMOMENTUM": ("Motilal Oswal", 0.72, 0.44, 15.1),
}
MIN_TRADED = 25e5          # Rs 25 lakh/day
RULES = ("tsmom", "ma_filter")
NEED = gate.THRESHOLDS["train_days"] + gate.THRESHOLDS["test_days"]


def first_year_cost(ter: float, spread_bps: float) -> float:
    return ter + spread_bps / 100


def liquidity(df) -> float:
    return float((df["close"] * df["volume"]).tail(60).median())


def pick(rows: list[dict]) -> dict | None:
    ok = [r for r in rows if r["traded_rs"] >= MIN_TRADED]
    return min(ok, key=lambda r: r["first_year_cost"]) if ok else None


def run_gate(symbol: str, close, basket, hyp: str) -> dict:
    out = {}
    for rule in RULES:
        if len(close) < NEED:
            out[rule] = {"verdict": "rejected", "why": f"too young for the gate: {len(close)} of {NEED} bars"}
            continue
        tid = trials.log_trial(hyp, rule, {"grid": param_grid(rule)}, f"yfinance {symbol}.NS daily, A297",
                               len(param_grid(rule)))
        v = gate.evaluate(close, rule, tid, basket=basket)
        out[rule] = {"trial": tid, "verdict": v.verdict,
                     "failed": [k for k, ok in v.checks.items() if not ok],
                     "numbers": {k: round(float(x), 3) for k, x in v.numbers.items()}}
    return out


def main() -> dict:
    rows = []
    for sym, (house, ter, te, spr) in FACTS.items():
        df = data.get_daily(sym, strict=False)
        rows.append({"symbol": sym, "house": house, "ter": ter, "tracking_error": te, "spread_bps": spr,
                     "first_year_cost": round(first_year_cost(ter, spr), 3), "bars": len(df),
                     "first_bar": str(df.index[0].date()), "traded_rs": round(liquidity(df))})
    best = pick(rows)
    basket = gate.load_basket()
    closes = {r["symbol"]: data.get_daily(r["symbol"], strict=False)["close"] for r in rows}
    res = {"pick": best["symbol"] if best else None, "rows": rows, "gate": {}}
    if best:
        res["gate"][best["symbol"]] = run_gate(best["symbol"], closes[best["symbol"]], basket, "H-a297-momentum-etf")
        if len(closes[best["symbol"]]) < NEED:
            oldest = max(rows, key=lambda r: r["bars"])["symbol"]
            res["stand_in"] = oldest
            res["gate"][oldest] = run_gate(oldest, closes[oldest], basket, "H-a297-momentum-etf")
    res["agent_added"] = any(g.get("verdict") == "paper" for gs in res["gate"].values() for g in gs.values())
    day = datetime.now(trials.IST).strftime("%Y-%m-%d")
    out = Path(__file__).resolve().parents[1] / "reports" / f"momentum-etf-a297-{day}.json"
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(out)
    return res


if __name__ == "__main__":
    r = main()
    print("pick", r["pick"], "stand-in", r.get("stand_in"), "agent_added", r["agent_added"])
    for s, gs in r["gate"].items():
        for rule, g in gs.items():
            print(s, rule, g["verdict"], g.get("failed") or g.get("why"))
