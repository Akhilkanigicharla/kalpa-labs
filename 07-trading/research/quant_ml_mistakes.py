"""A564 wave 2: learn from the bot's own past trades (23 Dec 2026, Akhil: "take experience from our past trades how our
brain think ... how market went wrong from that do analysis and try to build self improving brain from mistakes").

  memory(t)    inputs from the bot's OWN closed trades before each entry (never the trade itself or ones still open):
               the last 20 trades of the same setup (average R, win share), the last 20 of the same setup in the same
               session, and the account's last 10 trades; so the model can learn which setups are in a losing patch.
  mistakes(t)  where the trade list lost money, by setup, session, volatility regime, news nearness, timeframe trend
               agreement, H1 FVG in the way, Asian-range position and side; R sum, trades, win share, so each repeated
               mistake becomes a named row.
  journal(...) the mistakes journal (markdown) the advisory desk reads before each trade; rewritten every weekly run.
Research only, not investment advice."""
from __future__ import annotations

import numpy as np
import pandas as pd

MEM = ["mem_setup_r20", "mem_setup_win20", "mem_setup_sess_r20", "mem_acct_r10"]


def _sess(t: pd.DataFrame) -> np.ndarray:
    h = pd.DatetimeIndex(t.t_in).hour
    return np.select([(h >= 1) & (h < 9), (h >= 9) & (h < 15), (h >= 15) & (h < 19)], ["asia", "london", "overlap"], "ny_late")


def _rolling_closed(tin, tout, r, groups, n):
    """For each trade i: mean R and win share of the last n trades of its group that CLOSED before trade i opened."""
    out_r = np.full(len(tin), np.nan); out_w = np.full(len(tin), np.nan)
    for g in pd.unique(groups):
        ix = np.flatnonzero(groups == g)
        oc = ix[np.argsort(tout[ix], kind="mergesort")]                    # this group's trades by close time
        ct = tout[oc]; cr = r[oc]; cum = np.r_[0.0, np.cumsum(cr)]; cw = np.r_[0, np.cumsum(cr > 0)]
        k = np.searchsorted(ct, tin[ix], "left")                            # closed strictly before entry
        lo = np.maximum(k - n, 0); cnt = k - lo
        with np.errstate(invalid="ignore", divide="ignore"):
            out_r[ix] = np.where(cnt >= 5, (cum[k] - cum[lo]) / cnt, np.nan); out_w[ix] = np.where(cnt >= 5, (cw[k] - cw[lo]) / cnt, np.nan)
    return out_r, out_w


def memory(t: pd.DataFrame) -> pd.DataFrame:
    t = t.copy(); tin = t.t_in.values; tout = t.t_out.values; r = t.r_stress.values.astype(float); nm = t.name.astype(str).values
    t["mem_setup_r20"], t["mem_setup_win20"] = _rolling_closed(tin, tout, r, nm, 20)
    t["mem_setup_sess_r20"], _ = _rolling_closed(tin, tout, r, np.char.add(nm.astype(str), _sess(t).astype(str)), 20)
    t["mem_acct_r10"], _ = _rolling_closed(tin, tout, r, np.zeros(len(t), int), 10)
    return t


def lenses(d: pd.DataFrame) -> dict:
    """Each trade's value under every lens (what was true at entry)."""
    lens = {"setup": d.name.astype(str), "session": pd.Series(_sess(d), index=d.index), "side": np.where(d.side > 0, "buy", "sell")}
    if "vol_rank250" in d:
        lens["volatility"] = pd.cut(d.vol_rank250, [-0.01, 0.33, 0.66, 1.01], labels=["calm", "normal", "wild"]).astype(str)
    if "cal_h_to_next" in d:
        lens["news"] = np.where(d.cal_h_to_next < 2, "under 2h before news", np.where(d.cal_h_since < 2, "under 2h after news", "no news near"))
    if "ema_align" in d:
        lens["EMA 9/21/50 on 4 timeframes"] = pd.cut(d.ema_align, [-13, -4, 3, 13], labels=["mostly against", "mixed", "mostly with"]).astype(str)
    if "fvg_block" in d:
        lens["H1 FVG in the way"] = np.where(d.fvg_block > 0, "yes", "no")
    if "asia_break" in d:
        lens["Asian range"] = np.select([d.asia_break > 0, d.asia_break < 0], ["broken with trade", "broken against trade"], "inside")
    if "td_h4_bos" in d:
        lens["4H structure"] = np.select([d.td_h4_bos > 0, d.td_h4_bos < 0], ["with trade", "against trade"], "none")
    return {k: np.asarray(v).astype(str) for k, v in lens.items()}


