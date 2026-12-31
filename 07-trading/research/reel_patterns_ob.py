"""Reel patterns and order-block strength as agree filters on the gold bot's own entries (17 Dec 2026), from Akhil's two
reels ("14 candlestick patterns", "Order block strength levels"). Rules: research/reel-patterns-ob-2026-12-17.md section 1
(pre-registered as trials.csv T0040-T0044 before any result).

A filter never trades on its own ("no pattern works alone"): it only keeps a bot trade when a pattern / order block
points the same way just before the bot's entry.

Two modes:
- saved-list mode (no prices needed): pattern events are the repo's saved H1 gold signal lists (A454 hammer/star with
  confirmation, A462 strong order block). Runs anywhere.
- price mode: candlestick families, chart patterns and order-block tiers built from 1-minute prices (the quick-wins
  workflow's OANDA download, /tmp/oanda_m1.parquet).

Usage (from 07-trading): python3 research/reel_patterns_ob.py [oanda_m1.parquet]
Research only, not investment advice. The bot is not changed by this script."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
V = HERE / "validation"
OUT = HERE.parent / "reports" / "reel-patterns-ob-2026-12-17.json"
SPLIT, RECENT = pd.Timestamp("2018-01-01"), pd.Timestamp("2024-12-05")     # same split and "last two years" as new_families.py
SPREAD = 0.20                                                                # doubled spread = $0.20 more a trade
USD_PER_R = 30.0                                                             # $10K at 0.30% risk, as brain_all.py
MIN_TRADES, MIN_GAIN, N_DRAWS = 200, 0.05, 2000
WINDOWS_H = (1, 4, 24)
ATF = "all-timeframes-brain-trades-2009-2026.csv"
# setup name -> (trade list, filter on its strategy column or None). Same files as research/brain_all.py.
B1 = {
    "12h buy": (ATF, "12h buy"),
    "Donchian H4": (ATF, "Donchian H4"),
    "Williams breakout": ("world-cup-williams-trades-2009-2026.csv", None),
    "Volume profile H1": ("volume-profile-tpo-trades-2009-2026.csv", None),
    "Order block strong": ("ob-strength-strong-trades-2009-2026.csv", None),
}
B2_EXTRA = {
    "News drift": (ATF, "News drift"),
    "EMT M5": ("exhaustion-mean-trades-2009-2026.csv", None),
    "Donchian H1": (ATF, "Donchian H1 (H4 trend, Asia/London)"),
    "Donchian M30": (ATF, "Donchian M30 (H4 trend, Asia/London)"),
    "Pullback M15": (ATF, "X 15min entry, H4 exit"),
    "Pullback M5": (ATF, "X 5min entry, H4 exit"),
}
SAVED_EVENTS = {
    "F1 hammer/shooting star + confirmation (A454 list)": "candle-group-trades-2009-2026.csv",
    "F2 strong order block retest (A462 list)": "ob-strength-strong-trades-2009-2026.csv",
}


# ---------------------------------------------------------------- trades, events, the agree rule, scores
def bot_trades(setups: dict, folder: Path = V) -> pd.DataFrame:
    out = []
    for name, (f, filt) in setups.items():
        t = pd.read_csv(folder / f, parse_dates=["t_in"])
        if filt is not None:
            t = t[t.strategy == filt]
        out.append(t[["t_in", "side", "entry", "stop", "r"]].assign(setup=name))
    t = pd.concat(out, ignore_index=True)
    t = t[(t.entry - t.stop).abs() > 0].sort_values("t_in").reset_index(drop=True)
    t["s"] = np.where(t.side == "buy", 1, -1)
    return t


def events_from_list(path: Path) -> pd.DataFrame:
    e = pd.read_csv(path, parse_dates=["t_in"])
    return pd.DataFrame(dict(t=e.t_in, s=np.where(e.side == "buy", 1, -1))).sort_values("t").reset_index(drop=True)


def agree(trades: pd.DataFrame, events: pd.DataFrame, hours: float, same: bool = True) -> np.ndarray:
    """True where an event pointing the trade's way (or the other way, same=False) finished in [t_in - hours, t_in]."""
    keep = np.zeros(len(trades), bool); w = np.timedelta64(int(hours * 3600), "s")
    for s in (1, -1):
        ev = np.sort(events.t[events.s == (s if same else -s)].values.astype("datetime64[ns]"))
        sel = np.flatnonzero(trades.s.values == s)
        if not len(ev) or not len(sel):
            continue
        ti = trades.t_in.values[sel].astype("datetime64[ns]"); k = np.searchsorted(ev, ti, "right") - 1
        ok = k >= 0; keep[sel[ok]] = (ti[ok] - ev[k[ok]]) <= w
    return keep


