"""A585: every input of the quant-grade gold brain, readable at the entry minute, and the test that proves it.

build(...)      trade list -> inputs. Reuses the lab's tested code (top-down A552, order flow / FVG / EMA A564, final_features
                A582) with the release-time and order-block faults of the earlier versions fixed
                (research/gold-quant-brain-2026-12-25.md section 1).
leak_test(...)  replaces every price and volume from an entry minute on with rubbish, rebuilds, and names each input that
                changed for that trade or any trade before it.
Times are broker server time (New York + 7 h). Research only, not investment advice."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import exit_brain as EB  # noqa: E402
import exit_brain_export as EX  # noqa: E402
import exits_v23 as X  # noqa: E402
import final_features as FF  # noqa: E402
import quant_ml_parts as P  # noqa: E402
import reel_patterns_ob as RP  # noqa: E402
import topdown_features as TDF  # noqa: E402
from of_features import of_features  # noqa: E402

E10 = EX.FEATS
KEEP = {"t_in", "t_out", "name", "side", "entry", "stop", "r", "w", "risk_px"}
SETUPS = ["Donchian H1", "Donchian H4", "Donchian M30", "MSNR fresh_v long H12", "News drift", "Order block strong", "Pullback M15",
          "Pullback M5", "Volume profile H1", "Williams breakout"]       # the EA's codes (EB_SETUPS, sorted)
SHUT = [("2018-12-18", "2019-02-26", "2019-03-09"), ("2025-09-30", "2025-12-23", "2026-01-01")]   # CFTC reports published late


def brain_clock(t_srv) -> tuple[np.ndarray, np.ndarray]:
    """The one clock of every brain: hour and weekday (Monday 0) of BROKER SERVER TIME, as the trade list and prices carry
    it. Live twin: ea/.../Execution/CBrainClock.mqh (tests/test_gq_clock.py runs both on the same moments)."""
    x = pd.DatetimeIndex(t_srv); return x.hour.values, x.weekday.values


def _signed(s, v):
    return np.asarray(s, float) * np.asarray(v, float)


def ffill_at(frame: pd.DataFrame, ti) -> pd.DataFrame:
    """Row of `frame` (indexed by the time it became public) known at each entry."""
    f = frame[~frame.index.duplicated(keep="last")].sort_index()
    return f.reindex(pd.DatetimeIndex(ti), method="ffill")


def bday_after(d: pd.DatetimeIndex, n: int = 1) -> pd.DatetimeIndex:
    return pd.DatetimeIndex(np.busday_offset(d.values.astype("datetime64[D]"), n, roll="backward"))


def macro_frame(csv_path) -> pd.DataFrame | None:
    """FRED dollar index, 10-year real and nominal yields, VIX, each indexed by when it could be read.
    H.15 yields and VIX: published the next business day about 4:15 PM New York (23:15 server) -> next midnight.
    H.10 dollar index: published Mondays 4:15 PM for the week before -> Wednesday 00:00 (one spare day for Monday holidays)."""
    if not csv_path or not Path(csv_path).exists():
        return None
    d = pd.read_csv(csv_path, parse_dates=["date"]).set_index("date").sort_index(); out = {}

    def add(col, name, wk, lvl):
        if col not in d:
            return
        x = d[col].dropna(); f = pd.DataFrame(index=x.index)
        if name == "dxy":
            f["mac_dxy_ret5"] = np.log(x / x.shift(5)); f["mac_dxy_ret20"] = np.log(x / x.shift(20))
        else:
            f[f"mac_{name}_chg5"] = x - x.shift(5)
            if lvl:
                f[f"mac_{name}_lvl"] = x
        if wk:
            mon = x.index.normalize() - pd.to_timedelta(x.index.weekday, unit="D") + pd.Timedelta(days=7)
            f.index = mon + pd.Timedelta(days=2)
        else:
            f.index = bday_after(x.index, 1) + pd.Timedelta(days=1)
        out[name] = f[~f.index.duplicated(keep="last")]
    add("dxy", "dxy", True, False); add("ry", "ry", False, True); add("us10", "us10", False, False); add("vix", "vix", False, True)
    if not out:
        return None
    m = None
    for f in out.values():
        m = f if m is None else m.join(f, how="outer")
    return m.sort_index().ffill()


def cot_frame(csv_path) -> pd.DataFrame | None:
    """CFTC managed-money gold positions (repo file), readable from Saturday 00:00 server time after the Tuesday they
    describe (released Friday 3:30 PM New York); the two shutdown backlogs from the day they were cleared."""
    if not csv_path or not Path(csv_path).exists():
        return None
    c = pd.read_csv(csv_path); d = pd.DatetimeIndex(pd.to_datetime(c.iloc[:, 0]).dt.tz_localize(None)).normalize()
    net = (c.iloc[:, 3].astype(float) - c.iloc[:, 4].astype(float)) / c.iloc[:, 2].astype(float); s = pd.Series(net.values, index=d).sort_index()
    s = s[~s.index.duplicated()]; f = pd.DataFrame(dict(cot_net=s, cot_chg4=s - s.shift(4), cot_chg13=s - s.shift(13)))
    f["cot_rank3y"] = s.rolling(156, min_periods=104).apply(lambda x: (x[:-1] < x[-1]).mean(), raw=True)
    sat = f.index + pd.to_timedelta((5 - f.index.weekday) % 7, unit="D"); avail = pd.Series(sat, index=f.index)
    for a, b, pub in SHUT:
        k = (f.index >= a) & (f.index <= b); avail[k] = np.maximum(avail[k].values, np.datetime64(pub))
    f.index = pd.DatetimeIndex(avail.values)
    return f[~f.index.duplicated(keep="last")].sort_index()


def news_frame(csv_path) -> pd.DataFrame | None:
    """GDELT gold-news tone of a UTC day, readable 6:00 server time the next day (the UTC day ends 2:00-3:00 server)."""
    if not csv_path or not Path(csv_path).exists():
        return None
    n = pd.read_csv(csv_path); f = pd.DataFrame(dict(fn_tone=n.tone.values), index=pd.to_datetime(n.day, format="%Y.%m.%d") + pd.Timedelta(hours=30))
    return f[~f.index.duplicated(keep="last")].sort_index()


def ob_zone_inputs(m: pd.DataFrame, t: pd.DataFrame, s: np.ndarray, alive: int = 48):
    """Tier (1 weak, 2 normal, 3 strong) of a live H1 order block at the entry price, with and against the trade. A zone
    from bar k is known at the close of bar k+3 and dies at the CLOSE of the first H1 bar that closes through its far side,
    or after `alive` hours of trading."""
    from ob_strength import grade
    b = RP.h1_bars(m); o, h, l, c, atr = (b[x].values for x in ("open", "high", "low", "close", "atr")); end = b.index.values + np.timedelta64(1, "h")
    Z = []; tier = {"weak": 1, "normal": 2, "strong": 3}
    for k in range(14, len(b) - 3):
        for sd in (1, -1):
            if (sd == 1 and not (c[k] < o[k] and c[k + 1] > h[k])) or (sd == -1 and not (c[k] > o[k] and c[k + 1] < l[k])):
                continue
            g = grade(o, h, l, c, atr, k, sd)
            if g is None:
                continue
            z = min(k + 4 + alive, len(b)); seg = c[k + 4:z]; dead = np.flatnonzero(seg < l[k]) if sd == 1 else np.flatnonzero(seg > h[k])
            t1 = end[k + 4 + dead[0]] if len(dead) else (end[z - 1] if z == k + 4 + alive else np.datetime64("2262-01-01"))
            Z.append((end[k + 3], t1, l[k], h[k], sd, tier[g]))
    same = np.zeros(len(t)); opp = np.zeros(len(t))
    if not Z:
        return same, opp
    t0, t1, lo, hi, zs, zt = (np.array(q) for q in zip(*Z)); t0 = t0.astype("datetime64[ns]"); t1 = t1.astype("datetime64[ns]")
    ti = t.t_in.values.astype("datetime64[ns]"); e = t.entry.values
    for j in range(len(t)):
        a, z = np.searchsorted(t0, ti[j] - np.timedelta64(12, "D")), np.searchsorted(t0, ti[j], "right")
        ok = (t1[a:z] > ti[j]) & (lo[a:z] <= e[j]) & (e[j] <= hi[a:z])
        if ok.any():
            q, d = zt[a:z][ok], zs[a:z][ok]
            same[j] = q[d == s[j]].max() if (d == s[j]).any() else 0; opp[j] = q[d != s[j]].max() if (d != s[j]).any() else 0
    return same, opp


def build(m: pd.DataFrame, vol: pd.Series | None, t: pd.DataFrame, refs: dict, closed_at, r_ref, regime: pd.DataFrame | None = None) -> pd.DataFrame:
    """refs: macro, cot, news frames and event times (all indexed by when they were public). closed_at / r_ref: when each
    trade closed and its result under exit A, for the psychology inputs."""
    t = t.reset_index(drop=True); s = np.where(t.side.values.astype(float) > 0, 1, -1); ti = pd.DatetimeIndex(t.t_in); core = t[[c for c in t.columns if c in KEEP]]
    a = np.searchsorted(m.index.values, t.t_in.values); z0 = np.zeros(len(t)); big = np.full(len(t), np.datetime64("2262-01-01"), dtype="datetime64[ns]")
    base = EB.features(m, X.atr_m15(m), core, a, s, z0, z0, big, big)[EX.FEATS].copy(); code = {n: i for i, n in enumerate(SETUPS)}
    base["setup"] = t.name.map(code).astype(float); base["hour"], base["wday"] = brain_clock(ti); f = base
    g = FF.build(m, vol, core, s, np.asarray(closed_at).astype("datetime64[ns]"), np.asarray(r_ref, float), None, None)
    f = f.join(g.drop(columns=["ob_same", "ob_opp", "fn_tone", "fn_cot", "fn_cot4"]))
    f["ob_same"], f["ob_opp"] = ob_zone_inputs(m, core, s)
    q = P.session(P.levels(m, P.mtf_ema(m, of_features(m, TDF.topdown_features(m, core))))); q = P.calendar(q, refs["events"])
    f = f.join(q[[c for c in q.columns if c not in KEEP and c not in f.columns]].reset_index(drop=True))
    r = regime if regime is not None else P.regime(m, core)[["vol_rank250", "hmm_hivol"]].reset_index(drop=True)
    f = f.join(r)
    if refs.get("macro") is not None:
        x = ffill_at(refs["macro"], ti)
        for c in x.columns:
            f[c] = _signed(s, x[c]) if ("ret" in c or "chg5" in c) and "vix" not in c else x[c].values
    if refs.get("cot") is not None:
        x = ffill_at(refs["cot"], ti)
        for c in x.columns:
            f[c] = np.where(s > 0, x[c], 1 - x[c]) if c == "cot_rank3y" else _signed(s, x[c])
    if refs.get("news") is not None:
        f["fn_tone"] = _signed(s, ffill_at(refs["news"], ti).fn_tone)
    return f.replace([np.inf, -np.inf], np.nan).astype(float)


def corrupt(m: pd.DataFrame, vol, at, rng):
    """Copy of the prices with every minute from `at` on replaced by rubbish (same minutes, prices up to 8% off)."""
    c = m.copy(); k = c.index >= at; n = int(k.sum())
    if n:
        mid = c.loc[k, "open"].values * (1 + rng.uniform(-0.08, 0.08, n)); w = mid * rng.uniform(0.0005, 0.01, n)
        c.loc[k, ["open", "high", "low", "close"]] = np.column_stack([mid, mid + w, mid - w, mid + w * rng.uniform(-1, 1, n)])
    v = None
    if vol is not None:
        v = vol.copy(); kv = v.index >= at; v[kv] = rng.uniform(1, 5000, int(kv.sum()))
    return c, v


def _one(args):
    m, vol, t, refs, closed, rref, at, seed = args
    rng = np.random.default_rng(seed); a = build(m, vol, t, refs, closed, rref, _reg0(t)); mc, vc = corrupt(m, vol, at, rng)
    b = build(mc, vc, t, refs, closed, rref, _reg0(t)); d = np.abs(np.nan_to_num(a.values, nan=-9e9) - np.nan_to_num(b.values, nan=-9e9)) > 1e-7
    return {c: int(d[:, i].sum()) for i, c in enumerate(a.columns) if d[:, i].any()}, len(t)


def _reg0(t):
    return pd.DataFrame(dict(vol_rank250=np.zeros(len(t)), hmm_hivol=np.zeros(len(t))))


def leak_test(m, vol, t, refs, closed_at, r_ref, n=60, days=430, seed=11, workers=4):
    """For n random entries: a window of `days` before the entry and 5 days after, clean against rubbish-from-entry-on.
    Compares that trade and the up to 40 before it. -> ({input: trades changed}, trades compared)."""
    from multiprocessing import Pool
    rng = np.random.default_rng(seed); ok = np.flatnonzero(t.t_in.values > (m.index[0] + pd.Timedelta(days=days)).to_datetime64()); jobs = []
    for q, j in enumerate(sorted(rng.choice(ok, min(n, len(ok)), replace=False))):
        at = t.t_in.iloc[j]; w = m[(m.index >= at - pd.Timedelta(days=days)) & (m.index < at + pd.Timedelta(days=5))]
        i0 = max(0, j - 40); sel = np.arange(i0, j + 1); sel = sel[t.t_in.values[sel] <= at.to_datetime64()]
        cl = np.asarray(closed_at)[sel]; rr = np.asarray(r_ref, float)[sel].copy()
        jobs.append((w, None if vol is None else vol[(vol.index >= w.index[0]) & (vol.index <= w.index[-1])], t.iloc[sel].reset_index(drop=True), refs, cl, rr, at, seed + q))
    bad: dict = {}; cmp_ = 0
    with Pool(workers) as p:
        for d, k in p.imap_unordered(_one, jobs):
            cmp_ += k
            for c, v in d.items():
                bad[c] = bad.get(c, 0) + v
    return bad, cmp_


def regime_leak_test(m, t, n=6, seed=5) -> int:
    """The HMM and volatility-rank inputs need years of history, so they are checked on full history up to 6 entries."""
    rng = np.random.default_rng(seed); ok = np.flatnonzero(t.t_in.values > np.datetime64("2016-01-01")); bad = 0
    full = P.regime(m, t)[["vol_rank250", "hmm_hivol"]].values
    for j in rng.choice(ok, min(n, len(ok)), replace=False):
        mc, _ = corrupt(m, None, t.t_in.iloc[j], rng); g = P.regime(mc, t.iloc[[j]])[["vol_rank250", "hmm_hivol"]].values[0]
        bad += int(np.any(np.abs(np.nan_to_num(g, nan=-9) - np.nan_to_num(full[j], nan=-9)) > 1e-6))
    return bad
