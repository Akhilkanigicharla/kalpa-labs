"""A362: winner anatomy. Why do the winning trades win, for our final E8 bot (2y + 21y) and for the two Drive bots
with a positive 2-year result (Fib618, RAJA)? Do their winners coincide with our trades? Can an in-sample rule
improve the bot out of sample?

Pre-registered pass rule and candidate procedure: research/validation/winner-anatomy-2026-12-03.md (section 0,
written before any candidate was tested). Every feature is causal: it uses only H1 bars that closed at or before
the entry bar's open (tests/test_winner_anatomy.py checks this by truncating the data).

Reuses, unchanged: validation/final_e8.py settings (via derisk_windows / video_tweaks), ea_mix_backtest.portfolio,
btc_test.trades (21y harness), drive_bots_standalone (Fib618, RAJA). Research only, not investment advice.
Usage (from 07-trading):  python3 research/winner_anatomy.py [anatomy|drive|candidates|all]"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation")); sys.path.insert(0, str(HERE.parent))
import ea_msnr_gold as m  # noqa: E402

OUT = HERE.parent / "reports" / "winner-anatomy-2026-12-03.json"
START, RISK = 10_000.0, 0.003
IST = pd.Timedelta(hours=5, minutes=30)
ATR_CUTS = (0.8, 1.25)          # ATR regime: H1 ATR14 / median of the previous 500 bars
MSNR_CUTS = (0.25, 1.0)         # entry distance to the nearest same-side MSNR level, in H1 ATR
STOP_CUTS = (0.002, 0.0035, 0.005)   # stop as a fraction of price
STOP_USD_CUTS = (5.0, 8.0, 12.0)
IS_END_21Y = 2014
A360_TRIALS = 31
FEATURES = ["strategy", "family", "side", "session", "hour_block", "weekday", "atr_regime", "h4_trend", "d1_trend",
            "msnr_dist", "stop_band", "news_day", "prev_same"]
RANGE_FEATURES = {"atr_regime": ("atr_ratio", ATR_CUTS, ["low", "mid", "high"]),
                  "msnr_dist": ("msnr_atr", MSNR_CUTS, ["at", "near", "far"]),
                  "stop_band": ("stop_frac", STOP_CUTS, ["tight", "normal", "wide", "very_wide"])}


# ----------------------------------------------------------------- helpers
def atr(d: pd.DataFrame, n: int = 14) -> np.ndarray:
    pc = d.close.shift()
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n, min_periods=n).mean().values


def resample(d, rule):
    return d.resample(rule, label="left", closed="left").agg(
        dict(open="first", high="max", low="min", close="last")).dropna()


def family(strategy: str) -> str:
    s = strategy.lower()
    return "fresh_v" if "fresh_v" in s else "qm" if " qm " in s else "ea" if s.startswith("ea+") else s.split()[0]


def session(h: int) -> str:
    """UTC hour -> session (London 07-12, NY overlap 12-16, NY afternoon 16-21, daily break 21-23, Asia 23-07)."""
    if 7 <= h < 12:
        return "london"
    if 12 <= h < 16:
        return "ny_overlap"
    if 16 <= h < 21:
        return "ny_pm"
    if 21 <= h < 23:
        return "break"
    return "asia"


def bucket(x: float, cuts, names) -> str:
    if not np.isfinite(x):
        return "none"
    for c, nm in zip(cuts, names):
        if x < c:
            return nm
    return names[-1]


def srv_to_utc(t) -> pd.DatetimeIndex:
    """MT5 gold server time (New York + 7 h) -> UTC (naive)."""
    ny = pd.DatetimeIndex(t) - pd.Timedelta("7h")
    u = ny.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
    u = u.tz_convert("UTC").tz_localize(None)
    return pd.DatetimeIndex(np.where(u.isna(), ny + pd.Timedelta("5h"), u))


def utc_to_srv(t) -> pd.DatetimeIndex:
    ny = pd.DatetimeIndex(t).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    return ny + pd.Timedelta("7h")


def nfp_days(start, end) -> set:
    """21y proxy for news days: the first Friday of each month (US jobs report). The 2y run uses the real list."""
    out = set()
    for mth in pd.period_range(start, end, freq="M"):
        d = mth.start_time
        out.add((d + pd.Timedelta(days=(4 - d.dayofweek) % 7)).date())
    return out


# ----------------------------------------------------------------- causal features
STOP_MULT = {"fresh_v": 1.0, "qm": 1.2, "ea": 0.75}


def features(t: pd.DataFrame, h1: pd.DataFrame, *, utc=None, news: set | None = None, msnr: bool = True,
             min_stop: float = 0.0) -> pd.DataFrame:
    """One row per trade (same index as t). t needs t_in, side, strategy; optional dist (real stop distance $).
    h1 is the H1 frame in the same clock as t.t_in; utc(t_in) -> UTC times (identity when the clock is UTC).
    Uses only bars whose close <= t_in, plus the open of the entry bar itself (known at entry)."""
    t_in = pd.DatetimeIndex(pd.to_datetime(t.t_in))
    side = np.asarray(t.side, dtype=int)
    tu = pd.DatetimeIndex(utc(t_in)) if utc is not None else t_in
    a = atr(h1)
    med = pd.Series(a).rolling(500, min_periods=100).median().shift(1).values
    k = h1.index.searchsorted(t_in, "left") - 1                       # last H1 bar closed by t_in
    ok = k >= 0
    kk = np.clip(k, 0, len(h1) - 1)
    atr_k = np.where(ok, a[kk], np.nan)
    ratio = atr_k / np.where(ok, med[kk], np.nan)
    ki = h1.index.searchsorted(t_in, "left")                          # the entry bar (its open is known)
    e0 = np.where(ki < len(h1), h1.open.values[np.clip(ki, 0, len(h1) - 1)], np.nan)

    def trend(fr_, n, step):
        if len(fr_) == 0:
            return np.zeros(len(t_in))
        ema = fr_.close.ewm(span=n, adjust=False).mean().values
        j = (fr_.index + step).searchsorted(t_in, "right") - 1     # bars closed by t_in
        jj = np.clip(j, 0, len(fr_) - 1)
        return np.where(j >= n, np.sign(fr_.close.values[jj] - ema[jj]), 0.0)

    h4 = resample(h1, "4h")
    d1 = resample(h1, "1D")
    h4s, d1s = trend(h4, 50, pd.Timedelta("4h")), trend(d1, 20, pd.Timedelta("1D"))
    if msnr and len(h4) > 10:
        st = m.msnr_state(h1, h4)
        lvl = np.where(side == 1, st.sup.values[kk], st.res.values[kk])
        lvl = np.where(ok, lvl, np.nan)
        md = np.abs(e0 - lvl) / atr_k
    else:
        md = np.full(len(t_in), np.nan)
    fam = [family(s) for s in t.strategy]
    if "dist" in t and np.isfinite(np.asarray(t["dist"], dtype=float)).all():
        stop = np.asarray(t["dist"], dtype=float)
    else:                                                               # rebuilt like em.stop_dist (timeframe ATR)
        stop = np.full(len(t_in), np.nan)
        for tf in ("1h", "2h", "4h"):
            x = h1 if tf == "1h" else resample(h1, tf)
            ax = atr(x)
            j = (x.index + pd.Timedelta(tf)).searchsorted(t_in, "right") - 1
            sel = np.array([str(s).endswith(tf) or (tf == "1h" and f == "ea") for s, f in zip(t.strategy, fam)])
            jj = np.clip(j, 0, len(x) - 1)
            mult = np.array([STOP_MULT.get(f, 1.0) for f in fam])
            stop = np.where(sel & (j >= 0), ax[jj] * mult, stop)
        stop = np.maximum(stop, min_stop)
    stop_frac = stop / e0
    nd = news or set()
    f = pd.DataFrame(index=t.index)
    f["strategy"] = [_k21(str(s)) for s in t.strategy]
    f["family"] = fam
    f["side"] = np.where(side == 1, "long", "short")
    f["hour_utc"] = tu.hour
    f["hour_ist"] = (tu + IST).hour
    f["hour_srv"] = (t_in.hour if utc is not None else utc_to_srv(t_in).hour)
    f["session"] = [session(h) for h in tu.hour]
    f["hour_block"] = [f"{3 * (h // 3):02d}-{3 * (h // 3) + 3:02d}" for h in tu.hour]
    f["weekday"] = tu.day_name().str[:3]
    f["atr_ratio"] = ratio
    f["atr_regime"] = [bucket(x, ATR_CUTS, ["low", "mid", "high"]) for x in ratio]
    f["h4_trend"] = np.where(h4s * side > 0, "aligned", np.where(h4s * side < 0, "against", "flat"))
    f["d1_trend"] = np.where(d1s * side > 0, "aligned", np.where(d1s * side < 0, "against", "flat"))
    f["msnr_atr"] = md
    f["msnr_dist"] = [bucket(x, MSNR_CUTS, ["at", "near", "far"]) for x in md]
    f["stop_usd"] = stop
    f["stop_usd_band"] = [bucket(x, STOP_USD_CUTS, ["<5", "5-8", "8-12", ">12"]) for x in stop]
    f["stop_frac"] = stop_frac
    f["stop_band"] = [bucket(x, STOP_CUTS, ["tight", "normal", "wide", "very_wide"]) for x in stop_frac]
    f["news_day"] = np.where(pd.Index(tu.date).isin(list(nd)), "news", "normal")
    f["prev_same"] = prev_result(t)
    return f


def prev_result(t: pd.DataFrame, by_strategy: bool = True) -> list:
    """Result of the previous trade (same strategy, or any) that CLOSED at or before this entry."""
    out = ["none"] * len(t)
    pos = {i: n for n, i in enumerate(t.index)}
    groups = t.groupby("strategy") if by_strategy else [("all", t)]
    for _, g in groups:
        g = g.sort_values("t_in", kind="mergesort")
        to = pd.to_datetime(g.t_out).values
        order = np.argsort(to, kind="mergesort")
        to_s, r_s = to[order], np.asarray(g.r.values)[order]
        for idx, ti in zip(g.index, pd.to_datetime(g.t_in).values):
            j = np.searchsorted(to_s, ti, "right") - 1
            if j >= 0:
                out[pos[idx]] = "win" if r_s[j] > 0.05 else "loss" if r_s[j] < -0.05 else "flat"
    return out


# ----------------------------------------------------------------- statistics
def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def bucket_stats(df: pd.DataFrame, col: str, rcol: str = "r", usd: str | None = "usd") -> list[dict]:
    rows = []
    for b_, g in df.groupby(col):
        r = g[rcol].values.astype(float)
        n = len(r)
        w = int((r > 0.05).sum())
        lo, hi = wilson(w, n)
        se = r.std(ddof=1) / np.sqrt(n) if n > 1 else np.nan
        rows.append(dict(bucket=str(b_), n=n, win_rate=round(w / n, 3), wr_ci=[round(lo, 3), round(hi, 3)],
                         avg_r=round(float(r.mean()), 3),
                         r_ci=[round(float(r.mean() - 1.96 * se), 3), round(float(r.mean() + 1.96 * se), 3)],
                         t=round(float(r.mean() / se), 2) if se and np.isfinite(se) and se > 0 else 0.0,
                         usd=round(float(g[usd].sum())) if usd else None))
    return sorted(rows, key=lambda x: -x["n"])


def anatomy(df: pd.DataFrame, cols, rcol="r", usd="usd") -> dict:
    out = {c: bucket_stats(df, c, rcol, usd) for c in cols}
    win, loss = df[df[rcol] > 0.05], df[df[rcol] < -0.05]
    num = {}
    for c in ("atr_ratio", "msnr_atr", "stop_usd", "stop_frac", "hold_h"):
        if c in df:
            num[c] = dict(winners_median=_r(win[c].median()), losers_median=_r(loss[c].median()))
    out["winners_vs_losers_numeric"] = num
    return out


def _r(x, k=4):
    return None if x is None or not np.isfinite(x) else round(float(x), k)


# ----------------------------------------------------------------- overlap with the Drive bots
def overlap(theirs: pd.DataFrame, ours: pd.DataFrame, tol_h: float = 2.0, grid: pd.DatetimeIndex | None = None) -> dict:
    """Share of their trades with one of our trades on the same side within +-tol_h of entry (and same day,
    same side). `grid` (hourly bar times) gives the chance rate: share of random hours with such a trade."""
    tol = np.timedelta64(int(tol_h * 3600), "s")

    def hit(times, sides, by_day=False):
        res = np.zeros(len(times), bool)
        for s in (1, -1):
            o = ours[ours.side == s]
            q = np.where(np.asarray(sides) == s)[0]
            if not len(q) or not len(o):
                continue
            if by_day:
                days = set(pd.to_datetime(o.t_in).dt.normalize().values)
                res[q] = [np.datetime64(pd.Timestamp(times[i]).normalize()) in days for i in q]
                continue
            ot = np.sort(pd.to_datetime(o.t_in).values)
            tq = np.asarray(times)[q].astype("datetime64[ns]")
            j = np.searchsorted(ot, tq)
            lo = np.abs(tq - ot[np.clip(j - 1, 0, len(ot) - 1)])
            hi = np.abs(ot[np.clip(j, 0, len(ot) - 1)] - tq)
            res[q] = np.minimum(lo, hi) <= tol
        return res

    tt = pd.to_datetime(theirs.t_in).values
    h = hit(tt, theirs.side.values)
    hd = hit(tt, theirs.side.values, by_day=True)
    w = theirs.r.values > 0.05
    out = dict(their_trades=int(len(theirs)), their_winners=int(w.sum()),
               winners_coincide_2h=_r(h[w].mean() if w.any() else np.nan, 3),
               losers_coincide_2h=_r(h[~w].mean() if (~w).any() else np.nan, 3),
               winners_same_day_side=_r(hd[w].mean() if w.any() else np.nan, 3),
               their_winner_r_sum=_r(theirs.r.values[w].sum(), 1),
               coincide_winner_r_sum=_r(theirs.r.values[w & h].sum(), 1))
    if grid is not None and len(grid):
        g = np.asarray(grid)
        out["chance_2h"] = _r(np.mean([hit(g, np.full(len(g), s)).mean() for s in (1, -1)]), 3)
    return out


# ----------------------------------------------------------------- candidate rules
def rule_mask(f: pd.DataFrame, rule: dict, scale: float = 1.0) -> np.ndarray:
    """True = the rule DROPS this trade. scale moves a range rule's thresholds (0.75 / 1.25 for the +-25% check)."""
    if rule["kind"] != "drop":
        return np.zeros(len(f), bool)
    feat, val = rule["feature"], rule["value"]
    if feat in RANGE_FEATURES and scale != 1.0:
        col, cuts, names = RANGE_FEATURES[feat]
        cuts = tuple(c * scale for c in cuts)
        lab = np.array([bucket(x, cuts, names) for x in f[col].values])
        return lab == val
    return (f[feat].values == val)


