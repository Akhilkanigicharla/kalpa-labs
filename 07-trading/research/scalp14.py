"""A365: strategy 14, a session scalping strategy that takes its direction from our longer timeframes.

Pass rules and variant definitions: research/validation/scalp14-test-2026-12-04.md section 0 (written before results).
Bias = H1 and H4 close vs their EMA9 (closed bars only). Signals on M5 (built from M1), fills and exits on M1.
Usage (from 07-trading): python3 research/scalp14.py /path/xauusd_M1.parquet [/tmp/wa21_1x.pkl] [--s14g]
Research only, not investment advice."""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

COST, MIN_STOP, MAX_STOP = 0.40, 1.50, 15.0
BAR = "5min"
SPLIT = pd.Timestamp("2018-01-01")
KZ = {"london": (2 * 60, 5 * 60), "ny": (8 * 60 + 30, 11 * 60)}
SB = {"sb_ldn": (3 * 60, 4 * 60), "sb_am": (10 * 60, 11 * 60), "sb_pm": (14 * 60, 15 * 60)}
AGG = {"open": "first", "high": "max", "low": "min", "close": "last"}


@njit(cache=True)
def sim(o, h, l, c, j0, j_order_end, j_time, side, entry, stop, target, limit, trail):
    """Returns (filled, exit_price). limit=1: wait for a touch of `entry` until j_order_end (cancel if target
    trades first). limit=0: fill at o[j0]. Stop checked before target inside a minute (pessimistic).
    trail>0: after +1R the stop follows best price - trail, and target is ignored."""
    n = len(o)
    j = j0
    if limit == 1:
        filled = False
        while j < n and j <= j_order_end:
            if side > 0:
                if l[j] <= entry:
                    filled = True
                    break
                if h[j] >= target and trail == 0.0:
                    return False, 0.0
            else:
                if h[j] >= entry:
                    filled = True
                    break
                if l[j] <= target and trail == 0.0:
                    return False, 0.0
            j += 1
        if not filled:
            return False, 0.0
        if (side > 0 and l[j] <= stop) or (side < 0 and h[j] >= stop):
            return True, stop
        j += 1
    else:
        entry = o[j0]
    risk = abs(entry - stop)
    best = entry
    while j < n and j <= j_time:
        if side > 0:
            if l[j] <= stop:
                return True, stop
            if trail == 0.0 and h[j] >= target:
                return True, target
            if h[j] > best:
                best = h[j]
            if trail > 0.0 and best - entry >= risk and best - trail > stop:
                stop = best - trail
        else:
            if h[j] >= stop:
                return True, stop
            if trail == 0.0 and l[j] <= target:
                return True, target
            if l[j] < best:
                best = l[j]
            if trail > 0.0 and entry - best >= risk and best + trail < stop:
                stop = best + trail
        j += 1
    jj = min(j_time, n - 1)
    return True, c[jj]


def load_m1(path):
    d = pd.read_parquet(path, columns=["time_utc", "open", "high", "low", "close"])
    d = d.set_index(pd.DatetimeIndex(d.pop("time_utc")).tz_convert("UTC").tz_localize(None)).sort_index()
    return d[~d.index.duplicated()]


def atr(d, n=14):
    pc = d.close.shift()
    return pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1).rolling(n).mean()


def closed_asof(frame_close_flag: pd.Series, bar_len: pd.Timedelta, when: pd.DatetimeIndex) -> np.ndarray:
    s = pd.Series(frame_close_flag.values, index=frame_close_flag.index + bar_len)   # usable once the bar closed
    return s.reindex(when, method="ffill").values


