"""A630: the judge. Fixed tests and pass marks, written on 25 Dec 2026 before any result. The loop cannot change them:
this file lives in main, the loop only writes to the branch gold-learn, and tests/test_learn.py holds this file's fingerprint.

Look 1, "learning years" 2010-2017: any number of ideas, every one counted. What a paper or a free model gets to hear back
comes from these years only.
Look 2, "unseen years" 2018-2024: each rule gets ONE look, never a second with other numbers. The pass mark rises with every
look: the chance of the result by luck must be under 10% divided by the number of looks so far (Bonferroni). At most
MAX_LOOKS_DAY looks a day, so luck is not bought with speed.
Weak check 2025 to Dec 2026: must not lose. Everything on double costs, with Akhil's rule, one trade at a time."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import rules as R
from . import spec as S
from .market import Market

LEARN, UNSEEN, WEAK = (2010, 2017), (2018, 2024), (2025, 2026)
MARKS = {
    "learn": dict(trades=150, pf=1.10, good_years=5, beats=95, t_read=2.0, t_mixed=4.0, near=0.60),
    "unseen": dict(trades=100, pf=1.10, good_years=5, beats=95, luck=0.10, drop_r=25.0, near=0.60),
    "watch_luck": 0.05,                                  # good, but not good enough for so many tries: shadow run only
    "copies": 100,
}
MAX_LOOKS_DAY = 5


def part(t: pd.DataFrame, years) -> pd.DataFrame:
    y = pd.DatetimeIndex(t.t_in).year; return t[(y >= years[0]) & (y <= years[1])]


def weekly(t: pd.DataFrame, years) -> np.ndarray:
    if not len(t):
        return np.zeros(1)
    s = pd.Series(t.r.values, index=pd.DatetimeIndex(t.t_out)).resample("W").sum()
    return s.reindex(pd.date_range(f"{years[0]}-01-01", f"{years[1]}-12-31", freq="W").union(s.index), fill_value=0.0).values


def numbers(t: pd.DataFrame, years) -> dict:
    """Plain results of one period, losers included."""
    t = part(t, years); r = t.r.values; n = len(r)
    if n == 0:
        return dict(trades=0, net_r=0.0, pf=0.0, winners=0, losers=0, good_years=0, drop_r=0.0, t=0.0, mean_r=0.0)
    w = weekly(t, years); eq = np.r_[0, np.cumsum(t.sort_values("t_out").r.values)]; up, dn = r[r > 0].sum(), -r[r < 0].sum()
    by = pd.Series(r, index=pd.DatetimeIndex(t.t_in).year).groupby(level=0).sum()
    return dict(trades=n, net_r=round(float(r.sum()), 1), mean_r=round(float(r.mean()), 4), pf=round(float(up / dn), 2) if dn > 0 else 9.99, winners=int((r > 0).sum()),
                losers=int((r < 0).sum()), good_years=int((by > 0).sum()), drop_r=round(float((np.maximum.accumulate(eq) - eq).max()), 1),
                t=round(float(w.mean() / (w.std() / np.sqrt(len(w)))), 2) if w.std() > 0 else 0.0)


def luck(w: np.ndarray, draws=20000, seed=11) -> float:
    """Chance of a result this good if the rule had no edge: weekly sums, centred, redrawn 20,000 times (studentised)."""
    n = len(w); sd = w.std()
    if n < 50 or sd == 0:
        return 1.0
    t0 = w.mean() / (sd / np.sqrt(n)); z = w - w.mean(); rng = np.random.default_rng(seed); hit = 0
    for _ in range(draws // 1000):
        x = z[rng.integers(0, n, (1000, n))]; hit += int((x.mean(1) / (np.maximum(x.std(1), 1e-12) / np.sqrt(n)) >= t0).sum())
    return (hit + 1) / (draws + 1)


def random_copies(m: Market, s: dict, t: pd.DataFrame, copies=None, seed=5) -> np.ndarray:
    """Mean R of copies that enter the same side at the same minute of the day on random days of the same year, with the same
    stop rule, lock and holding time. A rule that cannot beat these only rode the trend or the clock."""
    copies = copies or MARKS["copies"]; rng = np.random.default_rng(seed); b = m.bars(s["tf"]); n = len(m.idx)
    day = pd.DatetimeIndex(t.t_in).normalize(); minute = (pd.DatetimeIndex(t.t_in) - day).values; yr = pd.DatetimeIndex(t.t_in).year.values
    days = pd.DatetimeIndex(np.unique(m.idx.values.astype("datetime64[D]"))); by = {y: days[days.year == y].values.astype("datetime64[ns]") for y in np.unique(yr)}
    hold = t.x.values - t.a.values; out = np.full(copies, np.nan)
    for q in range(copies):
        when = np.array([by[y][rng.integers(len(by[y]))] for y in yr]) + minute; a = np.searchsorted(m.idx.values, when, "left")
        ok = a < n - 1; ok[ok] &= (m.idx.values[a[ok]] - when[ok]) <= np.timedelta64(60, "m"); j = np.searchsorted(b.end.values, when, "right") - 1
        ok &= j >= 20; risk = s["stop_atr"] * b.atr.values[np.maximum(j, 0)]; ok &= np.isfinite(risk) & (risk > 0.3)
        c = pd.DataFrame(dict(bar=j, side=t.side.values, a=a, x=np.minimum(a + hold, n), risk=risk))[ok]
        out[q] = R.trades(m, s, True, c, one=False).r.mean() if len(c) else np.nan
    return out


def near(m: Market, s: dict, years) -> float:
    """Share of the rules one step away that also make money after double costs."""
    v = [numbers(R.trades(m, q), years)["net_r"] > 0 for q in S.neighbours(s)]; return round(float(np.mean(v)), 2) if v else 1.0


def look1(m: Market, s: dict, read: bool, t: pd.DataFrame | None = None) -> dict:
    """The learning years. Cheap checks first; the two slow ones only when those hold."""
    k = MARKS["learn"]; t = part(R.trades(m, s) if t is None else t, LEARN); v = numbers(t, LEARN); why = []
    if v["trades"] < k["trades"]: why.append("too few trades")
    if v["net_r"] <= 0: why.append("loses after costs")
    elif v["pf"] < k["pf"]: why.append("wins too small for its losses")
    if v["good_years"] < k["good_years"]: why.append("too many losing years")
    if v["t"] < (k["t_read"] if read else k["t_mixed"]): why.append("could be luck")
    if not why:
        v["beats"] = int((np.nan_to_num(random_copies(m, s, t), nan=9e9) < t.r.mean()).sum())
        if v["beats"] < k["beats"]: why.append("random entries do as well")
    if not why:
        v["near"] = near(m, s, LEARN)
        if v["near"] < k["near"]: why.append("breaks when one number moves a step")
    return dict(v, passed=not why, why="; ".join(why))


def look2(m: Market, s: dict, looks: int) -> dict:
    """The one look at the unseen years. looks counts this one. verdict: pass, watch (shadow only) or fail."""
    k = MARKS["unseen"]; full = R.trades(m, s); t = part(full, UNSEEN); v = numbers(t, UNSEEN); w = numbers(full, WEAK); why = []
    if v["trades"] < k["trades"]: why.append("too few trades")
    if v["net_r"] <= 0: why.append("loses after costs")
    elif v["pf"] < k["pf"]: why.append("wins too small for its losses")
    if v["good_years"] < k["good_years"]: why.append("too many losing years")
    if v["drop_r"] > k["drop_r"]: why.append("worst losing stretch too deep")
    if w["net_r"] < 0: why.append("loses in 2025-2026")
    v["luck"] = luck(weekly(t, UNSEEN)); v["pass_mark"] = k["luck"] / max(1, looks); v["weak"] = w
    if not why:
        v["beats"] = int((np.nan_to_num(random_copies(m, s, t), nan=9e9) < t.r.mean()).sum()); v["near"] = near(m, s, UNSEEN)
        if v["beats"] < k["beats"]: why.append("random entries do as well")
        if v["near"] < k["near"]: why.append("breaks when one number moves a step")
    verdict = "fail" if why or v["luck"] > MARKS["watch_luck"] else "pass" if v["luck"] <= v["pass_mark"] else "watch"
    if verdict != "pass" and not why: why.append("could be luck" if verdict == "fail" else f"good, but not enough for {looks} tries")
    return dict(v, verdict=verdict, why="; ".join(why))