def score(d: pd.DataFrame) -> dict:
    if not len(d):
        return dict(trades=0)
    d = d.sort_values("t_in"); r = d.r.astype(float)
    f = lambda x: round(float(x.mean()), 3) if len(x) else None
    gain, loss = r[r > 0].sum(), -r[r <= 0].sum()
    eq = (r * USD_PER_R).cumsum()
    stress = r - SPREAD / (d.entry - d.stop).abs()
    return dict(trades=int(len(d)), win=round(float((r > 0).mean()), 3), pf=round(float(gain / loss), 2) if loss > 0 else None, r=f(r),
                usd_10k=round(float(eq.iloc[-1]), 0), max_dd_usd=round(float((eq.cummax() - eq).max()), 0),
                r_before_2018=f(r[d.t_in < SPLIT]), r_after_2018=f(r[d.t_in >= SPLIT]), r_last_2y=f(r[d.t_in >= RECENT]),
                n_last_2y=int((d.t_in >= RECENT).sum()), r_doubled_spread=f(stress))


def beats_random(base_r: np.ndarray, kept_r: np.ndarray, draws: int = N_DRAWS, seed: int = 7) -> float | None:
    """Share of random same-size subsets of the base whose average R is below the kept trades' average."""
    n = len(kept_r)
    if n == 0 or n >= len(base_r):
        return None
    rng = np.random.default_rng(seed); m = np.array([rng.choice(base_r, n, replace=False).mean() for _ in range(draws)])
    return round(float((m < kept_r.mean()).mean()), 3)


def verdict(s: dict, base: dict, pct: float | None) -> str:
    if s.get("trades", 0) and s["r"] < base["r"]:
        return "hurts" if s["trades"] >= MIN_TRADES else "not enough trades (and lower R a trade)"
    if s.get("trades", 0) < MIN_TRADES:
        return "not enough trades"
    ok = all(s[k] is not None and s[k] > 0 for k in ("r_before_2018", "r_after_2018", "r_last_2y", "r_doubled_spread"))
    if ok and s["r"] - base["r"] >= MIN_GAIN and pct is not None and pct >= 0.95:
        return "helps"
    return "no clear gain"


def judge(base: pd.DataFrame, keep: np.ndarray) -> dict:
    b = score(base); k = base[keep]; s = score(k); pct = beats_random(base.r.values, k.r.values)
    by = {n: [int(len(g)), round(float(g.r.mean()), 3)] for n, g in k.groupby("setup")}
    return dict(kept=s, beats_random=pct, verdict=verdict(s, b, pct), kept_by_setup=by)


# ---------------------------------------------------------------- price mode: H1 bars and pattern events
def h1_bars(m: pd.DataFrame) -> pd.DataFrame:
    b = m.resample("1h").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    pc = b.close.shift(1); tr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1)
    b["atr"] = tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean(); b["sma"] = b.close.rolling(20).mean()
    return b


def _ev(b: pd.DataFrame, k: np.ndarray, s) -> pd.DataFrame:
    """Events at the close of bar k (bar start + 1 h)."""
    k = np.asarray(k, dtype=np.int64)
    return pd.DataFrame(dict(t=b.index.values[k] + np.timedelta64(1, "h"), s=np.broadcast_to(s, k.shape).astype(int)))