def mistakes(t: pd.DataFrame, usd: pd.Series | None = None) -> pd.DataFrame:
    """One row per (lens, value): trades, R sum, win share, $ if given; worst first. Uses 2017+ trades."""
    d = t[t.t_in >= "2017-01-01"].copy(); d["usd_"] = usd.reindex(d.index).values if usd is not None else np.nan
    lens = lenses(d); rows = []
    for ln, v in lens.items():
        g = d.groupby(pd.Series(np.asarray(v), index=d.index))
        for k, x in g:
            rows.append(dict(lens=ln, value=str(k), trades=len(x), r_sum=round(float(x.r_stress.sum()), 1),
                             r_avg=round(float(x.r_stress.mean()), 3), win=round(float((x.r_stress > 0).mean()), 3),
                             usd=round(float(x.usd_.sum()), 0) if x.usd_.notna().any() else None))
    return pd.DataFrame(rows).sort_values("r_sum").reset_index(drop=True)


def mistake_rules_wf(t: pd.DataFrame, folds, min_trades: int = 200, worst_r: float = -20.0):
    """The self-improving loop, tested honestly: before each test quarter, read the mistakes of trades CLOSED before it
    (purged), and avoid any (lens, value) with at least `min_trades` trades, average R below 0 and R total below
    `worst_r`. Returns (skip multiplier, half-size multiplier, rules used per quarter)."""
    L = lenses(t); r = t.r_stress.values; skip = np.ones(len(t)); half = np.ones(len(t)); used = {}
    for qs, tr, te in folds:
        bad = []
        for ln, v in L.items():
            s = pd.DataFrame(dict(v=v[tr], r=r[tr])).groupby("v").r.agg(["count", "mean", "sum"])
            bad += [(ln, k) for k, x in s.iterrows() if x["count"] >= min_trades and x["mean"] < 0 and x["sum"] < worst_r]
        hit = np.zeros(len(te), bool)
        for ln, k in bad:
            hit |= L[ln][te] == k
        skip[te[hit]] = 0.0; half[te[hit]] = 0.5; used[str(qs.date())] = [f"{a}: {b}" for a, b in bad]
    return skip, half, used


def journal(mk: pd.DataFrame, when: str, n: int = 12) -> str:
    bad = mk[(mk.trades >= 100) & (mk.r_avg < 0)].head(n); good = mk[mk.trades >= 100].sort_values("r_sum", ascending=False).head(6)
    lines = [f"# Gold brain mistakes journal ({when})", "", "Written by research/quant_ml_mistakes.py from v2.0's trades since 2017 "
             "(replay, stress costs). The advisory desk reads it before each trade; a change to the bot needs Akhil's yes.", "",
             "## Where the brain loses (100+ trades, average R below 0)", "", "| Lens | When | Trades | Win | Avg R | R total |", "|---|---|---|---|---|---|"]
    lines += [f"| {r.lens} | {r.value} | {r.trades} | {r.win:.0%} | {r.r_avg:+.3f} | {r.r_sum:+.1f} |" for r in bad.itertuples()]
    lines += ["", "## Where it earns most", "", "| Lens | When | Trades | Win | Avg R | R total |", "|---|---|---|---|---|---|"]
    lines += [f"| {r.lens} | {r.value} | {r.trades} | {r.win:.0%} | {r.r_avg:+.3f} | {r.r_sum:+.1f} |" for r in good.itertuples()]
    return "\n".join(lines) + "\n"
