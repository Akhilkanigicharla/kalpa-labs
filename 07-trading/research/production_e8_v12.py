"""A480: the final v1.2 gold bot on E8 Pro $10K before production: costs, walk-forward years, Monte Carlo.

Rules (written before the run, 10 Dec 2026):
- Bot: v1.2 as in research/friend_smc_money.py (v1.0.1 + Williams, lower-timeframe Donchian/X entries one at a time, EMT 5m,
  volume profile, strong order blocks). The ML gate needs /tmp/ml_brain_v2_preds.npz (built from broker minute data); when the
  file is missing the gate is OFF and every result says "ungated". The 14-year tests found the gate helps, so ungated is the
  harder test of the same strategies.
- E8: research/prop_firms.py FIRMS["E8 Pro"] (8% target, 2.5% day loss from the day's balance, 8% static, 2%/day profit counted,
  60-day idle rule, payouts), $10K at 0.30% risk, monthly starts 2012-2023, 3-year horizon, closed results (as before).
- Costs: the trade lists already pay a $0.20 spread. Stress = every trade pays $0.20 and $0.40 more per ounce (spread +
  commission + slippage), and the EA sizes on the wider stop.
- Walk-forward: average R per trade by year and per strategy; the bot passes only if R > 0 in both halves and in the last 2 years.
- Monte Carlo: 2,000 E8 challenges from 20-trading-day blocks of the bot's real daily results (0.30% risk = $30 per R).
  Pass = +8% closed before -8% total or a -2.5% day ($250). Reported: pass, fail, still open after 12 months.
- Production gate (unchanged from A399/A376): at least half the E8 starts pass and under a quarter fail, R > 0 in both halves and
  the last 2 years, and 2 demo weeks match the simulator. Until then the E8 presets stay log-only.
Usage (from 07-trading): python3 research/production_e8_v12.py. Research only, not investment advice.
"""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
try:
    import numba  # noqa: F401
except ImportError:                                   # the simulators only use @njit as a speed-up; plain Python gives the same numbers
    sys.modules["numba"] = types.SimpleNamespace(njit=lambda *a, **k: (a[0] if a and callable(a[0]) else (lambda f: f)), prange=range)
import prop_firms as P  # noqa: E402

V = HERE / "validation"
OUT = HERE.parent / "reports" / "production-e8-v12-2026-12-10.json"
PREDS = Path("/tmp/ml_brain_v2_preds.npz")
LOWER = ["Donchian H1 (H4 trend, Asia/London)", "Donchian M30 (H4 trend, Asia/London)", "X 15min entry, H4 exit", "X 5min entry, H4 exit", "EMT 5m"]
FIRST, LAST, RISK, R_USD = "2012-01-01", "2023-11-30", 0.30, 30.0


def _load(name: str, f: str) -> pd.DataFrame:
    t = pd.read_csv(V / f, parse_dates=["t_in", "t_out"])
    return t.assign(strategy=name, w=1.0, usd_001_one=t.usd_001)


def one_at_a_time(t: pd.DataFrame) -> pd.DataFrame:
    """Drop a lower-timeframe trade that starts while another lower-timeframe trade is open (the EA's inp_MixLowerOneAtATime)."""
    t = t.sort_values("t_in").reset_index(drop=True); keep = []; busy = pd.Timestamp("1900-01-01")
    for r in t.itertuples():
        if r.strategy in LOWER:
            if r.t_in < busy:
                keep.append(False); continue
            busy = r.t_out
        keep.append(True)
    return t[keep].reset_index(drop=True)


def v12() -> tuple[pd.DataFrame, bool]:
    base = P.brains()["v1.0.1 + Williams"]; cols = base.columns
    a = pd.read_csv(V / "all-timeframes-brain-trades-2009-2026.csv", parse_dates=["t_in", "t_out"]); a["usd_001_one"] = a.usd_001
    every = pd.concat([base, a[a.strategy.isin(LOWER)][cols]])
    gated = PREDS.exists()
    if gated:
        import integrated_brain as I
        every = I.gate(I.attach(every, I.scores(PREDS)), "lower")
    emt = _load("EMT 5m", "exhaustion-mean-trades-2009-2026.csv")[cols]
    low = one_at_a_time(pd.concat([every[cols], emt]))
    vp = _load("Volume profile breakout", "volume-profile-tpo-trades-2009-2026.csv")[cols]
    ob = _load("OB strong H1", "ob-strength-strong-trades-2009-2026.csv")[cols]
    return pd.concat([low[cols], vp, ob]).sort_values("t_in").reset_index(drop=True), gated


def with_cost(t: pd.DataFrame, extra: float) -> pd.DataFrame:
    """Every trade pays `extra` $ per ounce more; R is re-measured on the original stop distance."""
    d = (t.entry - t.stop).abs()
    u = t.usd_001 - extra; u1 = t.usd_001_one - extra
    return t.assign(usd_001=u, usd_001_one=u1, r=u / d, stop=np.where(t.side == "buy", t.stop - extra, t.stop + extra))