def h1_order_blocks(h1: pd.DataFrame, when: pd.DatetimeIndex):
    """Latest live bullish / bearish H1 order block zone, known at each `when`."""
    a = atr(h1).values
    O, H, L, C = (h1[k].values for k in ("open", "high", "low", "close"))
    n = len(h1)
    bull = np.full((n, 2), np.nan); bear = np.full((n, 2), np.nan)
    cur_b = cur_s = None
    for j in range(1, n):
        # expire / mitigate with bar j's close
        if cur_b is not None and (C[j] < cur_b[0] or j - cur_b[2] > 48):
            cur_b = None
        if cur_s is not None and (C[j] > cur_s[1] or j - cur_s[2] > 48):
            cur_s = None
        if np.isfinite(a[j - 1]) and abs(C[j] - O[j]) >= a[j - 1]:
            if C[j] > O[j] and C[j - 1] < O[j - 1] and C[j] > H[j - 1]:
                cur_b = (L[j - 1], H[j - 1], j)
            if C[j] < O[j] and C[j - 1] > O[j - 1] and C[j] < L[j - 1]:
                cur_s = (L[j - 1], H[j - 1], j)
        if cur_b is not None:
            bull[j] = cur_b[:2]
        if cur_s is not None:
            bear[j] = cur_s[:2]
    idx = h1.index + pd.Timedelta("1h")
    f = lambda z: pd.DataFrame(z, index=idx).reindex(when, method="ffill").values
    at = pd.Series(a, index=idx).reindex(when, method="ffill").values
    return f(bull), f(bear), at


def build(m1: pd.DataFrame):
    m5 = m1.resample(BAR).agg(AGG).dropna()
    dec = m5.index + pd.Timedelta(BAR)                         # decision time = M5 close
    ny = m5.index.tz_localize("UTC").tz_convert("America/New_York")
    f = pd.DataFrame(index=m5.index)
    f["nymin"] = ny.hour * 60 + ny.minute
    f["sess"] = (ny + pd.Timedelta("5h")).date                    # Asian 19:00 NY belongs to the next date
    f["nyday"] = ny.date
    f["atr"] = atr(m5).values
    f["ema9"] = m5.close.ewm(span=9, adjust=False).mean().values
    f["ema21"] = m5.close.ewm(span=21, adjust=False).mean().values
    h1 = m1.resample("1h").agg(AGG).dropna(); h4 = m1.resample("4h").agg(AGG).dropna()
    up1 = closed_asof(h1.close > h1.close.ewm(span=9, adjust=False).mean(), pd.Timedelta("1h"), dec)
    up4 = closed_asof(h4.close > h4.close.ewm(span=9, adjust=False).mean(), pd.Timedelta("4h"), dec)
    dn1 = closed_asof(h1.close < h1.close.ewm(span=9, adjust=False).mean(), pd.Timedelta("1h"), dec)
    dn4 = closed_asof(h4.close < h4.close.ewm(span=9, adjust=False).mean(), pd.Timedelta("4h"), dec)
    f["bias"] = np.where((up1 == True) & (up4 == True), 1, np.where((dn1 == True) & (dn4 == True), -1, 0))  # noqa: E712
    bull, bear, a1 = h1_order_blocks(h1, dec)
    f["ob_bl"], f["ob_bh"], f["ob_sl"], f["ob_sh"], f["atr_h1"] = bull[:, 0], bull[:, 1], bear[:, 0], bear[:, 1], a1
    asian = m5[(f.nymin >= 19 * 60)].groupby(f.sess[f.nymin >= 19 * 60]).agg(hi=("high", "max"), lo=("low", "min"))
    f["asia_hi"] = f.sess.map(asian.hi); f["asia_lo"] = f.sess.map(asian.lo)
    return m5, f


def window_of(nymin, wins):
    for k, (a, b) in wins.items():
        if a <= nymin < b:
            return k, b
    return None, None


