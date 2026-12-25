"""A585: turns predictions into exits and sizes, runs the demo's account rules, and applies the choice rule written in
research/gold-quant-brain-2026-12-25.md section 5 before any result. Pure functions; gq_run.py feeds them."""
from __future__ import annotations

from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats as SS

from gq_models import MENU

SEL = (2017, 2024); WEAK = (2025, 2026); N_TRIALS = 250
MENUS = {"R": [0, 1, 2], "F": [0, 1, 2, 3]}                           # positions in MENU: A, C, D / + B
UP, DOWN = 1.5, 0.5


def policy(pred: np.ndarray, menu: list, years: np.ndarray, skip: bool):
    """-> pick (position in MENU, -1 no prediction), size. Thirds from the previous two years' out-of-sample predictions."""
    p = pred[:, menu]; ok = np.isfinite(p).all(axis=1); pick = np.full(len(p), -1); best = np.full(len(p), np.nan); size = np.zeros(len(p))
    pick[ok] = np.array(menu)[p[ok].argmax(axis=1)]; best[ok] = p[ok].max(axis=1)
    for y in np.unique(years[ok]):
        ref = best[ok & (years >= y - 2) & (years < y)]; te = ok & (years == y)
        if len(ref) < 100:
            size[te] = 1.0; continue
        a, b = np.quantile(ref, [1 / 3, 2 / 3]); size[te] = np.where(best[te] >= b, UP, np.where(best[te] < a, DOWN, 1.0))
        if skip:
            size[te & (best < a) & (best < 0)] = 0.0
    return pick, size, best


def daily(acc: pd.DataFrame, y0: int, y1: int) -> pd.Series:
    """Net $ by the day a trade closed, for trades opened in y0..y1."""
    yr = pd.DatetimeIndex(acc.t_in).year; d = acc[(yr >= y0) & (yr <= y1)]
    s = d.groupby(pd.DatetimeIndex(d.t_out).normalize()).usd.sum(); return s.reindex(pd.bdate_range(f"{y0}-01-01", f"{y1}-12-31").union(s.index), fill_value=0.0)


def row(acc: pd.DataFrame, peak, y0: int, y1: int) -> dict:
    yr = pd.DatetimeIndex(acc.t_in).year; k = np.asarray((yr >= y0) & (yr <= y1)); d = acc[k & (acc.why == "").values]; s = d.sort_values("t_out").usd.cumsum().values
    dd = float((np.maximum.accumulate(np.r_[0, s]) - np.r_[0, s]).max()); u = d.usd; g, b = u[u > 0].sum(), -u[u < 0].sum()
    by = u.groupby(pd.DatetimeIndex(d.t_in).year).sum(); dy = daily(acc, y0, y1); pk = np.asarray(peak)[d.index.values]
    return dict(trades=int(len(d)), profit=round(float(u.sum())), worst_drop=round(dd), pf=round(float(g / b), 2) if b > 0 else None,
                win=round(float((u > 0).mean()), 3) if len(d) else None, winners=int((u > 0).sum()), losers=int((u < 0).sum()),
                avg_win=round(float(u[u > 0].mean()), 2) if (u > 0).any() else None, avg_loss=round(float(u[u < 0].mean()), 2) if (u < 0).any() else None,
                worst_trade=round(float(u.min()), 2) if len(d) else None, worst_day=round(float(dy.min())), losing_years=int((by < 0).sum()),
                reached_half_r_then_lost=int(((pk >= 0.5) & (d.r.values < 0)).sum()), per_day=round(len(d) / max(1, len(pd.bdate_range(f"{y0}-01-01", min(pd.Timestamp(f"{y1}-12-31"), acc.t_in.max())))), 2),
                sharpe=round(float(dy.mean() / dy.std() * np.sqrt(252)), 2) if dy.std() > 0 else None, by_year={int(a): round(float(v)) for a, v in by.items()},
                skipped={a: int(v) for a, v in acc.why[k].value_counts().items() if a})