def derive_candidates(is2: pd.DataFrame, is21: pd.DataFrame, w2: dict, w21: dict, n_min: int = 30) -> list[dict]:
    """The pre-registered procedure (md section 0): IS data only."""
    drops = []
    for c in FEATURES:
        a = {x["bucket"]: x for x in bucket_stats(is2, c, "r", None)}
        b = {x["bucket"]: x for x in bucket_stats(is21, c, "r", None)}
        for k in set(a) & set(b):
            if k == "none":
                continue
            x, y = a[k], b[k]
            if x["n"] >= n_min and y["n"] >= n_min and x["avg_r"] < 0 and y["avg_r"] < 0 and x["r_ci"][1] < 0.05:
                drops.append(dict(kind="drop", feature=c, value=k, is2=x, is21=y, score=x["t"] + y["t"]))
    drops = sorted(drops, key=lambda z: z["score"])[:5]
    ups = []
    for s, w in w2.items():
        if w != 0.5 or w21.get(_k21(s), 0) != 0.5:
            continue
        x = [q for q in bucket_stats(is2[is2.strategy == _k21(s)], "strategy", "r", None)]
        y = [q for q in bucket_stats(is21[is21.strategy == _k21(s)], "strategy", "r", None)]
        if x and y and x[0]["r_ci"][0] > 0 and y[0]["r_ci"][0] > 0:
            ups.append(dict(kind="sizeup", feature="strategy", value=s, is2=x[0], is21=y[0], score=-(x[0]["t"] + y[0]["t"])))
    ups = sorted(ups, key=lambda z: z["score"])[:1]
    return drops + ups