def candle_events(b: pd.DataFrame) -> dict:
    o, h, l, c, atr, sma = (b[x].values for x in ("open", "high", "low", "close", "atr", "sma"))
    body = np.abs(c - o); rg = h - l; up = h - np.maximum(o, c); lo = np.minimum(o, c) - l; good = (rg > 0) & (body >= 0.05 * rg)
    ham = good & (lo >= 2 * body) & (up <= body); star = good & (up >= 2 * body) & (lo <= body)     # A454 shapes
    sh = lambda x, n: np.r_[np.full(n, np.nan), x[:-n]]
    c1, c2, c3, c4 = sh(c, 1), sh(c, 2), sh(c, 3), sh(c, 4); o1, o2 = sh(o, 1), sh(o, 2); b1, b2 = sh(body, 1), sh(body, 2)
    down3 = (c3 < c4) & (c2 < c3) & (c1 < c2); up3 = (c3 > c4) & (c2 > c3) & (c1 > c2)
    sma1, atr2 = sh(sma, 1), sh(atr, 2)
    bull_eng = (c1 < o1) & (c > o) & (o <= c1) & (c >= o1) & (body > b1) & (c1 < sma1)
    bear_eng = (c1 > o1) & (c < o) & (o >= c1) & (c <= o1) & (body > b1) & (c1 > sma1)
    mid2 = (o2 + c2) / 2
    morning = (c2 < o2) & (b2 >= 0.6 * atr2) & (b1 <= 0.3 * b2) & (c > o) & (c > mid2)
    evening = (c2 > o2) & (b2 >= 0.6 * atr2) & (b1 <= 0.3 * b2) & (c < o) & (c < mid2)
    fam = {"hammer / shooting star": (down3 & ham, up3 & star), "engulfing": (bull_eng, bear_eng), "morning / evening star": (morning, evening)}
    return {n: pd.concat([_ev(b, np.flatnonzero(bu), 1), _ev(b, np.flatnonzero(be), -1)]).sort_values("t").reset_index(drop=True) for n, (bu, be) in fam.items()}


def pivots(h: np.ndarray, l: np.ndarray, k: int = 3) -> tuple[np.ndarray, np.ndarray]:
    """Swing highs / lows: the bar's high (low) beats the k bars on each side (ties to the left count as beaten).
    A pivot at j is only known at the close of bar j + k."""
    n = len(h); ph, pl = [], []
    for j in range(k, n - k):
        if h[j] > h[j - k:j].max() and h[j] >= h[j + 1:j + k + 1].max():
            ph.append(j)
        if l[j] < l[j - k:j].min() and l[j] <= l[j + 1:j + k + 1].min():
            pl.append(j)
    return np.array(ph, np.int64), np.array(pl, np.int64)


def _break(c: np.ndarray, start: int, level: float, s: int, stop_level: float, span: int = 30) -> int:
    """First bar from `start` (within `span`) closing beyond `level` in direction s; -1 if none or if a close went past
    `stop_level` the other way first (pattern broken)."""
    for i in range(start, min(start + span, len(c))):
        if (s == 1 and c[i] < stop_level) or (s == -1 and c[i] > stop_level):
            return -1
        if (s == 1 and c[i] > level) or (s == -1 and c[i] < level):
            return i
    return -1


def chart_events(b: pd.DataFrame, k: int = 3) -> dict:
    h, l, c, atr = (b[x].values for x in ("high", "low", "close", "atr"))
    ph, pl = pivots(h, l, k); out = {"double bottom / triple top": [], "inverse H&S / H&S": [], "bull / bear flag": [], "descending triangle": []}
    # double bottom (buy): two pivot lows in a row within 0.5 ATR, 5+ bars apart; neckline = highest high between
    for a, z in zip(pl[:-1], pl[1:]):
        if z - a >= 5 and np.isfinite(atr[z]) and abs(l[a] - l[z]) <= 0.5 * atr[z]:
            i = _break(c, z + k, h[a:z + 1].max(), 1, min(l[a], l[z]))
            if i >= 0:
                out["double bottom / triple top"].append((i, 1))
    # triple top (sell): three pivot highs in a row within 0.5 ATR; neckline = lowest low between the first and the third
    for a, m_, z in zip(ph[:-2], ph[1:-1], ph[2:]):
        hs = h[[a, m_, z]]
        if np.isfinite(atr[z]) and hs.max() - hs.min() <= 0.5 * atr[z]:
            i = _break(c, z + k, l[a:z + 1].min(), -1, hs.max())
            if i >= 0:
                out["double bottom / triple top"].append((i, -1))
    # head and shoulders (sell) / inverse (buy)
    for piv, s in ((ph, -1), (pl, 1)):
        x = h if s == -1 else l
        for a, m_, z in zip(piv[:-2], piv[1:-1], piv[2:]):
            if not np.isfinite(atr[z]):
                continue
            head = (x[m_] - max(x[a], x[z])) if s == -1 else (min(x[a], x[z]) - x[m_])
            if head >= 0.5 * atr[z] and abs(x[a] - x[z]) <= 1.0 * atr[z]:
                neck = l[a:z + 1].min() if s == -1 else h[a:z + 1].max()
                i = _break(c, z + k, neck, s, x[m_])
                if i >= 0:
                    out["inverse H&S / H&S"].append((i, s))
    # flags: pole >= 3 ATR within 8 bars ending at a new 8-bar extreme, then a 5-20 bar flag inside the pole's top half
    n = len(c)
    for e in range(8, n - 6):
        if not np.isfinite(atr[e]):
            continue
        for s in (1, -1):
            if s == 1:
                pole = h[e] - l[e - 8:e + 1].min()
                if not (h[e] >= h[e - 8:e].max() and pole >= 3 * atr[e]):
                    continue
            else:
                pole = h[e - 8:e + 1].max() - l[e]
                if not (l[e] <= l[e - 8:e].min() and pole >= 3 * atr[e]):
                    continue
            for i in range(e + 6, min(e + 22, n)):
                fh, fl = h[e + 1:i].max(), l[e + 1:i].min()
                if s == 1 and (fh > h[e] or fl < h[e] - 0.5 * pole):
                    break
                if s == -1 and (fl < l[e] or fh > l[e] + 0.5 * pole):
                    break
                if (s == 1 and c[i] > fh) or (s == -1 and c[i] < fl):
                    out["bull / bear flag"].append((i, s)); break
    # descending triangle (sell): two pivot lows in a row within 0.3 ATR (flat support), the last two pivot highs before
    # the second low falling by 0.3 ATR or more; signal: close below the support
    for a, z in zip(pl[:-1], pl[1:]):
        if not np.isfinite(atr[z]) or abs(l[a] - l[z]) > 0.3 * atr[z]:
            continue
        hs = ph[ph < z]
        if len(hs) >= 2 and h[hs[-2]] - h[hs[-1]] >= 0.3 * atr[z]:
            i = _break(c, z + k, min(l[a], l[z]), -1, h[hs[-1]])
            if i >= 0:
                out["descending triangle"].append((i, -1))
    res = {}
    for name, rows in out.items():
        rows = sorted(set(rows))
        res[name] = (_ev(b, [r[0] for r in rows], [r[1] for r in rows]) if rows else pd.DataFrame(dict(t=pd.DatetimeIndex([]), s=[])))
    return res


