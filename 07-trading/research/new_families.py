"""A401: nine fixed rules from five strategy families that are not MSNR levels: opening-range breakout, Donchian trend,
Bollinger mean reversion, overnight drift (with its control).

Rules: research/validation/new-families-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/new_families.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import live_gates as L  # noqa: E402

OUT = HERE.parent / "reports" / "new-families-2026-12-05.json"
LISTS = HERE / "validation"
SPREAD, STRESS, MIN_RISK, SPLIT, RECENT, MIN_TRADES = 0.20, 0.40, 1.50, "2018-01-01", "2024-12-05", 200
AGG = {"open": "first", "high": "max", "low": "min", "close": "last"}
NAN = float("nan")


@njit(cache=True)
def _run(o, h, l, closed, ei, side, stop_px, stop_dist, tgt_px, tgt_r, xi, spread, min_risk):
    """Market entry at the open of bar ei; one trade at a time; stop first inside a bar. Prices are bid; a buy enters at
    bid + spread, a sell exits at bid + spread. Returns (signal, entry bar, exit bar, entry, stop, exit price)."""
    n = len(o); m = len(ei); k_ = np.empty(m, np.int64); a_ = np.empty(m, np.int64); b_ = np.empty(m, np.int64)
    en_ = np.empty(m); st_ = np.empty(m); ex_ = np.empty(m); c = 0; last = -1
    for k in range(m):
        i = ei[k]; x = xi[k]
        if i <= last or i >= n or x >= n or x <= i or closed[i]:
            continue
        long = side[k] > 0; en = o[i] + spread if long else o[i]
        if not np.isnan(stop_px[k]):
            st = stop_px[k]
        elif not np.isnan(stop_dist[k]):
            st = en - stop_dist[k] if long else en + stop_dist[k]
        else:                                                   # mirror: stop as far from the entry as the target
            st = en - (tgt_px[k] - en) if long else en + (en - tgt_px[k])
        risk = en - st if long else st - en
        if not risk >= min_risk:
            continue
        tg = tgt_px[k] if not np.isnan(tgt_px[k]) else (NAN if np.isnan(tgt_r[k]) else (en + tgt_r[k] * risk if long else en - tgt_r[k] * risk))
        if not np.isnan(tg) and ((long and tg <= en) or (not long and tg >= en)):
            continue
        ex = NAN; j = i
        while j < x:
            if long:
                if l[j] <= st:
                    ex = min(st, o[j]) if j > i else st; break
                if not np.isnan(tg) and h[j] >= tg:
                    ex = tg; break
            else:
                if h[j] + spread >= st:
                    ex = max(st, o[j] + spread) if j > i else st; break
                if not np.isnan(tg) and l[j] + spread <= tg:
                    ex = tg; break
            j += 1
        if np.isnan(ex):
            ex = o[x] if long else o[x] + spread; j = x
        k_[c] = k; a_[c] = i; b_[c] = j; en_[c] = en; st_[c] = st; ex_[c] = ex; c += 1; last = j
    return k_[:c], a_[:c], b_[:c], en_[:c], st_[:c], ex_[:c]


def trades(m, closed, sig: pd.DataFrame, spread: float) -> pd.DataFrame:
    """sig columns: ei, side, stop_px, stop_dist, tgt_px, tgt_r, xi (sorted by ei)."""
    f = lambda c: sig[c].values.astype(float)
    k, a, b, en, st, ex = _run(m.open.values, m.high.values, m.low.values, closed, sig.ei.values.astype(np.int64), sig.side.values.astype(np.int64),
                               f("stop_px"), f("stop_dist"), f("tgt_px"), f("tgt_r"), sig.xi.values.astype(np.int64), spread, MIN_RISK)
    side = sig.side.values[k]; pnl = (ex - en) * side
    return pd.DataFrame(dict(t_in=m.index[a], t_out=m.index[b], side=np.where(side > 0, "buy", "sell"), entry=np.round(en, 2), stop=np.round(st, 2),
                             exit=np.round(ex, 2), usd_001=np.round(pnl, 2), r=pnl / np.abs(en - st)))


def _sig(ei, side, xi, stop_px=NAN, stop_dist=NAN, tgt_px=NAN, tgt_r=NAN) -> pd.DataFrame:
    d = pd.DataFrame(dict(ei=ei, side=side, stop_px=stop_px, stop_dist=stop_dist, tgt_px=tgt_px, tgt_r=tgt_r, xi=xi))
    return d.sort_values("ei").reset_index(drop=True)


def _at(m, when) -> np.ndarray:
    return np.searchsorted(m.index.values, pd.DatetimeIndex(when).values)


def orb(m, r0, r1, e0, e1, out) -> pd.DataFrame:
    """Opening-range breakout: range r0..r1, first 1-minute close beyond it between e0 and e1, stop at the other side, 1R, out at `out`."""
    rg = m.between_time(r0, r1); day = rg.index.normalize(); g = rg.groupby(day).agg(hi=("high", "max"), lo=("low", "min"), n=("high", "size"))
    g = g[g.n >= 30]; w = m.between_time(e0, e1); wd = w.index.normalize(); hi = g.hi.reindex(wd).values; lo = g.lo.reindex(wd).values
    up = w.close.values > hi; dn = w.close.values < lo; first = pd.Series(np.flatnonzero(up | dn)).groupby(wd[up | dn]).first()
    pos = first.values; t = w.index[pos]; long = up[pos]
    return _sig(_at(m, t) + 1, np.where(long, 1, -1), _at(m, t.normalize() + pd.Timedelta(out)), stop_px=np.where(long, lo[pos], hi[pos]), tgt_r=1.0)


def donchian(m, tf, n_in=20, n_out=10, k_atr=2.0) -> pd.DataFrame:
    b = m.resample(tf).agg(AGG).dropna(); c = b.close; pc = c.shift(1); step = pd.Timedelta(tf)
    atr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1).rolling(n_in).mean()
    up = (c > b.high.rolling(n_in).max().shift(1)).values; dn = (c < b.low.rolling(n_in).min().shift(1)).values
    xl = (c < b.low.rolling(n_out).min().shift(1)).values; xs = (c > b.high.rolling(n_out).max().shift(1)).values
    def nxt(flag):                                               # index of the first later bar where flag is true (len if none)
        out = np.full(len(flag), len(flag)); last = len(flag)
        for i in range(len(flag) - 1, -1, -1):
            out[i] = last
            if flag[i]:
                last = i
        return out
    end = _at(m, b.index + step); end = np.append(end, len(m))
    parts = []
    for flag, side, ex in ((up, 1, nxt(xl)), (dn, -1, nxt(xs))):
        i = np.flatnonzero(flag & ~np.isnan(atr.values))
        parts.append(_sig(end[i], side, end[ex[i]], stop_dist=k_atr * atr.values[i]))
    return pd.concat(parts).sort_values("ei").reset_index(drop=True)


def bollinger(m, tf, trend: bool, n=20, k=2.0, hold=12) -> pd.DataFrame:
    b = m.resample(tf).agg(AGG).dropna(); step = pd.Timedelta(tf); sma = b.close.rolling(n).mean(); sd = b.close.rolling(n).std(ddof=0)
    lo = (b.close < sma - k * sd).values; hi = (b.close > sma + k * sd).values; end = b.index + step
    if trend:
        h1 = m.resample("1h").agg(AGG).dropna().close; up = (h1 > h1.ewm(span=200, adjust=False).mean()); up.index = up.index + pd.Timedelta("1h")
        u = up.reindex(end, method="ffill").values.astype(bool); warm = pd.Series(np.arange(len(h1)) >= 200, index=up.index).reindex(end, method="ffill").fillna(False).values
        lo = lo & u & warm; hi = hi & ~u & warm
    parts = []
    for flag, side in ((lo, 1), (hi, -1)):
        i = np.flatnonzero(flag); parts.append(_sig(_at(m, end[i]), side, _at(m, end[i] + hold * step), tgt_px=sma.values[i]))
    return pd.concat(parts).sort_values("ei").reset_index(drop=True)


def session(m, t_in, t_out, k_atr=1.5) -> pd.DataFrame:
    """Buy at t_in, close at t_out, every day both minutes exist; stop k x ATR(14) of the last closed H1 bar."""
    h = m.resample("1h").agg(AGG).dropna(); pc = h.close.shift(1)
    atr = pd.concat([h.high - h.low, (h.high - pc).abs(), (h.low - pc).abs()], axis=1).max(axis=1).rolling(14).mean(); atr.index = atr.index + pd.Timedelta("1h")
    days = pd.DatetimeIndex(m.index.normalize().unique()); a = days + pd.Timedelta(t_in); z = days + pd.Timedelta(t_out)
    ia = _at(m, a); iz = _at(m, z); ok = (ia < len(m)) & (iz < len(m)); ia, iz, a, z = ia[ok], iz[ok], a[ok], z[ok]
    ok = (m.index[ia] - a < pd.Timedelta("5min")) & (m.index[iz] - z < pd.Timedelta("5min")); d = atr.reindex(a[ok], method="ffill").values
    good = ~np.isnan(d)
    return _sig(ia[ok][good], 1, iz[ok][good], stop_dist=k_atr * d[good])


RULES = {
    "1 ORB London": lambda m: orb(m, "10:00", "10:59", "11:00", "14:59", "18h"),
    "2 ORB New York": lambda m: orb(m, "16:30", "17:29", "17:30", "19:59", "22h"),
    "3 Donchian H4": lambda m: donchian(m, "4h"),
    "4 Donchian D1": lambda m: donchian(m, "1D"),
    "5 Bollinger M5 with trend": lambda m: bollinger(m, "5min", True),
    "6 Bollinger M5 no trend filter": lambda m: bollinger(m, "5min", False),
    "7 Bollinger M15 with trend": lambda m: bollinger(m, "15min", True),
    "8 Overnight long": lambda m: session(m, "30min", "10h"),
    "8b Overnight long from 01:05 (added after the run: gold is shut 00:00-01:00, so rule 8 had 73 trades)": lambda m: session(m, "1h5min", "10h"),
    "9 Day long (control)": lambda m: session(m, "10h", "23h30min"),
}


def stats(t: pd.DataFrame, weeks: float) -> dict:
    f = lambda x: round(float(x.mean()), 3) if len(x) else None
    return dict(trades=int(len(t)), per_week=round(len(t) / weeks, 1), win=round(float((t.r > 0).mean()), 3) if len(t) else None, r=f(t.r),
                r_h1=f(t.r[t.t_in < SPLIT]), r_h2=f(t.r[t.t_in >= SPLIT]), r_recent=f(t.r[t.t_in >= RECENT]), usd=round(float(t.usd_001.sum()), 0),
                buys=[int((t.side == "buy").sum()), f(t.r[t.side == "buy"])], sells=[int((t.side == "sell").sum()), f(t.r[t.side == "sell"])])


def passes(s: dict, control: dict | None = None) -> bool:
    ok = s["trades"] >= MIN_TRADES and all(s[k] is not None and s[k] > 0 for k in ("r_h1", "r_h2", "r_recent", "r_stress"))
    return bool(ok and (control is None or s["r"] - control["r"] >= 0.05))


def closed_mask(m, gs, ge) -> np.ndarray:
    t = L._sec(m.index); g = np.searchsorted(gs, t, "right") - 1
    return (g >= 0) & (t < ge[np.maximum(g, 0)])


def main(path):
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = closed_mask(m, gs, ge); weeks = (m.index[-1] - m.index[0]).days / 7; res = {}; keep = {}
    for name, rule in RULES.items():
        sig = rule(m); t = trades(m, closed, sig, SPREAD); s = stats(t, weeks); s["r_stress"] = stats(trades(m, closed, sig, STRESS), weeks)["r"]
        res[name] = s; keep[name] = t; print(name[:28], s, flush=True)
    for name in res:
        res[name]["pass"] = passes(res[name], res["9 Day long (control)"] if name.startswith("8") else None) and not name.startswith("9")
    for name, t in keep.items():
        if res[name]["pass"]:                                    # proof: every trade of a passer, plus its years and worst drop
            t.assign(r=t.r.round(3)).to_csv(LISTS / f"new-families-trades-{name.split(' ', 1)[1].lower().replace(' ', '-')}-2009-2026.csv", index=False)
            eq = t.r.cumsum(); yr = t.groupby(t.t_in.dt.year).r.sum().round(1)
            res[name].update(worst_drop_r=round(float((eq.cummax() - eq).max()), 1), years_up=int((yr > 0).sum()), years=int(len(yr)), by_year=yr.to_dict(),
                             median_risk_2026=round(float((t.entry - t.stop).abs()[t.t_in >= "2026-01-01"].median()), 1), median_days_held=round(float((t.t_out - t.t_in).dt.total_seconds().median() / 86400), 1))
    print({k[:16]: v["pass"] for k, v in res.items()}); OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