def _k21(s: str) -> str:
    return "EA+MSNR 1h" if s.startswith("EA+MSNR") else s


def dsr(dr, n_trials, var_sr):
    """Deflated Sharpe ratio (Bailey & Lopez de Prado 2014), same formula as A360."""
    from scipy import stats as sst
    dr = np.asarray(dr, dtype=float)
    sr = dr.mean() / dr.std()
    T_ = len(dr)
    g3, g4 = sst.skew(dr), sst.kurtosis(dr, fisher=False)
    em_ = 0.5772156649
    sr0 = np.sqrt(var_sr) * ((1 - em_) * sst.norm.ppf(1 - 1 / n_trials) + em_ * sst.norm.ppf(1 - 1 / (n_trials * np.e)))
    z = (sr - sr0) * np.sqrt(T_ - 1) / np.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2)
    return dict(sr_ann=round(float(sr * np.sqrt(252)), 2), sr0_ann=round(float(sr0 * np.sqrt(252)), 2),
                dsr=round(float(sst.norm.cdf(z)), 4))


# ----------------------------------------------------------------- engines (heavy imports only here)
class Two:
    """The final E8 engine on 2y gold, exactly as validation/final_e8.py sets it up."""

    def __init__(self):
        sys.argv = [sys.argv[0], "10000"]
        import derisk_windows as D
        self.D, self.V = D, D.V
        self.fr = D.V.b.frames()
        win, ev = D.windows(self.fr["1h"])
        self.ev = ev
        self.news = {w for w in win if not (w.hour in (20, 21) and w.dayofweek <= 3)
                     or any(abs((w - e).total_seconds()) <= 3 * 3600 for e in ev)}
        h1 = self.fr["1h"]
        self.mid = h1.index[0] + (h1.index[-1] - h1.index[0]) / 2
        self.news_days = {e.date() for e in ev}

    def trades(self, cost_mult=1.0):
        b, em = self.V.b, self.V.em
        b.MSNR_COST, em.e.COST = 0.40 * cost_mult, 0.40 * cost_mult
        try:
            t = self.V.trades(self.fr)
        finally:
            b.MSNR_COST, em.e.COST = 0.40, 0.40
        return t.reset_index(drop=True)            # keep final_e8's order (tie order changes the portfolio path)

    def kw(self, cost_mult=1.0, weights=None, floor=True):
        k = dict(self.V.KW, mix_risk=0.003, gap_budget=0.015, derisk_at=self.news, extra_cost=0.30 * cost_mult)
        if weights is not None:
            k["weights"] = weights
        if not floor:
            k["eq_floor"] = None
        return k

    def run(self, t, kw):
        return self.V.S.run(t, self.fr, kw)

    def metrics(self, t, kw):
        p, mt, ck = self.run(t, kw)
        d = self.V.S.daily_table(ck)
        eq = ck["eq"].values
        peak = np.maximum.accumulate(np.r_[START, eq])[1:]
        tc = pd.to_datetime(p.t_close)
        sr = float(d.pnl.mean() / d.pnl.std()) if d.pnl.std() > 0 else 0.0
        return dict(trades=int(len(p)), net=round(float(p.pnl.sum())), win_pct=round(float((p.r_real > 0.05).mean() * 100), 1),
                    worst_day=round(float(d.low.min())), worst_drop=round(float((peak - eq).max())),
                    is_net=round(float(p.pnl[tc < self.mid].sum())), oos_net=round(float(p.pnl[tc >= self.mid].sum())),
                    sr_daily=round(sr, 4), _daily=d.pnl.round(2).tolist())


