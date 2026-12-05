"""A376: zones and a simulator that trade the way the live EA trades ("EA order").

EA order (CMixEngine.Act): a strategy with no position and no pending order takes the first zone that became
known on the bar just closed and places ONE limit order for `wait` bars. Zones that appear while that order is
pending, or while its trade is open, are ignored. Setups are rebuilt from the last 3,000 closed bars.
The repo's src/smc.simulate instead trades a later zone whenever an earlier one turned out, afterwards, not to
fill - that hindsight is the +0.23R error found in A375.

Zone builders are numba ports of src/msnr.fresh_v and src/msnr.qm (+ the EMA9 filter of msnr_gold_robust.filt);
`python3 research/ea_order.py --verify M1.parquet` checks them against the repo functions zone for zone.
Research only, not investment advice."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation")); sys.path.insert(0, str(HERE.parent))
import gold_ema9_msnr as g  # noqa: E402
import tf_ladder as T  # noqa: E402

WINDOW = 3000                      # inp_MixBars
PARAMS = {"5min": (20, 48), "15min": (20, 48), "1h": (20, 48), "2h": (10, 24), "4h": (10, 20), "6h": (10, 20), "8h": (10, 20), "12h": (10, 20), "1D": (10, 20)}
K = 2


@njit(cache=True)
def _fresh(c, ok, known, price, kind, window, fill, zk, zl):
    n = len(c); m = 0
    for j in range(len(known)):
        p = price[j]; sup = kind[j] == 1; t0 = known[j]
        tmax = min(n - 1, t0 - 2 - K + window - 1)
        if sup and ok[t0] and c[t0] > p:
            if fill:
                zk[m] = t0; zl[m] = j
            m += 1
        for t in range(t0 + 1, tmax + 1):
            if sup:
                if c[t] < p:
                    sup = False
            elif c[t] > p:
                sup = True
                if ok[t]:
                    if fill:
                        zk[m] = t; zl[m] = j
                    m += 1
    return m


@njit(cache=True)
def _qm(o, lo, c, a, ok, known, price, kind, window):
    n = len(c); L = len(known)
    zk = np.empty(L, np.int64); ztop = np.empty(L); zstop = np.empty(L); m = 0
    for j in range(L):
        if kind[j] != 1:
            continue
        tmax = min(n - 1, known[j] - 2 - K + window - 1)
        brk = -1
        for t in range(known[j] + 1, tmax + 1):
            if c[t] < o[t] and c[t] < price[j]:
                brk = t
                break
        if brk < 0:
            continue
        mid = -1; r = j + 1
        while r < L and known[r] <= brk:
            if kind[r] == -1:
                mid = r
            r += 1
        if mid < 0:
            continue
        up = -1
        for t in range(brk + 1, tmax + 1):
            if c[t] > o[t] and c[t] > price[mid]:
                up = t
                break
        if up < 0 or not np.isfinite(a[up]):
            continue
        head = lo[brk]
        for t in range(brk, up + 1):
            if lo[t] < head:
                head = lo[t]
        if head >= price[j] or c[up] <= price[j] or not ok[up]:
            continue
        zk[m] = up; ztop[m] = price[j]; zstop[m] = head - 0.1 * a[up]; m += 1
    return zk[:m], ztop[:m], zstop[:m]


@njit(cache=True)
def _sim_ea(h, lo, c, o, zk, ztop, zstop, wait, hold, rr):
    """zk must hold at most one zone per bar, ascending. Returns entry_bar, exit_bar, entry, stop, exit."""
    n = len(h); nz = len(zk)
    eb = np.empty(nz, np.int64); xb = np.empty(nz, np.int64); en = np.empty(nz); st = np.empty(nz); xp = np.empty(nz)
    m = 0; free_from = 0
    for z in range(nz):
        ka = zk[z]
        if ka < free_from:
            continue                                   # an order is pending or a trade is open: zone ignored
        top = ztop[z]; stop = zstop[z]
        if top - stop <= 0 or top <= 0:
            continue
        e = -1; px = 0.0
        last = min(ka + wait, n - 1)
        for i in range(ka + 1, last + 1):
            if lo[i] <= top:
                e = i; px = min(top, o[i])
                break
        if e < 0:
            free_from = ka + wait                      # order expired unfilled
            continue
        if px <= stop:
            free_from = e                              # opened through the stop: no trade (as the repo)
            continue
        target = px + rr * (px - stop)
        end = min(e + hold, n); done = False; ex = 0; exit_px = 0.0
        for i in range(e, end):
            if lo[i] <= stop:
                exit_px = min(stop, o[i]) if i > e else stop
                ex = i; done = True
                break
            if (h[i] >= target and i > e) or (i == e and c[i] >= target):
                exit_px = max(target, o[i]) if i > e else target
                ex = i; done = True
                break
        if not done:
            ex = end - 1; exit_px = c[ex]
        eb[m] = e; xb[m] = ex; en[m] = px; st[m] = stop; xp[m] = exit_px
        m += 1; free_from = ex
    return eb[:m], xb[:m], en[:m], st[:m], xp[:m]


def oriented(x: pd.DataFrame, side: str) -> pd.DataFrame:
    real = g.clean(x)
    if side == "long":
        return real
    return pd.DataFrame({"open": 1 / real.open, "high": 1 / real.low, "low": 1 / real.high, "close": 1 / real.close}, index=real.index)


def zones(d: pd.DataFrame, setup: str, window: int = WINDOW, first_per_bar: bool = True):
    """(known_at, top, stop) for fresh_v or qm on oriented bars, EMA9 filter applied, sorted by known_at."""
    o, c = d.open.values, d.close.values
    pc = d.close.shift()
    a = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1).rolling(14).mean().values
    e = g.ema(d.close).values
    ok = np.isfinite(a) & (c > e) & (e > np.r_[e[-1], e[:-1]])
    known, price, kind = T._levels(o, c, K)
    if setup == "fresh_v":
        m = _fresh(c, ok, known, price, kind, window, False, np.empty(0, np.int64), np.empty(0, np.int64))
        zk = np.empty(m, np.int64); zl = np.empty(m, np.int64)
        _fresh(c, ok, known, price, kind, window, True, zk, zl)
        top = price[zl]; stop = top - a[zk]
    else:
        zk, top, stop = _qm(o, d.low.values, c, a, ok, known, price, kind, window)
    order = np.argsort(zk, kind="stable"); zk, top, stop = zk[order], top[order], stop[order]
    if first_per_bar and len(zk):
        _, first = np.unique(zk, return_index=True)
        zk, top, stop = zk[first], top[first], stop[first]
    return zk, top, stop


def run(d: pd.DataFrame, z, tf: str, side: str, cost: float, seed=None, repo_order: bool = False, rr: float = 2.0) -> pd.DataFrame:
    zk, top, stop = z
    c = d.close.values
    if seed is not None:
        rng = np.random.default_rng(seed)
        mask = np.ones(len(d), bool); mask[zk] = False; mask[:30] = False; mask[-30:] = False
        j = np.sort(rng.choice(np.nonzero(mask)[0], size=len(zk), replace=False)); base = c[zk]
        perm = rng.permutation(len(zk))
        top, stop, zk = c[j] * (1 + ((top - base) / base)[perm]), c[j] * (1 + ((stop - base) / base)[perm]), j
    wait, hold = PARAMS[tf]
    hh, ll, oo = d.high.values, d.low.values, d.open.values
    if repo_order:
        eb, xb, en, st, xp, _ = T._simulate(hh, ll, c, oo, zk, top, stop, wait, hold, rr, 0)
    else:
        eb, xb, en, st, xp = _sim_ea(hh, ll, c, oo, zk, top, stop, wait, hold, rr)
    if side == "long":
        gross, risk = xp - en, en - st
    else:
        gross, risk = 1 / en - 1 / xp, 1 / st - 1 / en
    return pd.DataFrame(dict(t_in=d.index[eb], t_out=d.index[xb], side=1 if side == "long" else -1, entry=en, stop=st, exit=xp,
                             risk=risk, r=(gross - cost) / risk, r2=(gross - 2 * cost) / risk))


def verify(path: str) -> int:
    import scalp14 as S
    import msnr_gold_robust as mr
    from src.msnr import SETUPS
    from winner_anatomy import utc_to_srv
    m1 = S.load_m1(path)["2019-01-01":"2020-12-31"]
    m1.index = utc_to_srv(m1.index); m1 = m1[~m1.index.duplicated()].sort_index()
    x = m1.resample("1h").agg(S.AGG).dropna()
    bad = 0
    for setup in ("fresh_v", "qm"):
        for side in ("long", "short"):
            d = oriented(x, side)
            ref = mr.filt(SETUPS[setup](d, k=2, storyline_on=False), g.clean(x), d, True, side)
            ref = sorted(ref, key=lambda z: z.known_at)
            zk, top, stop = zones(d, setup, window=10 ** 9, first_per_bar=False)
            same = (len(ref) == len(zk) and np.array_equal(np.array([z.known_at for z in ref]), zk)
                    and np.allclose(sorted(z.top for z in ref), sorted(top)) and np.allclose(sorted(z.stop for z in ref), sorted(stop)))
            print(f"verify {setup} {side}: repo {len(ref)} zones, port {len(zk)} zones, identical: {bool(same)}", flush=True)
            bad += 0 if same else 1
    return bad


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--verify":
        sys.exit(verify(sys.argv[2]))


@njit(cache=True)
def _sim_live(h, lo, c, o, ts, wk, zk, ztop, zstop, wait_s, hold_s, rr):
    """EA order with the live EA's clock rules: the limit order expires `wait_s` seconds after it is placed
    (wall clock, weekends included) and is cancelled for good at the weekend (hard session gate, no re-arm);
    a trade is closed `hold_s` seconds after its entry. ts = bar open time in seconds, wk = week number."""
    n = len(h); nz = len(zk)
    eb = np.empty(nz, np.int64); xb = np.empty(nz, np.int64); en = np.empty(nz); st = np.empty(nz); xp = np.empty(nz)
    m = 0; free_from = 0
    for z in range(nz):
        ka = zk[z]
        if ka < free_from or ka + 1 >= n:
            continue
        top = ztop[z]; stop = zstop[z]
        if top - stop <= 0 or top <= 0:
            continue
        e = -1; px = 0.0; i = ka + 1; t0 = ts[i]; w0 = wk[i]
        while i < n and ts[i] - t0 < wait_s and wk[i] == w0:
            if lo[i] <= top:
                e = i; px = min(top, o[i])
                break
            i += 1
        if e < 0:
            free_from = i - 1
            continue
        if px <= stop:
            free_from = e
            continue
        target = px + rr * (px - stop)
        done = False; ex = e; exit_px = 0.0; j = e
        while j < n and ts[j] - ts[e] < hold_s:
            if lo[j] <= stop:
                exit_px = min(stop, o[j]) if j > e else stop
                ex = j; done = True
                break
            if (h[j] >= target and j > e) or (j == e and c[j] >= target):
                exit_px = max(target, o[j]) if j > e else target
                ex = j; done = True
                break
            j += 1
        if not done:
            ex = min(j, n - 1); exit_px = o[ex] if j < n else c[n - 1]
        eb[m] = e; xb[m] = ex; en[m] = px; st[m] = stop; xp[m] = exit_px
        m += 1; free_from = ex
    return eb[:m], xb[:m], en[:m], st[:m], xp[:m]


def run_live(d: pd.DataFrame, z, tf: str, side: str, cost: float, rr: float = 2.0) -> pd.DataFrame:
    zk, top, stop = z
    wait, hold = PARAMS[tf]
    sec = int(pd.Timedelta(tf).total_seconds())
    ts = (d.index.values.astype("datetime64[s]").astype(np.int64))
    wk = ((ts + 3 * 86400) // (7 * 86400)).astype(np.int64)          # weeks that start on Monday 00:00 server time
    eb, xb, en, st, xp = _sim_live(d.high.values, d.low.values, d.close.values, d.open.values, ts, wk, zk, top, stop,
                                   wait * sec, hold * sec, rr)
    gross, risk = (xp - en, en - st) if side == "long" else (1 / en - 1 / xp, 1 / st - 1 / en)
    return pd.DataFrame(dict(t_in=d.index[eb], t_out=d.index[xb], side=1 if side == "long" else -1, entry=en, stop=st, exit=xp,
                             risk=risk, r=(gross - cost) / risk, r2=(gross - 2 * cost) / risk))
