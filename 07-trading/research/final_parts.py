"""A562 pieces that need only numpy/pandas (tests/test_final_parts.py): costs, swap, account stats, Monte Carlo, and the
never-run daily ideas (Critical Trading playlist, Turtle) on gold's daily bars. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
AGG = {"open": "first", "high": "max", "low": "min", "close": "last"}

SWAP_PER_LOT_NIGHT = 50.0
CFD_FIN = 0.03


def money(d, extra=0.20, spread_add=0.0, swap=0.0, swap_long=None, swap_short=None):
    """Profit after costs of an account frame: `extra` slippage per trade on top of the replay's $0.20 spread, a wider
    spread, and swap per lot per night held (one figure, or swap_long / swap_short by the trade's side, in $ per lot)."""
    nights = (d.t_out.dt.normalize() - d.t_in.dt.normalize()).dt.days.clip(lower=0)
    sw = swap if swap_long is None else np.where(d.side.values > 0, swap_long, swap_short)
    u = d.usd - (extra + spread_add) * d.lot * 100.0 - sw * nights * d.lot
    return u


def stats(d, u):
    s = u.groupby(d.t_out.dt.normalize()).sum(); eq = u.loc[d.sort_values("t_out").index].cumsum()
    yrs = max((d.t_in.max() - d.t_in.min()).days / 365.25, 0.1)
    return dict(trades=int(len(d)), profit=round(float(u.sum()), 0), per_year=round(float(u.sum() / yrs), 0), win=round(float((u > 0).mean()), 3),
                max_dd=round(float((eq.cummax() - eq).max()), 0), green_days=round(float((s > 0).mean()), 4), worst_day=round(float(s.min()), 0),
                trades_per_day=round(len(d) / max(len(pd.bdate_range(d.t_in.min(), d.t_in.max())), 1), 2),
                nights_held_avg=round(float((d.t_out.dt.normalize() - d.t_in.dt.normalize()).dt.days.mean()), 2))


def monte_carlo(d, u, sims=5000, block=20, seed=62):
    s = u.groupby(d.t_out.dt.normalize()).sum()
    days = pd.bdate_range(s.index.min(), s.index.max()); x = s.reindex(days, fill_value=0.0).values
    rng = np.random.default_rng(seed); n = len(x); prof = np.empty(sims); dd = np.empty(sims)
    for k in range(sims):
        starts = rng.integers(0, n - block, 252 // block + 1); path = np.concatenate([x[a:a + block] for a in starts])[:252]
        eq = np.cumsum(path); prof[k] = eq[-1]; dd[k] = float(np.max(np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]))
    q = lambda a, p: round(float(np.percentile(a, p)), 0)  # noqa: E731
    return dict(year_profit_p5=q(prof, 5), year_profit_p50=q(prof, 50), year_profit_p95=q(prof, 95), chance_losing_year=round(float((prof < 0).mean()), 3),
                worst_drop_p50=q(dd, 50), worst_drop_p95=q(dd, 95), chance_drop_over_2000=round(float((dd > 2000).mean()), 3))


def gold_daily_ideas(m):
    import a249_playlist as P
    d1 = m.resample("1D").agg(AGG).dropna(); d1 = d1[d1.index >= "2009-02-01"]
    per_side = 0.20 / float(d1.close.median())                                   # $0.40 a round trip at the median price
    P.costs.delivery_side_rates = lambda: (per_side, per_side); P.costs.rate = lambda k: 0.0
    base_run = P.run_long_flat

    def run_fin(close, w, **kw):                                                  # + 3% a year financing while held
        r, held, n = base_run(close, w, **kw); return r - held * CFD_FIN / 252, held, n
    P.run_long_flat = run_fin

    def turtle(df, p):
        hi, lo = df.high.rolling(p["in"]).max().shift(), df.low.rolling(p["out"]).min().shift()
        a = P.atr(df, 20); w = pd.Series(0.0, index=df.index); on = False; stop = 0.0
        for k in range(len(df)):
            c = df.close.iat[k]
            if not on and c > hi.iat[k] and not np.isnan(a.iat[k]):
                on, stop = True, c - 2 * a.iat[k]
            elif on and (c < lo.iat[k] or c < stop):
                on = False
            w.iat[k] = 1.0 if on else 0.0
        return w
    P.IDEAS["turtle"] = {"video": "Revelio Turtle (14 Nov)", "fn": turtle, "grid": [{"in": 20, "out": 10}, {"in": 55, "out": 20}]}
    from src.stress import verdict
    out = {}
    for name in P.IDEAS:
        try:
            rep = P.run_idea(name, {"XAUUSD": d1})
            ok, why = verdict(rep); b = rep["best"]
            out[name] = dict(best=b["variant"], train_sharpe=round(b["train_sharpe"], 2), holdout=round(b["holdout_total"], 4),
                             vs_random_pct=round(rep["best_vs_random_pct"], 0), pbo=round(rep["pbo"], 2), dsr=round(rep["dsr_best"], 2), passes=bool(ok))
        except Exception as x:                                                    # a rule that cannot run on gold is reported, not hidden
            out[name] = dict(error=str(x)[:200], passes=False)
        print("IDEA", name, json.dumps(out[name], default=str), flush=True)
    return out