class Long:
    """The 21-year R-based harness (long_history_test / btc_test), 0.30% x weight per trade."""

    def __init__(self):
        import long_history_test as L
        import btc_test as T
        self.T = T
        self.h = L.gold()
        self.cost = 0.40 / float(self.h.close.tail(5000).mean())
        self._c = {}

    def trades(self, cost_mult=1.0):
        if cost_mult not in self._c:
            import pickle
            cache = Path(f"/tmp/wa21_{cost_mult:g}x.pkl")           # 21y build takes ~10+ min; cache in /tmp
            if cache.exists():
                t = pickle.loads(cache.read_bytes())
                t = t[0] if isinstance(t, tuple) else t
            else:
                t, fr = self.T.trades(self.h, self.cost * cost_mult)
                cache.write_bytes(pickle.dumps(t))
            self._c[cost_mult] = t.sort_values(["t_in", "strategy"], kind="mergesort").reset_index(drop=True)
        return self._c[cost_mult].copy()

    @staticmethod
    def metrics(t: pd.DataFrame) -> dict:
        t = t.assign(usd=t.r * t.w * RISK * START)
        yi = pd.to_datetime(t.t_in).dt.year
        o = t[yi > IS_END_21Y].sort_values("t_out")
        eq = o.usd.cumsum().values
        dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(eq) else 0.0
        yrs = o.groupby(pd.to_datetime(o.t_out).dt.year).usd.sum()
        return dict(trades=int(len(t)), profit=round(float(t.usd.sum())), is_profit=round(float(t.usd[yi <= IS_END_21Y].sum())),
                    oos_profit=round(float(o.usd.sum())), oos_worst_drop=round(dd),
                    oos_years={int(k): round(float(v)) for k, v in yrs.items()})


