"""A630: prices, bars and indicators for the learning loop. Everything a rule reads comes from bars that have closed.

Clock: New York + 7 hours, the demo broker's server clock, so a day ends at 5 PM New York."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import sim

MIN = {"M15": 15, "M30": 30, "H1": 60, "H4": 240, "D1": 1440}


def to_server(utc) -> pd.DatetimeIndex:
    t = pd.DatetimeIndex(utc); t = t.tz_localize("UTC") if t.tz is None else t
    return (t.tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")).as_unit("ns")


def true_range(h, l, c):
    p = np.r_[c[0], c[:-1]]; return np.maximum(h - l, np.maximum(abs(h - p), abs(l - p)))


def wilder(x, n):
    return pd.Series(x).ewm(alpha=1 / n, adjust=False, min_periods=n).mean().values


class Market:
    """m1: open high low close on a server-time index (1-minute bars, or 5-minute bars in the shadow run)."""

    def __init__(self, m1: pd.DataFrame, step: int = 1):
        self.idx = pd.DatetimeIndex(m1.index).as_unit("ns"); self.step = step
        self.o, self.h, self.l, self.c = (m1[k].values.astype(float) for k in ("open", "high", "low", "close"))
        self.slip = sim.slip_array(self.idx); self._bars: dict = {}; self._memo: dict = {}
        self.year = self.idx.year.values

    def bars(self, tf: str) -> pd.DataFrame:
        if tf not in self._bars:
            w = pd.DataFrame(dict(open=self.o, high=self.h, low=self.l, close=self.c), index=self.idx).resample(f"{MIN[tf]}min")
            b = w.agg(dict(open="first", high="max", low="min", close="last")).dropna()
            b["end"] = b.index + pd.Timedelta(minutes=MIN[tf])
            b["next"] = np.searchsorted(self.idx.values, b.end.values, "left")          # first minute after the bar closed
            b["atr"] = wilder(true_range(b.high.values, b.low.values, b.close.values), 14)
            self._bars[tf] = b
        return self._bars[tf]

    def memo(self, name, make):
        if name not in self._memo:
            self._memo[name] = make()
        return self._memo[name]

    def rsi(self, tf, n):
        def make():
            d = np.diff(self.bars(tf).close.values, prepend=np.nan); d[0] = 0
            up, dn = wilder(np.maximum(d, 0), n), wilder(np.maximum(-d, 0), n)
            return 100 - 100 / (1 + up / np.maximum(dn, 1e-12))
        return self.memo(("rsi", tf, n), make)

    def ema(self, tf, n):
        return self.memo(("ema", tf, n), lambda: self.bars(tf).close.ewm(span=n, adjust=False, min_periods=n).mean().values)

    def adx(self, tf):
        def make():
            b = self.bars(tf); up = np.diff(b.high.values, prepend=b.high.values[0]); dn = -np.diff(b.low.values, prepend=b.low.values[0])
            a = b.atr.values; pdi = 100 * wilder(np.where((up > dn) & (up > 0), up, 0), 14) / a; mdi = 100 * wilder(np.where((dn > up) & (dn > 0), dn, 0), 14) / a
            dx = 100 * abs(pdi - mdi) / np.maximum(pdi + mdi, 1e-12); return pd.Series(dx).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().values
        return self.memo(("adx", tf), make)

    def vol_rank(self):
        """Where the last closed day's ATR (in % of price) stands in the last 250 days, 0 to 1."""
        def make():
            b = self.bars("D1"); return (b.atr / b.close).rolling(250, min_periods=120).rank(pct=True).values
        return self.memo("vol_rank", make)

    def last_closed(self, tf, when) -> np.ndarray:
        """Row of the newest tf bar that had closed at each moment (-1: none yet)."""
        return np.searchsorted(self.bars(tf).end.values, np.asarray(when, dtype="datetime64[ns]"), "right") - 1


def load_parquet(path) -> pd.DataFrame:
    """time_utc open high low close, 1-minute, as the workflow saves it."""
    d = pd.read_parquet(path); d.index = to_server(pd.DatetimeIndex(d.time_utc)); d = d[["open", "high", "low", "close"]]
    return d[~d.index.duplicated()].sort_index()
