"""Reel options quiz (18 Dec 2026): the five cards checked with numbers, and three card ideas tried on the gold bot.

Rules written before the results: research/reel-options-quiz-2026-12-18.md (trials T0050-T0055).
  --maths            Part A: Black-Scholes and simulations, no market data (runs anywhere).
  --market OUT       Part C: real prices from yfinance (GVZ, VIX, sector ETFs); GitHub runner.
  --bot M1 OUT       Part B: v1.7 trade list vs the six pre-registered filters; GitHub runner, OANDA 1-minute gold.
Research only, not investment advice. The running bot is not touched."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

R = 0.05


def bs(s, k, t, v, r=R, kind="call"):
    """Black-Scholes price, delta, gamma, vega (per 1 vol point = 0.01) for a non-dividend stock."""
    d1 = (math.log(s / k) + (r + v * v / 2) * t) / (v * math.sqrt(t)); d2 = d1 - v * math.sqrt(t)
    if kind == "call":
        price, delta = s * norm.cdf(d1) - k * math.exp(-r * t) * norm.cdf(d2), norm.cdf(d1)
    else:
        price, delta = k * math.exp(-r * t) * norm.cdf(-d2) - s * norm.cdf(-d1), norm.cdf(d1) - 1
    return dict(price=price, delta=delta, gamma=norm.pdf(d1) / (s * v * math.sqrt(t)), vega=s * norm.pdf(d1) * math.sqrt(t) / 100)


def iv_rank(cur, lo, hi):
    return (cur - lo) / (hi - lo)


def iv_percentile(history, cur):
    return float((np.asarray(history) < cur).mean())


def q1_iv_rank():
    rank = iv_rank(45, 15, 55)
    hist = np.r_[np.full(240, 18.0), [55.0], np.full(11, 20.0)]   # a calm year with one spike to 55
    return dict(card_rank=round(rank, 4), card_says=0.75, skew_example=dict(cur=30, rank=round(iv_rank(30, 18, 55), 3),
                percentile=round(iv_percentile(hist, 30), 3)))


def q2_gamma():
    g = {d: bs(100, 100, d / 365, 0.20)["gamma"] for d in (45, 21, 14, 7, 1)}
    loss, dshift = {}, {}
    for d in (45, 21, 7):   # short ATM put, stock drops 3% overnight (one day passes), IV unchanged
        a = bs(100, 100, d / 365, 0.20, kind="put"); b = bs(97, 100, (d - 1) / 365, 0.20, kind="put")
        loss[d] = round((b["price"] - a["price"]) * 100, 2)   # per 100-share contract, positive = seller loses
        dshift[d] = round(b["delta"] - a["delta"], 3)          # how far the delta jumped: the seller's position "flips"
    return dict(gamma={k: round(v, 4) for k, v in g.items()}, ratio_7_vs_45=round(g[7] / g[45], 2),
                theory_sqrt=round(math.sqrt(45 / 7), 2), seller_loss_3pct_drop_usd=loss, put_delta_jump_3pct_drop=dshift)


def q3_delta_hedge(paths=20_000, seed=7):
    """Short one 30-day call at a strike where delta is ~0.40; GBM with realised vol = implied vol."""
    s0, v, t, n = 100.0, 0.20, 30 / 365, 30
    k = next(k for k in np.arange(100, 120, 0.05) if bs(s0, k, t, v)["delta"] <= 0.40)
    c0 = bs(s0, k, t, v)
    rng = np.random.default_rng(seed); dt = t / n
    z = rng.standard_normal((paths, n))
    s = s0 * np.exp(np.cumsum((R - v * v / 2) * dt + v * math.sqrt(dt) * z, axis=1)); s = np.c_[np.full(paths, s0), s]
    payoff = np.maximum(s[:, -1] - k, 0)
    naked = c0["price"] * math.exp(R * t) - payoff
    cash = c0["price"] - c0["delta"] * s0; sh = c0["delta"]
    for i in range(1, n):
        tl = t - i * dt
        d1 = (np.log(s[:, i] / k) + (R + v * v / 2) * tl) / (v * math.sqrt(tl)); new = norm.cdf(d1)
        cash = cash * math.exp(R * dt) - (new - sh) * s[:, i]; sh = new
    hedged = cash * math.exp(R * dt) + sh * s[:, -1] - payoff
    return dict(strike=round(float(k), 2), delta=round(c0["delta"], 3), shares_per_contract=round(c0["delta"] * 100),
                naked=dict(mean=round(float(naked.mean()) * 100, 1), sd=round(float(naked.std()) * 100, 1), worst=round(float(naked.min()) * 100, 1)),
                hedged=dict(mean=round(float(hedged.mean()) * 100, 1), sd=round(float(hedged.std()) * 100, 1), worst=round(float(hedged.min()) * 100, 1)),
                sd_cut_pct=round(float(1 - hedged.std() / naked.std()) * 100, 1))


def q4_iv_crush():
    """Card: vega -0.10, a 40-point IV drop strips $4.00. And the 120% -> 45% earnings example."""
    vega_card = 0.10 * 40
    t = 7 / 365   # a weekly straddle bought/sold the day before earnings, valued the day after
    pre = bs(100, 100, t, 1.20)["price"] + bs(100, 100, t, 1.20, kind="put")["price"]
    post0 = bs(100, 100, t - 1 / 365, 0.45)["price"] + bs(100, 100, t - 1 / 365, 0.45, kind="put")["price"]
    v_pre = 2 * bs(100, 100, t, 1.20)["vega"]
    linear = v_pre * 75
    moves = {}
    for m in (0, 5, 10, 15, 20):
        s = 100 * (1 + m / 100)
        moves[m] = round(pre - (bs(s, 100, t - 1 / 365, 0.45)["price"] + bs(s, 100, t - 1 / 365, 0.45, kind="put")["price"]), 2)
    be = next(m / 10 for m in range(0, 400) if pre - (bs(100 * (1 + m / 1000), 100, t - 1 / 365, 0.45)["price"]
                                                    + bs(100 * (1 + m / 1000), 100, t - 1 / 365, 0.45, kind="put")["price"]) <= 0)
    return dict(card_vega_x_points=vega_card, straddle_pre=round(pre, 2), straddle_post_no_move=round(post0, 2),
                seller_gain_no_move=round(pre - post0, 2), vega_linear_estimate=round(linear, 2),
                seller_gain_by_move_pct=moves, seller_breakeven_move_pct=be)


def maths():
    return dict(q1_iv_rank=q1_iv_rank(), q2_gamma=q2_gamma(), q3_delta_hedge=q3_delta_hedge(), q4_iv_crush=q4_iv_crush())


# ---------- Part C: real prices ----------
def _yf(tickers, start):
    import yfinance as yf
    d = yf.download(tickers, start=start, auto_adjust=True, progress=False)["Close"]
    return d if isinstance(d, pd.DataFrame) else d.to_frame(tickers)


def rank_pct(s: pd.Series, w=252):
    lo, hi = s.rolling(w).min(), s.rolling(w).max()
    rank = (s - lo) / (hi - lo)
    pct = s.rolling(w).apply(lambda x: (x[:-1] < x[-1]).mean(), raw=True)
    return rank, pct


def market():
    out = {}
    v = _yf(["^GVZ", "^VIX"], "2008-01-01").dropna(how="all")
    for c in v.columns:
        s = v[c].dropna(); rk, pc = rank_pct(s)
        out[c] = dict(date=str(s.index[-1].date()), iv=round(float(s.iloc[-1]), 2), lo_52w=round(float(s.iloc[-252:].min()), 2),
                      hi_52w=round(float(s.iloc[-252:].max()), 2), iv_rank=round(float(rk.iloc[-1]), 3), iv_percentile=round(float(pc.iloc[-1]), 3))
    px = _yf(["XLK", "XLE", "XLF", "XLU", "TLT", "GLD", "SPY"], "2007-01-01").dropna()
    ret = px.pct_change().dropna()
    stocks = ["XLK", "XLE", "XLF", "XLU"]
    windows = {"calm 2019": ("2019-01-01", "2019-12-31"), "crash 2008-10/11": ("2008-09-15", "2008-11-30"),
               "crash covid 2020": ("2020-02-20", "2020-04-01"), "bear 2022": ("2022-01-01", "2022-10-15")}

    def avg_corr(r, cols):
        c = r[cols].corr().values; return round(float(c[np.triu_indices(len(cols), 1)].mean()), 3)

    for name, (a, b) in windows.items():
        r = ret.loc[a:b]
        out["corr " + name] = dict(days=len(r), stock_sectors=avg_corr(r, stocks), sectors_vs_tlt=round(float(r[stocks].corrwith(r.TLT).mean()), 3),
                                   gold_vs_spy=round(float(r.GLD.corr(r.SPY)), 3),
                                   total_return_pct={c: round(float((1 + r[c]).prod() - 1) * 100, 1) for c in stocks + ["TLT", "GLD"]})
    return out


# ---------- Part B: the gold bot ----------
def daily_inputs():
    """Per calendar date d: values known at the close of d (used for trades on server days after d)."""
    d = _yf(["^GVZ", "^GSPC"], "2014-01-01")
    g = d["^GVZ"].dropna(); rk, _ = rank_pct(g)
    gold = _yf(["GC=F"], "2014-01-01")["GC=F"].dropna()
    spx = d["^GSPC"].dropna()
    r = pd.concat([gold.pct_change(), spx.pct_change()], axis=1, keys=["g", "s"]).dropna()
    corr = r.g.rolling(20).corr(r.s)
    off = 1 - spx / spx.rolling(20).max()
    x = pd.concat(dict(gvz_rank=rk, corr20=corr, spx_off=off), axis=1)
    x.index = pd.DatetimeIndex(x.index).tz_localize(None).normalize()
    return x


def attach(t: pd.DataFrame, x: pd.DataFrame) -> pd.DataFrame:
    """Value from the last date strictly before the trade's server date (no look-ahead)."""
    day = t.t_in.dt.tz_localize(None).dt.normalize() if t.t_in.dt.tz is not None else t.t_in.dt.normalize()
    pos = np.searchsorted(x.index.values, day.values, "left") - 1
    v = x.iloc[np.maximum(pos, 0)].reset_index(drop=True); v.loc[pos < 0, :] = np.nan
    return pd.concat([t.reset_index(drop=True), v], axis=1)