def _exit_type(exit_, r):
    if exit_ != "rule":
        return exit_
    return "target" if r >= 1.5 else "stop" if r <= -0.9 else "time/other"


def _save(res):
    OUT.write_text(json.dumps(res, indent=1, default=str))


def _load():
    return json.loads(OUT.read_text()) if OUT.exists() else {}


# ----------------------------------------------------------------- 1. our bot
def our_anatomy(two: Two, long: Long) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    t = two.trades()
    p, mt, ck = two.run(t, two.kw())
    key = ["t_in", "strategy", "side", "r"]
    pf = p.merge(t.reset_index()[key + ["index"]], on=key, how="left")
    assert pf["index"].notna().all(), "portfolio trade not found in the raw list"
    p = p.assign(dist=p.dist)
    f = features(p.assign(t_out=p.t_close), two.fr["1h"], news=two.news_days)
    f = f.assign(r=p.r_real.values, usd=p.pnl.values, hold_h=(pd.to_datetime(p.t_close) - pd.to_datetime(p.t_in)).dt.total_seconds().values / 3600,
                 exit_type=[_exit_type(a, b) for a, b in zip(p.exit, p.r)],
                 prev_any=prev_result(p.assign(t_out=p.t_close, r=p.r_real), by_strategy=False))
    cols = FEATURES + ["hour_utc", "hour_ist", "hour_srv", "stop_usd_band", "exit_type", "prev_any"]
    a2 = anatomy(f, cols)
    t21 = long.trades()
    f21 = features(t21, long.h, utc=srv_to_utc, news=nfp_days(long.h.index[0], long.h.index[-1]))
    f21 = f21.assign(r=t21.r.values, usd=(t21.r * t21.w * RISK * START).values,
                     hold_h=(pd.to_datetime(t21.t_out) - pd.to_datetime(t21.t_in)).dt.total_seconds().values / 3600,
                     exit_type=[_exit_type("rule", r) for r in t21.r])
    cols21 = [c for c in cols if c not in ("prev_any", "stop_usd_band")]
    a21 = anatomy(f21, cols21)
    return dict(two_year=a2, long_21y=a21, two_year_trades=int(len(f)), long_21y_trades=int(len(f21))), f, f21