def e8(t: pd.DataFrame) -> dict:
    f = P.FIRMS["E8 Pro"]; ti, to, d, u, u1, w = P.arrays(t)
    st = [int(x.timestamp()) for x in P.E.starts(pd.DatetimeIndex(t.t_in), FIRST, LAST)]
    rows = pd.DataFrame([P.simulate(ti, to, d, u, u1, s0, f, RISK, w) for s0 in st]); x = P.tally(rows)
    x["challenge_pass"] = int((rows.challenge == "pass").sum()); x["challenge_fail"] = int((rows.challenge == "fail").sum())
    return x


def years(t: pd.DataFrame) -> dict:
    y = t.assign(year=t.t_in.dt.year).groupby("year").r.agg(["count", "mean", "sum"]).round(3)
    mid = t.t_in.iloc[len(t) // 2]; last2 = t[t.t_in >= t.t_in.max() - pd.Timedelta(days=730)]
    strat = t.groupby("strategy").r.agg(["count", "mean"]).round(3)
    return dict(by_year={int(k): v for k, v in y.to_dict("index").items()},
                first_half_r=round(float(t[t.t_in < mid].r.mean()), 3), second_half_r=round(float(t[t.t_in >= mid].r.mean()), 3),
                last_2y_r=round(float(last2.r.mean()), 3), last_2y_trades=int(len(last2)),
                years_positive=int((y["sum"] > 0).sum()), years=int(len(y)),
                by_strategy={k: v for k, v in strat.to_dict("index").items()})


def monte_carlo(t: pd.DataFrame, n: int = 2000, block: int = 20, seed: int = 480) -> dict:
    """E8 challenge from resampled 20-day blocks of real daily R (weights applied). Closed results per day."""
    day = (t.r * t.w).groupby(t.t_out.dt.normalize()).sum()
    days = day.reindex(pd.bdate_range(day.index.min(), day.index.max()).union(day.index), fill_value=0.0)
    r = days.values; rng = np.random.default_rng(seed); res = {"pass": 0, "fail": 0, "open": 0}; dd_hit = []; t_pass = []
    for _ in range(n):
        bal, k = 10_000.0, 0; out = "open"
        while k < 252 and out == "open":
            s = rng.integers(0, len(r) - block)
            for x in r[s:s + block]:
                k += 1; pnl = x * R_USD
                pnl = min(pnl, 200.0)                       # the EA banks the day at +2% (profit cap)
                if pnl <= -250.0 or bal + pnl <= 9_200.0:
                    out = "fail"; break
                bal += pnl
                if bal >= 10_800.0:
                    out = "pass"; t_pass.append(k); break
                if k >= 252:
                    break
        res[out] += 1
    return dict(runs=n, **res, pass_share=round(res["pass"] / n, 3), fail_share=round(res["fail"] / n, 3),
                median_days_to_pass=float(np.median(t_pass)) if t_pass else None,
                worst_day_r=round(float(r.min()), 2), days_below_minus_8r=int((r * R_USD <= -250).sum()))


def main() -> int:
    t, gated = v12()
    res = dict(bot="v1.2" + (" (ML gate on)" if gated else " (ungated: no ML predictions file)"), trades=int(len(t)),
               span=[str(t.t_in.min().date()), str(t.t_in.max().date())], avg_r=round(float(t.r.mean()), 3))
    res["walk_forward"] = years(t)
    res["e8"] = {}
    for extra in (0.0, 0.20, 0.40):
        tc = with_cost(t, extra); x = e8(tc)
        res["e8"][f"+${extra:.2f}"] = dict(avg_r=round(float(tc.r.mean()), 3), **x)
        print(f"cost +${extra:.2f}: avg R {tc.r.mean():+.3f}  E8 starts {x['starts']} pass {x['challenge_pass']} fail {x['challenge_fail']} "
              f"paid {x['paid']} lost {x['lost']} mean paid ${x['mean_paid']}", flush=True)
    res["monte_carlo"] = {f"+${e:.2f}": monte_carlo(with_cost(t, e)) for e in (0.0, 0.20)}
    w = res["walk_forward"]; g = res["e8"]["+$0.00"]
    res["gate"] = dict(e8_half_pass=g["challenge_pass"] >= g["starts"] / 2, e8_under_quarter_fail=g["challenge_fail"] < g["starts"] / 4,
                       r_positive_halves_and_last2y=min(w["first_half_r"], w["second_half_r"], w["last_2y_r"]) > 0, demo_weeks_match=None)
    OUT.write_text(json.dumps(res, indent=1, default=float)); print(json.dumps({k: res[k] for k in ("bot", "trades", "avg_r", "gate")}, default=str))
    print("walk-forward", {k: w[k] for k in ("first_half_r", "second_half_r", "last_2y_r", "years_positive", "years")})
    print("monte carlo", res["monte_carlo"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