def boot(diff: np.ndarray, block=20, n=5000, seed=7) -> float:
    """Share of circular block-bootstrap draws in which the summed daily difference is above zero."""
    rng = np.random.default_rng(seed); T = len(diff); q = int(np.ceil(T / block)); c = np.r_[0, np.cumsum(np.r_[diff, diff[:block]])]
    st = rng.integers(0, T, (n, q)); return float(((c[st + block] - c[st]).sum(axis=1) > 0).mean())


def pbo(M: np.ndarray, blocks=16) -> float:
    """Bailey et al. CSCV: how often the version best on half the time blocks is below the median on the other half."""
    ix = np.array_split(np.arange(len(M)), blocks); s1 = np.stack([M[i].sum(0) for i in ix]); s2 = np.stack([(M[i] ** 2).sum(0) for i in ix]); nb = np.array([len(i) for i in ix]); bad = tot = 0

    def sr(k):
        n = nb[k].sum(); mu = s1[k].sum(0) / n; sd = np.sqrt(np.maximum(s2[k].sum(0) / n - mu ** 2, 1e-18)); return mu / sd
    for c in combinations(range(blocks), blocks // 2):
        k = np.array(c); o = np.setdiff1d(np.arange(blocks), k); b = int(np.argmax(sr(k))); v = sr(o); tot += 1
        bad += (SS.rankdata(v)[b] / (len(v) + 1)) <= 0.5
    return bad / tot


def dsr(x: np.ndarray, var_sr: float, n=N_TRIALS) -> float:
    sr = x.mean() / x.std(); T = len(x); g3, g4 = SS.skew(x), SS.kurtosis(x, fisher=False); em = 0.5772156649
    sr0 = np.sqrt(var_sr) * ((1 - em) * SS.norm.ppf(1 - 1 / n) + em * SS.norm.ppf(1 - 1 / (n * np.e)))
    return float(SS.norm.cdf((sr - sr0) * np.sqrt(T - 1) / np.sqrt(max(1e-9, 1 - g3 * sr + (g4 - 1) / 4 * sr ** 2))))


def shuffled(pred, group, seed):
    """Predictions dealt out again at random inside each setup and year."""
    rng = np.random.default_rng(seed); o = np.arange(len(pred))
    for g in np.unique(group):
        k = np.flatnonzero(group == g); o[k] = rng.permutation(k)
    return pred[o]


def rules(v: dict, demo: dict, boot_p: float, beat: int, pbo_: float) -> dict:
    yrs = range(SEL[0], SEL[1] + 1); better = sum(v["by_year"].get(y, 0) > demo["by_year"].get(y, 0) for y in yrs)
    c = {"1 more profit than the demo, above zero": v["profit"] > max(0, demo["profit"]), "2 worst drop at most 1.10x": v["worst_drop"] <= 1.10 * demo["worst_drop"],
         "3 better in 5 of 8 years": better >= 5, "4 bootstrap 90%": boot_p >= 0.90, "5 beats 95 of 100 shuffles": beat >= 95, "6 overfitting at most 30%": pbo_ <= 0.30}
    return dict(checks={k: bool(x) for k, x in c.items()}, years_better=int(better), boot=round(boot_p, 3), beats_shuffles=int(beat), passed=bool(all(c.values())))


def choose(passed: dict) -> str | None:
    """Highest profit / worst drop on 2017-2024; menu R wins a tie within 5%."""
    if not passed:
        return None
    score = {k: v["profit"] / max(1, v["worst_drop"]) for k, v in passed.items()}; top = max(score.values())
    near = [k for k, s in score.items() if s >= 0.95 * top]; r = [k for k in near if " R " in f" {k} "]
    return max(r or near, key=lambda k: score[k])


def weak_check(v: dict, demo: dict) -> bool:
    return bool(v["profit"] >= demo["profit"] and v["worst_drop"] <= 1.25 * demo["worst_drop"])


__all__ = ["MENU", "policy", "row", "daily", "boot", "pbo", "dsr", "shuffled", "rules", "choose", "weak_check"]