# ----------------------------------------------------------------- 2. Drive bots
def drive_part(two: Two, long: Long, f_ours2: pd.DataFrame, t_ours2: pd.DataFrame, t_ours21: pd.DataFrame) -> dict:
    import drive_bots_standalone as DB
    out = {}
    d2 = DB.load_gold_2y()
    d21 = DB.load_gold_21y()
    srv_map = pd.Series(d21.index, index=pd.DatetimeIndex(d21.srv))
    srv_map = srv_map[~srv_map.index.duplicated()]
    o21 = t_ours21.assign(t_in=srv_map.reindex(pd.DatetimeIndex(t_ours21.t_in)).values).dropna(subset=["t_in"])
    for name, key in (("fib618", "fib"), ("raja", "raja")):
        res = {}
        for lab, d, ours in (("two_year", d2, t_ours2), ("long_21y", d21, o21)):
            tr = DB.STRATEGIES[key](d)
            acc, k = DB.account(tr, d)
            th = pd.DataFrame(dict(t_in=d.index[k.k_in.values], t_out=d.index[k.k_out.values], side=k.side.values,
                                   r=k.r.values, usd=k.pnl.values, dist=k.size_dist.values, strategy=name,
                                   reason=k.reason.values))
            h1 = d[["open", "high", "low", "close"]]
            f = features(th, h1, news=two.news_days if lab == "two_year" else nfp_days(d.index[0], d.index[-1]))
            f = f.assign(r=th.r.values, usd=th.usd.values, exit_type=th.reason.values,
                         hold_h=(th.t_out - th.t_in).dt.total_seconds().values / 3600)
            res[lab] = dict(summary={x: acc[x] for x in ("trades", "win_rate", "avg_r", "profit_usd", "worst_day_usd", "worst_drop_usd")},
                            anatomy=anatomy(f, ["side", "session", "hour_block", "weekday", "atr_regime", "h4_trend", "d1_trend",
                                                "msnr_dist", "exit_type", "news_day"]),
                            overlap=overlap(th, ours, 2.0, grid=d.index[::7]))
        out[name] = res
    return out


