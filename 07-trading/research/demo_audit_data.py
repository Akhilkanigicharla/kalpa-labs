"""A598 (31 Dec 2026): data for the audit of the gold backtest against the real demo record.

Akhil: "you are giving wrong backtest numbers that's why bot is losing the trades in the live". This file only loads
things: the real demo trades (research/validation/demo-real-trades-2026-12-31.csv, read from the broker's deal lines on
the demo server, times UTC), the test's OANDA 1-minute prices, and Yahoo GC=F futures minutes for the days OANDA's public
file does not reach. Futures are moved onto spot by the gap seen where both exist (a straight line) and, after OANDA
ends, by each day's gap at the real fills, so every figure after OANDA's last bar is marked "futures prices".
Research only: no secrets, no server, no orders."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
REAL = HERE / "validation" / "demo-real-trades-2026-12-31.csv"
SPREAD = 0.20
#--- EA start per version: UTC time of "EA INITIALIZATION COMPLETE" in the bot's own log (server time - 2 h in December)
VERSIONS = [("old bot", "2026-11-27 12:37"), ("v1.4", "2026-12-10 21:51"), ("v1.5", "2026-12-11 21:59"), ("v1.7", "2026-12-18 06:59"),
            ("v1.8", "2026-12-22 08:20"), ("v1.9", "2026-12-22 09:52"), ("v2.0", "2026-12-23 11:39"), ("v2.1", "2026-12-23 15:48"),
            ("v2.2", "2026-12-24 09:38"), ("v2.2b", "2026-12-24 12:21"), ("v2.3", "2026-12-24 14:15"), ("v2.4", "2026-12-25 02:23"),
            ("v2.5", "2026-12-25 03:06"), ("v2.6", "2026-12-25 03:56"), ("v2.6b", "2026-12-25 12:46"), ("v2.7", "2026-12-25 13:40"),
            ("bot off", "2026-12-28 16:45"), ("v2.9", "2026-12-31 09:46")]
#--- what each version could trade (presets Demo_v14 .. Demo_v27): lower setups one at a time and no entry after 15:59 server
#    until v1.7; EMT off from v1.8; risk 0.30% of balance x weight, 0.25% from v2.1; 0.01 lot allowed up to 1.5x / 2x the budget
MSNR = ("fresh_v long 1h", "fresh_v long 2h", "fresh_v short 2h", "fresh_v long 4h", "qm long 1h", "qm long 4h", "qm short 1h")
LOWER = ("Donchian H1", "Donchian M30", "Pullback M15", "Pullback M5")
UPPER = ("Donchian H4", "Volume profile H1", "Williams breakout")


def version_at(t_utc) -> str:
    v = "before the demo"
    for name, start in VERSIONS:
        if pd.Timestamp(t_utc) >= pd.Timestamp(start):
            v = name
    return v


def rules_at(version: str) -> dict:
    """Setups on, lower-frame mode, risk % and min-lot factor for a version name."""
    if version in ("before the demo", "bot off"):
        return dict(setups=(), kmax=0, last_hour=0, risk=0.0, x=0.0)
    if version == "old bot":
        return dict(setups=MSNR, kmax=0, last_hour=0, risk=0.30, x=1.5)
    n = float(version[1:4])
    setups = LOWER + UPPER + (("EMT M5",) if n < 1.8 or n >= 2.7 else ())
    return dict(setups=setups, kmax=1 if n < 1.7 else 2, last_hour=15 if n < 1.7 else 23, risk=0.30 if n < 2.1 else 0.25, x=1.5 if n < 1.7 else 2.0)


def to_srv(t) -> pd.DatetimeIndex:
    from winner_anatomy import utc_to_srv
    return utc_to_srv(pd.DatetimeIndex(t))


def real_trades(path=REAL) -> pd.DataFrame:
    t = pd.read_csv(path, parse_dates=["t_in", "t_out"])
    t["in_srv"] = to_srv(t.t_in).floor("min"); t["out_srv"] = to_srv(t.t_out).floor("min")
    t["ran_on"] = [version_at(x) for x in t.t_in]
    return t


def gc_bars(path) -> pd.DataFrame | None:
    """Yahoo GC=F minutes saved by the workflow (time_utc, open, high, low, close), on the server clock like the test."""
    if not path or not Path(path).exists():
        return None
    d = pd.read_csv(path, parse_dates=["time_utc"]).dropna()
    if not len(d):
        return None
    d = d.set_index(to_srv(d.pop("time_utc")))[["open", "high", "low", "close"]].astype(float)
    return d[~d.index.duplicated()].sort_index()


def basis_points(m: pd.DataFrame, gc: pd.DataFrame, real: pd.DataFrame, spread: float = SPREAD) -> pd.DataFrame:
    """(time, futures - spot): hourly medians where OANDA and futures overlap, and every real fill after OANDA ends."""
    both = gc.close.reindex(m.index).dropna()
    pts = [(both - m.close.reindex(both.index)).resample("1h").median().dropna().rename("gap").to_frame().assign(src="oanda")]
    rows = []
    for _, r in real.iterrows():
        for when, px, is_buy in ((r.in_srv, r.entry, r.side > 0), (r.out_srv, r.exit, r.side < 0)):
            if when > m.index[-1] and when in gc.index:
                rows.append((when, float(gc.open.loc[when]) - (px - spread if is_buy else px)))
    if rows:
        pts.append(pd.DataFrame(rows, columns=["t", "gap"]).set_index("t").assign(src="fill"))
    return pd.concat(pts).sort_index()


def day_gaps(p: pd.DataFrame, t0, g0: float) -> tuple[np.ndarray, np.ndarray]:
    """Knots for the gap after OANDA ends: the line's value at OANDA's last bar, then each day's median gap at the real fills."""
    f = p[p.src == "fill"]; d = f.groupby(f.index.normalize()).gap.median()
    xs = [pd.Timestamp(t0).value] + [(k + pd.Timedelta("12h")).value for k in d.index]
    return np.array(xs, float), np.array([g0] + list(d.values), float)