def ob_zones(b: pd.DataFrame, alive: int = 48) -> pd.DataFrame:
    """A462 zones with their tier: demand (s=1) / supply (s=-1), price band [lo, hi], live from the close of bar k+3 for
    `alive` H1 bars or until an H1 close beyond the far side."""
    sys.path.insert(0, str(HERE))
    from ob_strength import grade                                            # the A462 grading, unchanged
    o, h, l, c, atr = (b[x].values for x in ("open", "high", "low", "close", "atr")); idx = b.index.values; rows = []
    for k in range(14, len(b) - 4):
        for s in (1, -1):
            g = grade(o, h, l, c, atr, k, s)
            if g is None:
                continue
            a, z = k + 4, min(k + 4 + alive, len(b))
            dead = np.flatnonzero(c[a:z] < l[k]) if s == 1 else np.flatnonzero(c[a:z] > h[k])
            last = a + int(dead[0]) if len(dead) else z - 1      # A585: dies at the CLOSE of the bar that broke it, not at its open
            if last >= a:
                rows.append((idx[a], idx[last] + np.timedelta64(1, "h"), l[k], h[k], s, g))
    return pd.DataFrame(rows, columns=["t0", "t1", "lo", "hi", "s", "tier"]).sort_values("t0").reset_index(drop=True)


def in_zone(trades: pd.DataFrame, zones: pd.DataFrame, max_life_h: int = 60) -> np.ndarray:
    """True where the trade enters inside a live same-side zone (t0 <= t_in < t1, lo <= entry <= hi)."""
    keep = np.zeros(len(trades), bool)
    if not len(zones):
        return keep
    t0 = zones.t0.values.astype("datetime64[ns]"); life = np.timedelta64(max_life_h, "h")
    for j, (t, e, s) in enumerate(zip(trades.t_in.values.astype("datetime64[ns]"), trades.entry.values, trades.s.values)):
        a, z = np.searchsorted(t0, t - life), np.searchsorted(t0, t, "right")
        zz = zones.iloc[a:z]
        keep[j] = bool(((zz.s.values == s) & (zz.t1.values.astype("datetime64[ns]") > t) & (zz.lo.values <= e) & (e <= zz.hi.values)).any())
    return keep