# ----------------------------------------------------------------- 3. candidates
def candidates_part(two: Two, long: Long, res: dict) -> dict:
    em = two.V.em
    W2 = dict(em.WEIGHTS_2026_11_21)
    W21 = dict(long.T.W)
    t1, t2x = two.trades(1.0), two.trades(2.0)
    nd = two.news_days
    f1 = features(t1, two.fr["1h"], news=nd, min_stop=1.5)
    f2x = features(t2x, two.fr["1h"], news=nd, min_stop=1.5)
    l1, l2 = long.trades(1.0), long.trades(2.0)
    nd21 = nfp_days(long.h.index[0], long.h.index[-1])
    g1 = features(l1, long.h, utc=srv_to_utc, news=nd21)
    g2 = features(l2, long.h, utc=srv_to_utc, news=nd21)
    # IS sets: 2y entries before the midpoint (raw candidate trades), 21y entries 2004-2014
    is2 = f1.assign(r=t1.r.values)[pd.to_datetime(t1.t_in) < two.mid]
    is21 = g1.assign(r=l1.r.values, strategy=l1.strategy.values)[pd.to_datetime(l1.t_in).dt.year <= IS_END_21Y]
    W2n = {_k21(k): v for k, v in W2.items()}
    is2 = is2[is2.strategy.map(lambda s: W2n.get(s, 1.0) > 0)]
    is21 = is21[is21.strategy.map(lambda s: W21.get(s, 0) > 0)]
    cands = derive_candidates(is2, is21, W2, W21)
    out = dict(selected=[{k: v for k, v in c.items()} for c in cands])
    near = []                                      # why buckets did not qualify: losing in 2y IS but not in 21y IS
    for c in FEATURES:
        b21 = {x["bucket"]: x for x in bucket_stats(is21, c, "r", None)}
        for x in bucket_stats(is2, c, "r", None):
            if x["n"] >= 30 and x["avg_r"] < 0 and x["bucket"] != "none":
                y = b21.get(x["bucket"], {})
                near.append(dict(feature=c, bucket=x["bucket"], is2_n=x["n"], is2_avg_r=x["avg_r"], is2_ci=x["r_ci"],
                                 is21_n=y.get("n"), is21_avg_r=y.get("avg_r"), is21_ci=y.get("r_ci")))
    out["is2_losing_buckets_not_selected"] = near
    print("candidates:", [(c["kind"], c["feature"], c["value"]) for c in cands], flush=True)

    def two_run(rule, scale=1.0, cm=1.0, floor=True):
        t, f = (t1, f1) if cm == 1.0 else (t2x, f2x)
        w = dict(W2)
        if rule is not None and rule["kind"] == "sizeup":
            w[rule["value"]] = 1.0
        keep = ~rule_mask(f, rule, scale) if rule is not None else np.ones(len(t), bool)
        return two.metrics(t[keep].reset_index(drop=True), two.kw(cm, w, floor))

    def long_run(rule, scale=1.0, cm=1.0):
        t, g = (l1, g1) if cm == 1.0 else (l2, g2)
        t = t.copy()
        if rule is not None and rule["kind"] == "sizeup":
            t.loc[t.strategy == _k21(rule["value"]), "w"] = 1.0
        keep = ~rule_mask(g, rule, scale) if rule is not None else np.ones(len(t), bool)
        return Long.metrics(t[keep])

    runs = {}
    runs["base"] = dict(two=two_run(None), two_2x=two_run(None, cm=2.0), two_2x_nofloor=two_run(None, cm=2.0, floor=False),
                        long=long_run(None), long_2x=long_run(None, cm=2.0))
    print("base", {k: {a: b for a, b in v.items() if a[0] != "_" and a != "oos_years"} for k, v in runs["base"].items()}, flush=True)
    for i, c in enumerate(cands):
        nm = f"C{i + 1} {c['kind']} {c['feature']}={c['value']}"
        r = dict(two=two_run(c), two_2x=two_run(c, cm=2.0), two_2x_nofloor=two_run(c, cm=2.0, floor=False),
                 long=long_run(c), long_2x=long_run(c, cm=2.0))
        if c["kind"] == "drop" and c["feature"] in RANGE_FEATURES:
            r["nearby"] = {str(s): dict(two=two_run(c, s), long=long_run(c, s)) for s in (0.75, 1.25)}
        runs[nm] = r
        print(nm, {k: {a: b for a, b in v.items() if a[0] != "_" and a != "oos_years"} for k, v in r.items() if k != "nearby"}, flush=True)
        res["candidates"] = dict(out, runs=_strip(runs))
        _save(res)
    out["runs"] = runs
    out["verdict"], out["multiple_testing"] = verdict(runs)
    return dict(out, runs=_strip(runs))