def run_variant(name, m1, m5, f, arrs):
    o, h, l, c, t1 = arrs
    H, L, O, C = m5.high.values, m5.low.values, m5.open.values, m5.close.values
    A, B, NM = f.atr.values, f.bias.values, f.nymin.values
    E9, E21 = f.ema9.values, f.ema21.values
    DAY, ALO, AHI = f.nyday.values, f.asia_lo.values, f.asia_hi.values
    OBL, OBH, OSL, OSH, AH1 = f.ob_bl.values, f.ob_bh.values, f.ob_sl.values, f.ob_sh.values, f.atr_h1.values
    wins = SB if name == "S14d" else ({"london": KZ["london"]} if name == "S14c" else KZ)
    idx = m5.index
    out, used, swept, last_exit = [], {}, {}, {}
    for i in range(16, len(m5) - 1):
        w, wend = window_of(NM[i], wins)
        if w is None or B[i] == 0 or not np.isfinite(A[i - 1]):
            continue
        side = int(B[i]); key = (DAY[i], w)
        if name == "S14e":
            if used.get(key, 0) >= 2 or last_exit.get(key, pd.Timestamp(0)) > idx[i]:
                continue
            trend = E9[i] > E21[i] if side > 0 else E9[i] < E21[i]
            touch = (L[i] <= E9[i] < C[i]) if side > 0 else (H[i] >= E9[i] > C[i])
            if not (trend and touch):
                continue
            stop = L[i] if side > 0 else H[i]
            j0 = t1.searchsorted(idx[i] + pd.Timedelta(BAR))
            if j0 >= len(o):
                break
            entry = o[j0]; risk = abs(entry - stop)
            if risk < MIN_STOP:
                stop = entry - side * MIN_STOP; risk = MIN_STOP
            if risk > MAX_STOP or side * (entry - stop) <= 0:
                continue
            tgt = entry + side * 1.5 * risk
            tend = idx[i] + pd.Timedelta(minutes=wend - NM[i] + 60)
            jt = t1.searchsorted(tend) - 1
            ok, ex = sim(o, h, l, c, j0, j0, jt, side, entry, stop, tgt, 0, 0.0)
            used[key] = used.get(key, 0) + 1
            last_exit[key] = tend                     # conservative: no overlap inside the window
            out.append((idx[i], side, (side * (ex - entry) - COST) / risk, (side * (ex - entry) - 2 * COST) / risk))
            continue
        if used.get(key):
            continue
        # sweep tracking for S14c (Asian range taken out inside the London window)
        if name == "S14c":
            sw = swept.get(key)
            if side > 0 and L[i] < ALO[i]:
                swept[key] = min(sw if sw is not None else np.inf, L[i])
            if side < 0 and H[i] > AHI[i]:
                swept[key] = max(sw if sw is not None else -np.inf, H[i])
            if key not in swept:
                continue
        body = abs(C[i - 1] - O[i - 1])
        if side > 0:
            gap = L[i] - H[i - 2]
            ok = gap > 0.1 * A[i - 2] and body >= A[i - 2] and C[i - 1] > O[i - 1]
            mid = (L[i] + H[i - 2]) / 2; stop = min(L[i - 2], L[i - 1], L[i])
        else:
            gap = L[i - 2] - H[i]
            ok = gap > 0.1 * A[i - 2] and body >= A[i - 2] and C[i - 1] < O[i - 1]
            mid = (H[i] + L[i - 2]) / 2; stop = max(H[i - 2], H[i - 1], H[i])
        if not ok:
            continue
        if name == "S14b":
            lo_, hi_ = (OBL[i], OBH[i]) if side > 0 else (OSL[i], OSH[i])
            pad = 0.25 * AH1[i]
            zlo, zhi = min(L[i - 2:i + 1]), max(H[i - 2:i + 1])
            if not (np.isfinite(lo_) and zlo <= hi_ + pad and zhi >= lo_ - pad):
                continue
        if name == "S14c":
            stop = swept[key]
        risk = abs(mid - stop)
        if risk < MIN_STOP:
            stop = mid - side * MIN_STOP; risk = MIN_STOP
        if risk > MAX_STOP or side * (mid - stop) <= 0:
            continue
        tgt = mid + side * 2 * risk
        wend_t = idx[i] + pd.Timedelta(minutes=wend - NM[i])
        j0 = t1.searchsorted(idx[i] + pd.Timedelta(BAR))
        je = t1.searchsorted(wend_t) - 1
        jt = t1.searchsorted(wend_t + pd.Timedelta("60min")) - 1
        if j0 >= len(o) or je < j0:
            continue
        trail = 1.5 * A[i] if name == "S14f" else 0.0
        filled, ex = sim(o, h, l, c, j0, je, jt, side, mid, stop, tgt, 1, trail)
        if not filled:
            continue
        used[key] = 1
        out.append((idx[i], side, (side * (ex - mid) - COST) / risk, (side * (ex - mid) - 2 * COST) / risk))
    return pd.DataFrame(out, columns=["t", "side", "r", "r2"])