def splice(m: pd.DataFrame, gc: pd.DataFrame | None, real: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """OANDA to its last bar, then futures minus the gap to spot. The gap is a straight line where both exist; after
    OANDA ends it runs through each day's median gap at the real fills (a line alone drifted $2 to $17 off those fills).
    info says how good the join is; miss_left_out = each fill day predicted from the other days only."""
    info = dict(oanda_first=str(m.index[0]), oanda_last=str(m.index[-1]), futures=None)
    if gc is None or gc.index[-1] <= m.index[-1]:
        return m, info
    p = basis_points(m, gc, real)
    if len(p) < 3:
        info["futures"] = "too few points to join"; return m, info
    days = (p.index - p.index[0]).total_seconds().values / 86400.0
    line = lambda use: np.polyfit(days[use], p.gap.values[use], 1) if days[use].max() - days[use].min() > 1 else (0.0, float(np.median(p.gap.values[use])))
    k, c = line(np.ones(len(p), bool)); res = p.gap.values - (c + k * days)
    k, c = line(np.abs(res) <= max(3 * np.median(np.abs(res)), 0.5))          # second pass without the far points
    fit = lambda idx: c + k * ((idx - p.index[0]).total_seconds().values / 86400.0)
    tail = gc[gc.index > m.index[-1]]; fills = p[p.src == "fill"]; g0 = float(fit(m.index[-1:])[0])
    if len(fills):
        xs, ys = day_gaps(p, m.index[-1], g0); gap = lambda idx: np.interp(idx.as_unit("ns").asi8.astype(float), xs, ys)
    else:
        gap = fit
    out = pd.concat([m, tail.sub(gap(tail.index), axis=0)])
    info.update(futures=f"{tail.index[0]} to {tail.index[-1]}", rows=int(len(tail)), gap_at_join=round(g0, 2), gap_last=round(float(gap(tail.index[-1:])[0]), 2),
                line_per_day=round(float(k), 3), points=int(len(p)), fills_used=int(len(fills)),
                miss_overlap=round(float(np.median(np.abs((p.gap.values - fit(p.index))[(p.src == "oanda").values]))), 2))
    if len(fills):
        info["miss_at_fills"] = round(float(np.median(np.abs(fills.gap.values - gap(fills.index)))), 2); left = []
        for d, g in fills.groupby(fills.index.normalize()):                     # honest check: predict a day from the others
            q = p[~((p.src == "fill") & (p.index.normalize() == d))]
            if (q.src == "fill").any():
                x2, y2 = day_gaps(q, m.index[-1], g0); left += list(np.abs(g.gap.values - np.interp(g.index.as_unit("ns").asi8.astype(float), x2, y2)))
        info["miss_left_out"] = round(float(np.median(left)), 2) if left else None
        info["gap_by_day"] = {str(pd.Timestamp(int(x)).date()): round(float(y), 1) for x, y in zip(xs[1:], ys[1:])}
    return out, info


def walk(o, h, l, a: int, x: int, s: int, entry: float, stop: float, target: float, spread: float = SPREAD, steps=None, hold: int = 0):
    """One trade the way the test fills it (new_families._run): prices are bid, the entry minute's open is moved onto the
    real fill, the stop is checked before the target inside a minute, a jumped stop fills at the open. x = the minute of
    the bot's own close (checked to the end of that minute, else closed at its open); hold > 0 walks that many minutes more.
    steps = [(at R, to R), ...] moves the stop like CProfitLock (first step at least 2 x spread + $0.10 past entry).
    -> (exit price, exit index, kind, best R reached)."""
    n = len(o); risk = abs(entry - stop); d = o[a] - (entry - spread if s > 0 else entry)
    cur = stop; peak = 0.0; end = min(x + hold, n - 1)
    for i in range(a, end + 1):
        adv = (l[i] if s > 0 else h[i] + spread) - d; fav = (h[i] if s > 0 else l[i] + spread) - d
        oi = o[i] - d + (0.0 if s > 0 else spread)
        if (s > 0 and adv <= cur) or (s < 0 and adv >= cur):
            px = cur if i == a or not ((s > 0 and oi < cur) or (s < 0 and oi > cur)) else oi
            return px, i, ("stop" if cur == stop else "moved stop"), peak
        if target == target and ((s > 0 and fav >= target) or (s < 0 and fav <= target)):
            return target, i, "target", peak
        peak = max(peak, s * (fav - entry) / risk)
        for k, (at, to) in enumerate(steps or ()):
            if peak >= at:
                lk = entry + s * (max(to, (2 * spread + 0.10) / risk) if k == 0 else to) * risk
                cur = max(cur, lk) if s > 0 else min(cur, lk)
    return o[end] - d + (0.0 if s > 0 else spread), end, ("own close" if not hold else "still open"), peak