def _strip(runs):
    def s(v):
        if isinstance(v, dict):
            return {k: s(x) for k, x in v.items() if k != "_daily"}
        return v
    return s(runs)


def verdict(runs: dict) -> tuple[dict, dict]:
    base = runs["base"]
    a360 = json.loads((OUT.parent / "drive-ideas-test-2026-12-03.json").read_text())
    srs = [a360[k]["sr_daily"] for k in ("base", "T", "G", "S", "T+G", "T+S", "G+S", "T+G+S")]
    srs += [v["sr_daily"] for v in a360.get("nearby", {}).values()]
    mine = []
    for nm, r in runs.items():
        if nm == "base":
            continue
        mine.append(r["two"]["sr_daily"])
        mine += [x["two"]["sr_daily"] for x in r.get("nearby", {}).values()]
    n_trials = A360_TRIALS + len(mine)
    var = float(np.var(srs + mine, ddof=1))
    bd = dsr(base["two"]["_daily"], n_trials, var)
    rows = {}
    by = base["long"]["oos_years"]
    for nm, r in runs.items():
        if nm == "base":
            continue
        v, L = r["two"], r["long"]
        p1 = v["oos_net"] > base["two"]["oos_net"] and L["oos_profit"] > base["long"]["oos_profit"]
        p2 = (v["worst_day"] >= base["two"]["worst_day"] - 1 and v["worst_drop"] <= base["two"]["worst_drop"] + 1
              and L["oos_worst_drop"] >= base["long"]["oos_worst_drop"] - 1)
        p3 = (r["two_2x_nofloor"]["net"] > base["two_2x_nofloor"]["net"]
              and r["long_2x"]["oos_profit"] > base["long_2x"]["oos_profit"])
        if "nearby" in r:
            p4 = all(x["two"]["oos_net"] > base["two"]["oos_net"] and x["long"]["oos_profit"] > base["long"]["oos_profit"]
                     for x in r["nearby"].values())
        else:
            p4 = "n/a"
        ys = sorted(by)
        better = sum(L["oos_years"].get(y, 0) > by[y] for y in ys)
        p5 = better >= 0.6 * len(ys)
        cd = dsr(v["_daily"], n_trials, var)
        p6 = cd["dsr"] > bd["dsr"]
        rows[nm] = dict(P1_oos_profit=p1, P2_risk=p2, P3_2x_cost=p3, P4_nearby=p4, P5_years=f"{better}/{len(ys)}",
                        P5_ok=p5, P6_dsr=cd, P6_ok=p6,
                        passes=bool(p1 and p2 and p3 and p4 in (True, "n/a") and p5 and p6))
    return rows, dict(trials_total=n_trials, a360_trials=A360_TRIALS, this_study=len(mine), base_dsr=bd)


# ----------------------------------------------------------------- main
def main(mode="all") -> int:
    res = _load()
    two, long = Two(), Long()
    if mode in ("anatomy", "drive", "all"):
        a, f2, f21 = our_anatomy(two, long)
        res["meta"] = dict(two_year=f"GC=F 1h {two.fr['1h'].index[0]} to {two.fr['1h'].index[-1]} (final E8 engine)",
                           long_21y=f"XAU/USD 1h {long.h.index[0]} to {long.h.index[-1]} (R harness, 0.30% x weight)",
                           win="r > +0.05R", r_2y="r_real (after the +$0.30/oz/side cost)", oos_split_2y=str(two.mid),
                           news_21y="first Friday of the month only (proxy; no event list before 2024)",
                           live_demo_trades=[60.25, -26.67, -29.04, -22.87, -11.19, 20.04])
        res["our_bot"] = a
        _save(res)
        if mode in ("drive", "all"):
            t = two.trades()
            p, _, _ = two.run(t, two.kw())
            ours2 = p[["t_in", "side"]]
            res["drive_bots"] = drive_part(two, long, f2, ours2, long.trades()[["t_in", "side"]])
            _save(res)
    if mode in ("candidates", "all"):
        res["candidates"] = candidates_part(two, long, res)
        _save(res)
        print(json.dumps(res["candidates"]["verdict"], indent=1), res["candidates"]["multiple_testing"], flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "all"))