def verdict(t):
    a, b = t[t.t < SPLIT], t[t.t >= SPLIT]
    months = max(1, (t.t.max() - t.t.min()).days / 30.4)
    eq = t.r.cumsum().values
    res = dict(trades=len(t), trades_per_month=round(len(t) / months, 1), win_pct=round(float((t.r > 0).mean() * 100), 1),
               avg_r=round(float(t.r.mean()), 4), avg_r_2009_2017=round(float(a.r.mean()), 4),
               avg_r_2018_2026=round(float(b.r.mean()), 4), avg_r_2x_cost=round(float(t.r2.mean()), 4),
               total_r=round(float(t.r.sum()), 1), worst_drop_r=round(float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min()), 1),
               years_positive=f"{int((t.groupby(t.t.dt.year).r.sum() > 0).sum())}/{t.t.dt.year.nunique()}")
    res["pass_alone"] = bool(len(t) >= 300 and res["avg_r_2009_2017"] >= 0.05 and res["avg_r_2018_2026"] >= 0.05
                             and res["avg_r_2x_cost"] > 0)
    return res


def with_bot(t, pkl, m1_start, m1_end):
    import sys as _s
    here = Path(__file__).resolve().parent
    _s.path.insert(0, str(here)); _s.path.insert(0, str(here / "validation"))
    from winner_anatomy import srv_to_utc
    b = pickle.loads(Path(pkl).read_bytes()); b = b[0] if isinstance(b, tuple) else b
    b = b.assign(t=srv_to_utc(b.t_out))
    b = b[(b.t >= m1_start) & (b.t <= m1_end)]
    def dd(x):
        x = x.sort_values("t"); eq = (x.r * x.w).cumsum().values
        return float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min()), float((x.r * x.w).sum())
    d0, r0 = dd(b[["t", "r", "w"]])
    d1, r1 = dd(pd.concat([b[["t", "r", "w"]], t.assign(w=1.0)[["t", "r", "w"]]]))
    return dict(bot_total_r=round(r0, 1), bot_worst_drop_r=round(d0, 1), combined_total_r=round(r1, 1),
                combined_worst_drop_r=round(d1, 1), adds=bool(r1 > r0 and d1 >= d0 * 1.10))


def main(path, pkl=None):
    m1 = load_m1(path)
    m5, f = build(m1)
    arrs = (m1.open.values, m1.high.values, m1.low.values, m1.close.values, m1.index)
    res = {}
    global BAR, MIN_STOP
    names = ("S14g",) if "--s14g" in sys.argv else ("S14a", "S14b", "S14c", "S14d", "S14e", "S14f")
    if names == ("S14g",):
        BAR, MIN_STOP = "15min", 4.0
        m5, f = build(m1)
    for name in names:
        t = run_variant("S14f" if name == "S14g" else name, m1, m5, f, arrs)
        res[name] = verdict(t)
        if pkl:
            res[name]["with_bot"] = with_bot(t, pkl, m1.index[0], m1.index[-1])
            res[name]["pass"] = res[name]["pass_alone"] and res[name]["with_bot"]["adds"]
        print(name, res[name], flush=True)
        t.to_csv(f"/tmp/scalp14_{name}.csv", index=False)
    out = Path(__file__).resolve().parents[1] / "reports" / f"scalp14{'-s14g' if names == ('S14g',) else ''}-2026-12-04.json"
    out.write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(*[a for a in sys.argv[1:] if not a.startswith("--")]))