# ---------------------------------------------------------------- run
def saved_list_mode(b1: pd.DataFrame, b2: pd.DataFrame) -> dict:
    res = {}
    for name, f in SAVED_EVENTS.items():
        ev = events_from_list(V / f); is_ob = name.startswith("F2")
        base1 = b1[b1.setup != "Order block strong"].reset_index(drop=True) if is_ob else b1
        base2 = b2[b2.setup != "Order block strong"].reset_index(drop=True) if is_ob else b2
        r = dict(events=int(len(ev)), base="B1 without setup 30" if is_ob else "B1", base_score=score(base1))
        for w in WINDOWS_H:
            r[f"B1 within {w}h"] = judge(base1, agree(base1, ev, w))
            r[f"B2 within {w}h"] = judge(base2, agree(base2, ev, w))
        r["B1 opposite-direction event within 4h (info)"] = judge(base1, agree(base1, ev, 4, same=False))
        r["judged"] = r["B1 within 4h"]["verdict"]
        res[name] = r
    ev = pd.concat([events_from_list(V / f) for f in SAVED_EVENTS.values()]).sort_values("t").reset_index(drop=True)
    base = b1[b1.setup != "Order block strong"].reset_index(drop=True)
    res["F1 or F2 (info)"] = {f"B1 without setup 30 within {w}h": judge(base, agree(base, ev, w)) for w in WINDOWS_H}
    return res


def price_mode(path: str, b1: pd.DataFrame, b2: pd.DataFrame) -> dict:
    sys.path.insert(0, str(HERE)); sys.path.insert(0, str(V))
    import live_gates as L
    m = L.load(path); b = h1_bars(m); res = {"prices": f"{m.index[0]} to {m.index[-1]}"}
    for fam, ev in candle_events(b).items():
        res["T0042 " + fam] = dict(events=int(len(ev)), **{f"B1 within {w}h": judge(b1, agree(b1, ev, w)) for w in WINDOWS_H}, judged_window_h=4)
        res["T0042 " + fam]["judged"] = res["T0042 " + fam]["B1 within 4h"]["verdict"]
    for fam, ev in chart_events(b).items():
        res["T0043 " + fam] = dict(events=int(len(ev)), **{f"B1 within {w}h": judge(b1, agree(b1, ev, w)) for w in WINDOWS_H}, judged_window_h=24)
        res["T0043 " + fam]["judged"] = res["T0043 " + fam]["B1 within 24h"]["verdict"]
    z = ob_zones(b)
    for tier in ("weak", "normal", "strong"):
        zt = z[z.tier == tier]; k1 = in_zone(b1, zt)
        res["T0044 OB " + tier] = dict(zones=int(len(zt)), B1=judge(b1, k1), B2=judge(b2, in_zone(b2, zt)))
        res["T0044 OB " + tier]["judged"] = res["T0044 OB " + tier]["B1"]["verdict"]
    return res


def main(price_path: str | None = None, out: Path = OUT) -> dict:
    b1 = bot_trades(B1); b2 = bot_trades({**B1, **B2_EXTRA})
    res = dict(note="Research only. Agree filters on the bot's own entries; patterns never trade alone.",
               data="repo trade lists in research/validation (2009-03 to 2026-12-04, server clock, spread $0.20 in each list); "
                    "$10K at 0.30% risk = $30 a 1R, no lot rounding; doubled spread approximated as r - 0.20 / stop distance",
               caveats=["Saved event lists are the A454/A462 trade lists, thinned by one-trade-at-a-time, market-closed gates and the "
                        "$1.50 minimum stop (A454 337 of 415 signals, A462 277 of 460), so they under-count pattern events.",
                        "v1.5 brain gate (News drift, EMT) and A443 tree gate (lower-timeframe members) need prices; B2 is ungated."],
               bases={"B1 v1.5 core (5 setups v1.5 runs without a brain block)": score(b1), "B2 all 11 members, no gates (info)": score(b2),
                      "B1 per setup": {n: score(g) for n, g in b1.groupby("setup")}},
               saved_list_mode=saved_list_mode(b1, b2))
    if price_path and Path(price_path).exists():
        res["price_mode"] = price_mode(price_path, b1, b2)
    else:
        res["price_mode"] = "not run: needs OANDA 1-minute gold prices (quick-wins workflow download step); T0042-T0044 stay pre-registered"
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(res, indent=1, default=str))
    return res


if __name__ == "__main__":
    r = main(*sys.argv[1:2])
    print(json.dumps(r["bases"], indent=1))
    for n, d in r["saved_list_mode"].items():
        print(n, d.get("judged"))