def bot(path, out_dir):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import all_tf_v16 as A
    import live_gates as L
    import new_families as N
    import quick_exits_v15 as Q
    import stack_hours_v17 as V

    m = L.load(path); ev = V.events_file(m)
    base = Q.v15_entries(m); upper = base[~base.name.isin(Q.LOWER)]; sigs = V.lower_signals(m)

    def v17(news_min=L.NEWS_MIN):
        gs, ge = L.gates(m, events_csv=ev, extended=True, news_min=news_min); closed = N.closed_mask(m, gs, ge)
        low = V.lower_list(m, closed, sigs, 2, 23); low = low[low.t_in.dt.year >= Q.FIRST]
        return pd.concat([upper, low[upper.columns.intersection(low.columns)]], ignore_index=True).sort_values("t_in").reset_index(drop=True)

    def run(t, keep=None):
        if keep is not None:
            t = t[keep.values].reset_index(drop=True)
        a = A.account(t, None, False, False); res = {}
        for name, start in (("2016_on", "2016-01-01"), ("2025_on", "2025-01-01")):
            s = a[a.t_in >= pd.Timestamp(start)]
            res[name] = {k: A.score(s)[k] for k in ("trades", "win", "usd", "max_dd", "worst_day")}
        return res

    t = v17(); x = daily_inputs(); tx = attach(t, x)
    res = {"inputs_coverage": dict(gvz=round(float(tx.gvz_rank.notna().mean()), 3), corr=round(float(tx.corr20.notna().mean()), 3)),
           "v1.7": run(t)}
    res["T0050 F1-high gvz rank >= 0.8"] = run(t, ~(tx.gvz_rank >= 0.8))
    res["T0051 F1-low gvz rank <= 0.2"] = run(t, ~(tx.gvz_rank <= 0.2))
    res["T0052 F2-0 no news window"] = run(v17(0))
    res["T0053 F2-240 news window 240"] = run(v17(240))
    res["T0054 F3-crash corr>=0.5 & spx -7%"] = run(t, ~((tx.corr20 >= 0.5) & (tx.spx_off >= 0.07)))
    res["T0055 F3-corr corr>=0.5"] = run(t, ~(tx.corr20 >= 0.5))
    b = res["v1.7"]
    for k, r in res.items():
        if k.startswith("T00"):
            r["passes"] = all(r[p]["usd"] > b[p]["usd"] and r[p]["max_dd"] <= b[p]["max_dd"] for p in ("2016_on", "2025_on"))
    return res


def main(argv):
    out = Path(argv[-1]) if len(argv) > 1 and argv[0] != "--maths" else None
    if argv[0] == "--maths":
        res = maths()
    elif argv[0] == "--market":
        res = market()
    else:
        res = bot(argv[1], argv[2]); out = Path(argv[2])
    text = json.dumps(res, indent=1, default=str); print(text)
    if out:
        out.mkdir(parents=True, exist_ok=True); (out / f"reel-options-quiz{argv[0].replace('--', '-')}.json").write_text(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
