"""Drive folder bots, each backtested ON ITS OWN as a standalone strategy (Akhil, 3 Dec 2026:
"take it as separate and test it now").

Source files (Akhil's Drive folder, read as DATA only; reviewed in research/drive-folder-review-2026-12-03.md).
None has a licence, so NO code is copied: every rule below is re-implemented from a plain reading of the file.
Where the original is buggy, the evident intent is implemented and the choice is listed in CHOICES.

Honesty rules (same for every bot):
  * signals use closed bars only; entry at the NEXT bar's open (stop orders: at the stop price inside the next bar)
  * inside a bar the stop is checked before the target (worst case); a gap through the stop fills at the open
  * cost $0.40 per round trip per oz (our engine's gold cost), plus a 2x run ($0.80)
  * E8-style account: $10K, 0.30% risk ($30) per trade, no compounding, no new entries after a -1.5% day
  * E8 breaches counted: days whose worst point (closed + open loss at the bar extreme) is <= -2.5% of the
    day-start balance, and days the account touches <= $9,200 (8% static max loss)
  * random-entry baseline: every trade re-entered at a random bar with the same side, stop and target, 20 seeds
Data: gold H1 2 years (Yahoo GC=F cache, same file as our final E8 run), gold H1 2004-2025 (/tmp/data20/xau1h.jsonl,
broker server time), gold M15 last ~60 days (Yahoo).  M15/M5 bots are run on H1 because that is the lowest free
timeframe with 2+ years; this changes what "a candle" means and is reported as a limit.
WakaWaka (no-stop martingale grid, FX crosses) is simulated only to SHOW its risk.  Research code, not advice.
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

COST = 0.40
RISK_USD = 30.0           # 0.30% of $10K
START = 10_000.0
DAY_STOP = 0.015
E8_DAY = 0.025
E8_FLOOR = 9_200.0
SEEDS = 20

CHOICES = {
    "all": "Each EA's own guards (3% day, $9,100/$9,000 floors, lot caps) are replaced by the one E8 account layer, so "
           "the bots are compared on equal terms. Spread and news filters are not testable (no history); the cost "
           "model is charged instead. Server time = New York time + 7 h (the usual MT5 gold server).",
    "goldtrend": "Faithful, including the $3-$8 stop clamp (at 2025-26 prices the stop is almost always the $8 cap). "
                 "Marubozu trail checked at bar closes (the EA does it every tick; a bar-close check cannot look ahead).",
    "ict_sweep": "Faithful. The dead 'break-up' path is kept as written (it can never pass the RR check). H4 bias = "
                 "last CLOSED H4 close vs H4 EMA50.",
    "hybrid": "Intent: the zigzag is updated on every closed bar (the EA skips it outside the session / during the "
              "loss pause, which looks unintended). The 2-loss pause is implemented properly (the EA reads deal profit "
              "without selecting it). Stops/targets are fixed from the signal bar close as in the EA; risk is sized "
              "on that distance. Trailing is off by default and stays off. Chart timeframe not stated: H1 used.",
    "raja": "Intent of the swing-id bug: one signal per pivot per side (pivot identified by its bar), pivot age "
            "measured correctly (<= 1 bar). Close-on-opposite done before the max-position check (intended order). "
            "Trail $5 start / $2 distance (500/200 points on 2-digit gold), checked at bar closes. Timeframe H1.",
    "fib": "File is truncated: implemented its stated rules. Newest swing in the 58-bar window (the code ends on "
           "the oldest). Cooldown 2 bars after a stop / 1 after a target (inputs; function missing in the file). "
           "A buy-stop that the next bar opens above is rejected (as the broker would). Correct 0.30% sizing (the "
           "file's lot formula is 100x off). Stated timeframe M5/M15: run on H1 (2y, 21y) and M15 (60 days).",
    "architecture": "Kalpa's own A315 regime/trend/setup code (research/ea_design_gold.py) reused, 1 pip = $1 as in "
                    "A315 (the only reading where the doc's ATR/stop/swing numbers fit 2025 gold); setup + trigger "
                    "on H1 (no 2y M15/M5 data); 21y run uses the doc numbers scaled by ATR (A315 'scaled'). Exits "
                    "per the doc: SL max(1.5 ATR, swing+15 pips) min 30, skip > 80; 50% at 1.5R + SL to entry+2 "
                    "pips; rest trails clamp(0.75 ATR, 20, 50) pips; TP2 2.5R; 3 trades a day; 3 losses = 1 bar pause.",
    "wakawaka": "Intent: each grid level's lot = previous level x multiplier (1, 2, 2, 2, 1.6...), one level per bar, "
                "added when price is one step past the DEEPEST level (the code re-adds every bar on buys). Margin check "
                "assumes 1:100 leverage; stop-out at 50% margin level. Run on H1 (2y) and daily (2004+), not M15.",
}


# ----------------------------------------------------------------- data
def server_time(idx_utc: pd.DatetimeIndex) -> pd.DatetimeIndex:
    ny = pd.DatetimeIndex(idx_utc).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    return ny + pd.Timedelta("7h")


def _frame(d: pd.DataFrame, srv: pd.DatetimeIndex) -> pd.DataFrame:
    d = d[["open", "high", "low", "close"]].astype(float).copy()
    d["srv"] = srv
    return d


def load_gold_2y(path="/tmp/gc_h1_730d.parquet") -> pd.DataFrame:
    p = Path(path)
    if not p.exists():
        import gold_ema9_msnr as g
        import yfinance as yf
        x = yf.download("GC=F", period="730d", interval="1h", progress=False, auto_adjust=False)
        x.columns = [c[0] if isinstance(c, tuple) else c for c in x.columns]
        x = g.clean(x)
        x.index = x.index.tz_convert("UTC").tz_localize(None)
        x.to_parquet(p)
    d = pd.read_parquet(p)
    return _frame(d, server_time(d.index))


def load_gold_21y(path="/tmp/data20/xau1h.jsonl") -> pd.DataFrame:
    y = pd.read_json(path, lines=True)
    srv = pd.to_datetime(y.Date, format="%Y.%m.%d %H:%M")
    y = y.rename(columns=str.lower).drop(columns=["date", "volume"], errors="ignore")
    ny = (srv - pd.Timedelta("7h")).dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
    ok = ny.notna().values
    y, srv = y[ok], srv[ok]
    y.index = pd.DatetimeIndex(ny[ok]).tz_convert("UTC").tz_localize(None)
    d = _frame(y, pd.DatetimeIndex(srv))
    d = d[~d.index.duplicated()].sort_index()
    return d[(d.high >= d.low) & (d.close > 0)]


def load_gold_m15(path="/tmp/gc_m15_60d.parquet") -> pd.DataFrame:
    p = Path(path)
    if not p.exists():
        import gold_ema9_msnr as g
        import yfinance as yf
        x = yf.download("GC=F", period="60d", interval="15m", progress=False, auto_adjust=False)
        x.columns = [c[0] if isinstance(c, tuple) else c for c in x.columns]
        x = g.clean(x)
        x.index = x.index.tz_convert("UTC").tz_localize(None)
        x.to_parquet(p)
    d = pd.read_parquet(p)
    return _frame(d, server_time(d.index))


# ----------------------------------------------------------------- indicators (causal, MT5-style)
def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().values


def atr(d: pd.DataFrame, n=14):
    pc = d.close.shift()
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n, min_periods=n).mean().values          # MT5 iATR = simple average of true range


def adx(d: pd.DataFrame, n=14):
    up, dn = d.high.diff(), -d.low.diff()
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    ndm = np.where((dn > up) & (dn > 0), dn, 0.0)
    pc = d.close.shift()
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    a = 1 / n
    trs = tr.ewm(alpha=a, adjust=False).mean()
    pdi = 100 * pd.Series(pdm, index=d.index).ewm(alpha=a, adjust=False).mean() / trs
    ndi = 100 * pd.Series(ndm, index=d.index).ewm(alpha=a, adjust=False).mean() / trs
    dx = 100 * (pdi - ndi).abs() / (pdi + ndi).replace(0, np.nan)
    return dx.ewm(alpha=a, adjust=False).mean().values


def rsi(c, n):
    s = pd.Series(c)
    d = s.diff()
    g = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    l_ = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + g / l_.replace(0, np.nan))).values


def h4_close_ema_bias(d: pd.DataFrame, n=50):
    """For each H1 bar i (decision at its close): +1/-1/0 = last CLOSED H4 close vs that bar's H4 EMA(n)."""
    h4 = d[["open", "high", "low", "close"]].resample("4h", label="left", closed="left").agg(
        dict(open="first", high="max", low="min", close="last")).dropna()
    e = ema(h4.close.values, n)
    b = pd.DataFrame({"t_close": (h4.index + pd.Timedelta("4h")).astype("datetime64[ns]"),
                      "bias": np.sign(h4.close.values - e)})
    q = pd.DataFrame({"t": (d.index + pd.Timedelta("1h")).astype("datetime64[ns]")})   # H1 bar close time
    m = pd.merge_asof(q, b, left_on="t", right_on="t_close", direction="backward")
    return m.bias.fillna(0).values


# ----------------------------------------------------------------- generic position + bar check
@dataclass
class Pos:
    side: int
    entry: float
    sl: float
    tp: float | None
    k_in: int
    size_dist: float                  # price distance the lot was sized on ($30 at this distance)
    sl0: float = 0.0
    tp0: float | None = None
    mae: float = 0.0
    frac: float = 1.0
    realized: float = 0.0             # price move already banked by partial closes (per full size)
    tp1: float | None = None
    be: float = 0.0
    st: dict = field(default_factory=dict)

    def __post_init__(self):
        self.sl0, self.tp0 = self.sl, self.tp


def check_bar(p: Pos, o, h, l_, j: int, first: bool):
    """Exit inside bar j? Stop first (worst case), gaps fill at the open. Returns (price, reason) or None."""
    s = p.side
    if s == 1:
        if not first and o[j] <= p.sl:
            p.mae = max(p.mae, p.entry - o[j])
            return o[j], "sl"
        if not first and p.tp is not None and o[j] >= p.tp:
            return o[j], "tp"
        if l_[j] <= p.sl:
            p.mae = max(p.mae, p.entry - p.sl)
            return p.sl, "sl"
        p.mae = max(p.mae, p.entry - l_[j])
        if p.tp1 is not None and p.frac == 1.0 and h[j] >= p.tp1:
            p.realized += 0.5 * (p.tp1 - p.entry)
            p.frac, p.sl = 0.5, p.entry + p.be
        if p.tp is not None and h[j] >= p.tp:
            return p.tp, "tp"
    else:
        if not first and o[j] >= p.sl:
            p.mae = max(p.mae, o[j] - p.entry)
            return o[j], "sl"
        if not first and p.tp is not None and o[j] <= p.tp:
            return o[j], "tp"
        if h[j] >= p.sl:
            p.mae = max(p.mae, p.sl - p.entry)
            return p.sl, "sl"
        p.mae = max(p.mae, h[j] - p.entry)
        if p.tp1 is not None and p.frac == 1.0 and l_[j] <= p.tp1:
            p.realized += 0.5 * (p.entry - p.tp1)
            p.frac, p.sl = 0.5, p.entry - p.be
        if p.tp is not None and l_[j] <= p.tp:
            return p.tp, "tp"
    return None


def close_trade(p: Pos, k_out: int, price: float, reason: str) -> dict:
    move = p.realized + p.frac * (price - p.entry) * p.side
    if reason == "sl" and (price - p.entry) * p.side > 0:
        reason = "trail/BE"
    risk = RISK_USD
    if p.st.get("max_lot"):                             # the EA's own lot cap (1 lot = 100 oz)
        risk = min(RISK_USD, p.st["max_lot"] * 100 * p.size_dist)
    return dict(k_in=p.k_in, k_out=k_out, side=p.side, entry=p.entry, exit=price, sl0=p.sl0, tp0=p.tp0,
                size_dist=p.size_dist, move=move, mae=p.mae, reason=reason, risk_usd=risk,
                max_lot=p.st.get("max_lot"))


def arrays(d):
    return d.open.values, d.high.values, d.low.values, d.close.values


def srv_hour(d):
    return pd.DatetimeIndex(d.srv).hour.values


# ----------------------------------------------------------------- 1. GoldTrend (EMA20/50 pullback, Marubozu trail)
def goldtrend(d: pd.DataFrame) -> list[dict]:
    o, h, l_, c = arrays(d)
    n = len(d)
    ef, es, at = ema(c, 20), ema(c, 50), atr(d, 14)
    hr = srv_hour(d)
    day = pd.DatetimeIndex(d.srv).normalize().values
    trades, pos, per_day = [], None, {}
    for i in range(n):
        if pos is not None:
            ex = check_bar(pos, o, h, l_, i, first=(i == pos.k_in))
            if ex:
                trades.append(close_trade(pos, i, *ex))
                pos = None
            elif np.isfinite(at[i]):                                   # Marubozu trail at the bar close
                rng, body = h[i] - l_[i], abs(c[i] - o[i])
                maru = rng >= 1.3 * at[i] and rng > 0 and body / rng >= 0.65 and np.sign(c[i] - o[i]) == pos.side
                prog = (c[i] - pos.entry) * pos.side / abs(pos.tp0 - pos.entry)
                if not pos.st.get("maru") and maru and prog >= 0.8:
                    pos.st["maru"], pos.tp = True, None
                if pos.st.get("maru"):
                    ns = c[i] - pos.side * at[i]
                    if (ns - pos.sl) * pos.side > 0:
                        pos.sl = ns
        if pos is not None or i + 1 >= n or not np.isfinite(at[i]) or i < 50:
            continue
        if not (7 <= hr[i + 1] < 17) or per_day.get(day[i + 1], 0) >= 3:
            continue
        dirn = 1 if ef[i] > es[i] else (-1 if ef[i] < es[i] else 0)
        if dirn == 0 or min(abs(h[i] - ef[i]), abs(l_[i] - ef[i])) > 2.5:
            continue
        if np.sign(c[i] - o[i]) != dirn or abs(c[i] - o[i]) < 0.5:
            continue
        sd = min(max(1.5 * at[i], 3.0), 8.0)
        en = o[i + 1]
        pos = Pos(dirn, en, en - dirn * sd, en + dirn * 2 * sd, i + 1, sd, st={"max_lot": 0.10})  # InpLotCap
        per_day[day[i + 1]] = per_day.get(day[i + 1], 0) + 1
    if pos is not None:
        trades.append(close_trade(pos, n - 1, c[n - 1], "eod"))
    return trades


# ----------------------------------------------------------------- 2. XAUUSD_ICT_Sweep_EA
def pivot_flags(h, l_, k, strict=False):
    """Swing at s: no neighbour within k bars beyond it (equal allowed unless strict). Known at s+k."""
    n = len(h)
    ph, pl = np.zeros(n, bool), np.zeros(n, bool)
    for s in range(k, n - k):
        wh, wl = np.r_[h[s - k:s], h[s + 1:s + k + 1]], np.r_[l_[s - k:s], l_[s + 1:s + k + 1]]
        ph[s] = (wh < h[s]).all() if strict else (wh <= h[s]).all()
        pl[s] = (wl > l_[s]).all() if strict else (wl >= l_[s]).all()
    return ph, pl


def ict_sweep(d: pd.DataFrame) -> list[dict]:
    o, h, l_, c = arrays(d)
    n = len(d)
    at = atr(d, 14)
    bias = h4_close_ema_bias(d, 50)
    ph, pl = pivot_flags(h, l_, 5)
    hr = srv_hour(d)
    trades, pos = [], None
    last_ph = last_pl = -1
    for i in range(n):
        s = i - 5                                                     # newest bar whose 5 right bars are closed
        if s >= 0 and ph[s]:
            last_ph = s
        if s >= 0 and pl[s]:
            last_pl = s
        if pos is not None:
            ex = check_bar(pos, o, h, l_, i, first=(i == pos.k_in))
            if ex:
                trades.append(close_trade(pos, i, *ex))
                pos = None
        if pos is not None or i + 1 >= n or i < 130 or not np.isfinite(at[i]):
            continue
        if not (6 <= hr[i + 1] < 21):
            continue
        if last_ph < i - 119 or last_pl < i - 119 or last_ph < 0 or last_pl < 0:
            continue
        swh, swl = h[last_ph], l_[last_pl]
        rng = h[i] - l_[i]
        if rng <= 0:
            continue
        en = o[i + 1]
        mn, mx = l_[i - 5:i + 1].min(), h[i - 5:i + 1].max()
        if mn < swl and c[i] > swl and (((c[i] - l_[i]) / rng >= 0.5 and c[i] > o[i]) or c[i] > swh) and bias[i] >= 0:
            sl, tp = mn - 1.5 * at[i], swh
            risk, rew = en - sl, tp - en
            if risk > 0 and rew / risk >= 1.5:
                pos = Pos(1, en, sl, tp, i + 1, risk)
                continue
        if mx > swh and c[i] < swh and (((h[i] - c[i]) / rng >= 0.5 and c[i] < o[i]) or c[i] < swl) and bias[i] <= 0:
            sl, tp = mx + 1.5 * at[i], swl
            risk, rew = sl - en, en - tp
            if risk > 0 and rew / risk >= 1.5:
                pos = Pos(-1, en, sl, tp, i + 1, risk)
    if pos is not None:
        trades.append(close_trade(pos, n - 1, c[n - 1], "eod"))
    return trades


# ----------------------------------------------------------------- 3. ICT_RR_HYBRID_5ERS v8.1
def hybrid(d: pd.DataFrame) -> list[dict]:
    o, h, l_, c = arrays(d)
    n = len(d)
    at, ax, e10 = atr(d, 14), adx(d, 14), ema(c, 10)
    hr = srv_hour(d)
    trades, pos = [], None
    pv: list[float] = []
    dirn, cur, loss_run, pause = 0, 0.0, 0, 0
    for i in range(n):
        if pos is not None:
            ex = check_bar(pos, o, h, l_, i, first=(i == pos.k_in))
            if ex:
                t = close_trade(pos, i, *ex)
                trades.append(t)
                pos = None
                if t["move"] < 0:
                    loss_run += 1
                    if loss_run >= 2:
                        pause, loss_run = 3, 0
                elif t["move"] > 0:
                    loss_run = 0
        # zigzag on the closed bar i (left-only: higher than the previous 5 highs)
        new_swing = False
        if i >= 5:
            isph = (h[i - 5:i] < h[i]).all()
            ispl = (l_[i - 5:i] > l_[i]).all()
            if dirn == 0:
                if isph:
                    dirn, cur = 1, h[i]
                elif ispl:
                    dirn, cur = -1, l_[i]
            elif dirn == 1:
                if isph:
                    cur = h[i]
                if ispl and not isph:
                    pv.append(cur); new_swing = True; dirn, cur = -1, l_[i]
            else:
                if ispl:
                    cur = l_[i]
                if isph and not ispl:
                    pv.append(cur); new_swing = True; dirn, cur = 1, h[i]
        if i + 1 >= n or not np.isfinite(at[i]) or i < 30:
            continue
        if pause > 0:                                               # one bar of pause consumed per new bar
            pause -= 1
            continue
        if pos is not None or not (6 <= hr[i + 1] < 21) or hr[i + 1] == 0:
            continue
        en, cl = o[i + 1], c[i]
        side = sl = tp = None
        if len(pv) >= 5:
            a, b, cc = cur, pv[-1], pv[-2]
            fib = b + (a - b) * 0.618
            buf = at[i] * 0.32
            buy_x, sell_x = l_[i] <= fib + buf and cl > fib, h[i] >= fib - buf and cl < fib
            mss = 1 if pv[-1] > pv[-3] else (-1 if pv[-2] < pv[-4] else 0)
            act = new_swing and mss != 0
            if dirn == -1 and buy_x and (not act or (a > cc and mss == 1)):
                side, sl = 1, cc - at[i] * 0.7
            elif dirn == 1 and sell_x and (not act or (a < cc and mss == -1)):
                side, sl = -1, cc + at[i] * 0.7
        elif ax[i] > 25:
            if cl > e10[i] and l_[i] <= e10[i]:
                side, sl = 1, cl - at[i] * 0.7
            elif cl < e10[i] and h[i] >= e10[i]:
                side, sl = -1, cl + at[i] * 0.7
        else:
            hh, ll = h[i - 19:i + 1].max(), l_[i - 19:i + 1].min()
            if cl > hh * 1.0005:
                side, sl = 1, ll - at[i] * 0.5
            elif cl < ll * 0.9995:
                side, sl = -1, hh + at[i] * 0.5
        if side is None:
            continue
        sd = (cl - sl) * side
        tp = cl + side * 2 * sd
        if sd <= 0 or (en - sl) * side <= 0 or (tp - en) * side <= 0:   # ValidStops / broker rejection
            continue
        pos = Pos(side, en, sl, tp, i + 1, sd, st={"max_lot": 0.10})    # maxLot input = 0.10
    if pos is not None:
        trades.append(close_trade(pos, n - 1, c[n - 1], "eod"))
    return trades


# ----------------------------------------------------------------- 4. RAJA_HHLL_FVG_EA v2.1
TRACE: list | None = None          # tests only: armed RAJA signals (bar, buy, break price, pivot bar)


def raja(d: pd.DataFrame) -> list[dict]:
    o, h, l_, c = arrays(d)
    n = len(d)
    at = atr(d, 14)
    hr = srv_hour(d)
    trades, pos = [], None
    zz: list[tuple[float, int]] = []                    # newest first: (price, bar)
    zdir = 0
    fvg: list[tuple[float, float, bool, int]] = []      # top, bot, bull, bar of candle 1
    pend = None
    last_buy = last_sell = -999

    def open_trade(i, side):
        nonlocal pos
        en = o[i + 1]
        if pos is not None and pos.side == -side:          # close on opposite first (intended order)
            trades.append(close_trade(pos, i + 1, en, "opposite"))
            pos = None
        if pos is not None:
            return
        sd = 1.5 * at[i]
        pos = Pos(side, en, en - side * sd, en + side * 2 * sd, i + 1, sd)

    for i in range(n):
        if pos is not None and pos.k_in <= i:
            ex = check_bar(pos, o, h, l_, i, first=(i == pos.k_in))
            if ex:
                trades.append(close_trade(pos, i, *ex))
                pos = None
            else:                                                     # trail at the bar close
                prof = (c[i] - pos.entry) * pos.side
                if prof >= 5.0:
                    ns = c[i] - pos.side * 2.0
                    if (ns - pos.sl) * pos.side > 0.10:
                        pos.sl = ns
        if i >= 8:                                                    # zigzag (left-only, 8 bars)
            isph = (h[i - 8:i] < h[i]).all()
            ispl = (l_[i - 8:i] > l_[i]).all()
            if isph != ispl:
                nd, pp = (1, h[i]) if isph else (-1, l_[i])
                if nd != zdir or not zz:
                    zz.insert(0, (pp, i)); del zz[5:]; zdir = nd
                elif (nd == 1 and pp > zz[0][0]) or (nd == -1 and pp < zz[0][0]):
                    zz[0] = (pp, i)
        if i >= 2:                                                    # FVG with candle i as the third candle
            if l_[i] > h[i - 2] and c[i - 1] > h[i - 2]:
                fvg.append((l_[i], h[i - 2], True, i - 2))
            if h[i] < l_[i - 2] and c[i - 1] < l_[i - 2]:
                fvg.append((l_[i - 2], h[i], False, i - 2))
        fvg = [f for f in fvg if not ((f[2] and c[i] < f[1]) or (not f[2] and c[i] > f[0]))]
        if not np.isfinite(at[i]):
            continue
        last = i + 1 >= n                                             # last bar: may arm a signal, cannot trade
        in_sess = (not last) and 8 <= hr[i + 1] < 17
        if pend is not None:
            if i - pend["i"] <= 2:
                ok = h[i] >= pend["brk"] if pend["buy"] else l_[i] <= pend["brk"]
                if ok and in_sess:
                    open_trade(i, 1 if pend["buy"] else -1)
                    if pend["buy"]:
                        last_buy = pend["id"]
                    else:
                        last_sell = pend["id"]
                    pend = None
            else:
                pend = None
        if pend is None and len(zz) >= 2:
            (cp, cb), (pp, _) = zz[0], zz[1]
            fib = pp + (cp - pp) * 0.618
            valid = 0 <= i - cb <= 1
            bull = any(f[2] and f[3] >= i - 19 for f in fvg)
            bear = any((not f[2]) and f[3] >= i - 19 for f in fvg)
            if zdir == -1 and c[i] > fib and cb != last_buy and valid and bull:
                pend = dict(buy=True, brk=h[i], i=i, id=cb)
            elif zdir == 1 and c[i] < fib and cb != last_sell and valid and bear:
                pend = dict(buy=False, brk=l_[i], i=i, id=cb)
            if pend is not None and pend["i"] == i and TRACE is not None:
                TRACE.append((i, pend["buy"], round(pend["brk"], 6), pend["id"]))
    if pos is not None:
        trades.append(close_trade(pos, n - 1, c[n - 1], "eod"))
    return trades


# ----------------------------------------------------------------- 5. Fib618_Continuation_V5
def fib618(d: pd.DataFrame) -> list[dict]:
    o, h, l_, c = arrays(d)
    n = len(d)
    at, ax = atr(d, 14), adx(d, 14)
    srv = pd.DatetimeIndex(d.srv)
    hr, wd = srv.hour.values, srv.dayofweek.values
    ph, pl = pivot_flags_lr(h, l_, 5, 3)
    trades, pos = [], None
    cool = 0
    last_h = last_l = -1
    sig_lo = sig_hi = None
    for i in range(n):
        # pivots whose 3 right bars are now closed: bar i-3
        s = i - 3
        if s >= 0 and ph[s]:
            last_h = s
        if s >= 0 and pl[s]:
            last_l = s
        if pos is not None and pos.k_in <= i:
            ex = check_bar(pos, o, h, l_, i, first=(i == pos.k_in))
            if ex:
                trades.append(close_trade(pos, i, *ex))
                cool = 2 if ex[1] == "sl" else 1
                pos = None
        if i + 1 >= n or not np.isfinite(at[i]) or not np.isfinite(ax[i]) or i < 70:
            continue
        # ---- decisions at the open of bar i+1 ----
        if cool > 0:
            cool -= 1
            continue
        if pos is not None and pos.k_in <= i:                       # secondary SL: close beyond the signal candle
            if (pos.side == 1 and l_[i] < sig_lo) or (pos.side == -1 and h[i] > sig_hi):
                trades.append(close_trade(pos, i + 1, o[i + 1], "sl2"))
                pos, cool = None, 2
                continue
        if wd[i + 1] >= 5 or not (8 <= hr[i + 1] < 16) or ax[i] < 25:
            continue
        if last_h < i - 57 or last_l < i - 57 or last_h < 0 or last_l < 0:
            continue
        hi_, lo_ = h[last_h], l_[last_l]
        rng = hi_ - lo_
        if rng < 1.50:
            continue
        if last_l < last_h:
            setup, fib = 1, hi_ - 0.618 * rng
        else:
            setup, fib = -1, lo_ + 0.618 * rng
        if not ((setup == 1 and c[i] > fib) or (setup == -1 and c[i] < fib)):
            continue
        r_, b_ = h[i] - l_[i], abs(c[i] - o[i])
        valid = r_ > 0 and b_ / r_ >= 0.30 and np.sign(c[i] - o[i]) == setup
        if pos is not None:
            if pos.side == setup:
                continue
            trades.append(close_trade(pos, i + 1, o[i + 1], "reverse"))
            pos = None
            if not valid:
                continue
        if not valid:
            continue
        stop = h[i] if setup == 1 else l_[i]
        if (o[i + 1] - stop) * setup > 0:                             # already beyond the stop: order rejected
            continue
        if not ((setup == 1 and h[i + 1] >= stop) or (setup == -1 and l_[i + 1] <= stop)):
            continue                                                  # not filled within 1 bar: expired
        sd = 1.5 * at[i]
        pos = Pos(setup, stop, stop - setup * sd, stop + setup * 2 * sd, i + 1, sd)
        sig_lo, sig_hi = l_[i], h[i]
    if pos is not None:
        trades.append(close_trade(pos, n - 1, c[n - 1], "eod"))
    return trades


def pivot_flags_lr(h, l_, left, right):
    n = len(h)
    ph, pl = np.zeros(n, bool), np.zeros(n, bool)
    for s in range(left, n - right):
        ph[s] = (h[s - left:s] < h[s]).all() and (h[s + 1:s + right + 1] < h[s]).all()
        pl[s] = (l_[s - left:s] > l_[s]).all() and (l_[s + 1:s + right + 1] > l_[s]).all()
    return ph, pl


# ----------------------------------------------------------------- 6. XAUUSD_EA_Architecture.md (doc design)
def architecture(d: pd.DataFrame, scaled: bool = False, loose: bool = False) -> list[dict]:
    """loose=True drops 4 setup filters (rejection, room, H1 agreement, pullback distance) = the A315 'loose'
    variant. That is NOT the doc; it is reported separately because the doc as written almost never trades."""
    import ea_design_gold as e
    old, old_drop = e.SCALED, e.DROP
    e.SCALED, e.DROP = scaled, (set(e.LOOSE) if loose else set())
    try:
        h1 = d[["open", "high", "low", "close"]]
        h4 = e.resample(h1, "4h")
        h4f, h1f = e.h4_features(h4, h1), e.h1_features(h1)
        sets = e.setups(h1, pd.Timedelta("1h"), h1f, h4f)
    finally:
        e.SCALED, e.DROP = old, old_drop
    o, h, l_, c = arrays(d)
    n = len(d)
    at = atr(d, 14)
    day = pd.DatetimeIndex(d.srv).normalize().values
    sig_at = {}
    pos_of = np.searchsorted(d.index.values, np.array([s["t_close"] - pd.Timedelta("1h") for s in sets],
                                                       dtype="datetime64[ns]"))
    for s, k in zip(sets, pos_of):
        if k < n and d.index[k] == s["t_close"] - pd.Timedelta("1h"):
            sig_at[int(k)] = s
    trades, pos, per_day, loss_run, pause_to, live = [], None, {}, 0, -1, None
    for i in range(n):
        if pos is not None:
            ex = check_bar(pos, o, h, l_, i, first=(i == pos.k_in))
            if ex:
                t = close_trade(pos, i, *ex)
                trades.append(t)
                pos = None
                loss_run = loss_run + 1 if t["move"] < 0 else 0
                if loss_run >= 3:
                    pause_to, loss_run = i + 1, 0
            elif pos.frac < 1.0:                                        # trail the runner at bar closes
                u = pos.st["u"]
                td = min(max(0.75 * pos.st["atr"], 20 * u), 50 * u)
                ns = c[i] - pos.side * td
                if (ns - pos.sl) * pos.side >= 5 * u:
                    pos.sl = ns
        if i in sig_at:
            live = (sig_at[i], i)                                       # setup bar; trigger within 2 bars
        if pos is not None or live is None or i + 1 >= n:
            continue
        s, k0 = live
        if i == k0:
            continue
        if i - k0 > 2:
            live = None
            continue
        side = s["side"]
        rng = h[i] - l_[i]
        body_ok = rng > 0 and abs(c[i] - o[i]) > 0.5 * rng
        if not (body_ok and ((side == 1 and c[i] > s["trig"]) or (side == -1 and c[i] < s["trig"]))):
            continue
        live = None
        if i + 1 <= pause_to or per_day.get(day[i + 1], 0) >= 3:
            continue
        en = o[i + 1]
        u = s["atr"] / 12.0 if scaled else 1.0
        sd = max(1.5 * s["atr"], abs(en - s["swing"]) + 15 * u, 30 * u)
        if sd > 80 * u:
            continue
        pos = Pos(side, en, en - side * sd, en + side * 2.5 * sd, i + 1, sd, tp1=en + side * 1.5 * sd, be=2 * u)
        pos.st.update(u=u, atr=at[i] if np.isfinite(at[i]) else s["atr"])
        per_day[day[i + 1]] = per_day.get(day[i + 1], 0) + 1
    if pos is not None:
        trades.append(close_trade(pos, n - 1, c[n - 1], "eod"))
    return trades


STRATEGIES = {"goldtrend": goldtrend, "ict_sweep": ict_sweep, "hybrid": hybrid, "raja": raja,
              "fib": fib618, "architecture": architecture}


# ----------------------------------------------------------------- E8 account layer
def account(trades: list[dict], d: pd.DataFrame, cost: float = COST) -> tuple[dict, pd.DataFrame]:
    if not trades:
        return dict(trades=0), pd.DataFrame()
    t = pd.DataFrame(trades).sort_values(["k_in", "k_out"]).reset_index(drop=True)
    srv = pd.DatetimeIndex(d.srv)
    t["day_in"] = srv.normalize()[t.k_in.values]
    t["day_out"] = srv.normalize()[t.k_out.values]
    t["r"] = (t.move - cost) / t.size_dist
    risk = t.risk_usd if "risk_usd" in t else RISK_USD
    t["pnl"] = risk * t.r
    t["mae_usd"] = risk * (t.mae + cost) / t.size_dist                 # worst open loss incl. cost
    keep, realized, bal = [], {}, START
    day_start, worst_pt, e8_day, floor_days = {}, {}, set(), set()
    for row in t.itertuples():
        di = row.day_in
        day_start.setdefault(di, bal)
        if realized.get(di, 0.0) <= -DAY_STOP * max(day_start[di], START):   # fixed-$ account: never shrinks
            continue                                         # E8-style own day stop: no new entries today
        do = row.day_out
        day_start.setdefault(do, bal)
        low_pt = bal - row.mae_usd                           # worst open point of this trade
        realized_before = bal - day_start[do]
        worst = min(worst_pt.get(do, 0.0), realized_before - row.mae_usd, realized_before + row.pnl)
        worst_pt[do] = worst
        if worst <= -E8_DAY * max(day_start[do], START):
            e8_day.add(do)
        if min(low_pt, bal + row.pnl) <= E8_FLOOR:
            floor_days.add(do)
        bal += row.pnl
        realized[do] = realized.get(do, 0.0) + row.pnl
        keep.append(row.Index)
    k = t.loc[keep].copy()
    eq = START + k.pnl.cumsum()
    peak = np.maximum.accumulate(np.r_[START, eq.values])[1:]
    dd = float((eq.values - peak).min())
    byday = k.groupby("day_out").pnl.sum()
    mon = k.groupby(k.day_out.dt.to_period("M")).pnl.sum()
    yr = k.groupby(k.day_out.dt.year).pnl.sum()
    res = dict(trades=int(len(k)), skipped_by_day_stop=int(len(t) - len(k)),
               win_rate=round(float((k.r > 0).mean()), 3), avg_r=round(float(k.r.mean()), 3),
               profit_usd=round(float(k.pnl.sum())), worst_day_usd=round(float(byday.min())),
               worst_drop_usd=round(dd), lowest_equity=round(float(min(START, eq.min()))),
               months_positive=f"{int((mon > 0).sum())}/{len(mon)}", years_positive=f"{int((yr > 0).sum())}/{len(yr)}",
               e8_daily_breach_days=len(e8_day),
               e8_8pct_max_loss_first=str(min(floor_days).date()) if floor_days else None,
               exits={str(a): int(b) for a, b in k.reason.value_counts().items()})
    return res, k


def random_baseline(trades: list[dict], d: pd.DataFrame, strat_profit: float, seeds=SEEDS, warm=60) -> dict:
    """Same side, same stop distance and target distance (2R when the bot had no fixed target), random bar."""
    if not trades:
        return {}
    o, h, l_, c = arrays(d)
    n = len(d)
    profits, avgr = [], []
    for sd_ in range(seeds):
        rng = np.random.default_rng(1000 + sd_)
        out = []
        for t in trades:
            k = int(rng.integers(warm, n - 2))
            s, sd = t["side"], abs(t["entry"] - t["sl0"])
            if sd <= 0:
                continue
            td = abs(t["tp0"] - t["entry"]) if t["tp0"] is not None else 2 * sd
            p = Pos(s, o[k], o[k] - s * sd, o[k] + s * td, k, sd, st={"max_lot": t.get("max_lot")})
            ex = None
            for j in range(k, n):
                ex = check_bar(p, o, h, l_, j, first=(j == k))
                if ex:
                    out.append(close_trade(p, j, *ex))
                    break
            if not ex:
                out.append(close_trade(p, n - 1, c[n - 1], "eod"))
        res, _ = account(sorted(out, key=lambda x: (x["k_in"], x["k_out"])), d)
        profits.append(res.get("profit_usd", 0))
        avgr.append(res.get("avg_r", 0))
    return dict(seeds=seeds, avg_r_mean=round(float(np.mean(avgr)), 3), profit_mean=round(float(np.mean(profits))),
                profit_p90=round(float(np.percentile(profits, 90))),
                share_of_seeds_beating_bot=round(float(np.mean(np.array(profits) >= strat_profit)), 2))


def evaluate(name: str, d: pd.DataFrame, label: str, baseline=True, **kw) -> dict:
    fn = STRATEGIES[name]
    tr = fn(d, **kw)
    res, k = account(tr, d, COST)
    res2, _ = account(tr, d, 2 * COST)
    out = dict(data=label, period=f"{d.index[0].date()} to {d.index[-1].date()}", **res,
               cost_2x=dict(profit_usd=res2.get("profit_usd"), avg_r=res2.get("avg_r"),
                            worst_drop_usd=res2.get("worst_drop_usd"), months_positive=res2.get("months_positive"),
                            years_positive=res2.get("years_positive")))
    if baseline and tr:
        out["random_baseline"] = random_baseline(tr, d, res.get("profit_usd", 0))
    if len(k):
        half = k.day_out.iloc[len(k) // 2]
        out["first_half_avg_r"] = round(float(k[k.day_out < half].r.mean()), 3)
        out["second_half_avg_r"] = round(float(k[k.day_out >= half].r.mean()), 3)
    return out


# ----------------------------------------------------------------- 7. WakaWaka grid (risk display only)
WAKA_MULT = {2: 1.0, 3: 2.0, 4: 2.0, 5: 2.0}


def waka_mult(level: int) -> float:
    return WAKA_MULT.get(level, 1.6)


def waka_signals(c: np.ndarray):
    """Signal on the closed bar: close <= lower BB(35,2) and RSI(20) < 35 = buy; mirror = sell."""
    s = pd.Series(c)
    mid = s.rolling(35).mean()
    sd = s.rolling(35).std(ddof=0)
    up, lo = (mid + 2 * sd).values, (mid - 2 * sd).values
    r = rsi(c, 20)
    sig = np.where((c <= lo) & (r < 35), 1, np.where((c >= up) & (r > 65), -1, 0))
    return sig, up - lo


def waka(fx: dict[str, pd.DataFrame], quote_usd: dict[str, pd.Series], base_usd: dict[str, pd.Series],
         leverage=100.0, spread_pips=2.0, pip=1e-4) -> dict:
    """fx: symbol -> OHLC on one common index. Returns the equity path stats until stop-out or the end."""
    syms = list(fx)
    idx = fx[syms[0]].index
    arr = {s: arrays(fx[s]) for s in syms}
    sig = {s: waka_signals(arr[s][3]) for s in syms}
    q = {s: quote_usd[s].reindex(idx).ffill().bfill().values for s in syms}
    b = {s: base_usd[s].reindex(idx).ffill().bfill().values for s in syms}
    bal, grids = START, {s: None for s in syms}
    eq_low, peak, max_dd, levels_hit = START, START, 0.0, 0
    first = {}
    day = idx.normalize()
    day_start, cur_day, e8_daily = START, None, 0
    lots_peak, stop_out = 0.0, None

    def floating(s, price, j):
        g = grids[s]
        return sum((price - p) * g["side"] * lot * 100_000 * q[s][j] for p, lot in g["pos"])

    def margin_used(j):
        return sum(sum(lot for _, lot in g["pos"]) * 100_000 * b[s][j] / leverage for s, g in grids.items() if g)

    for j in range(1, len(idx)):
        if day[j] != cur_day:
            cur_day = day[j]
            day_start = bal + sum(floating(s, arr[s][0][j], j) for s in syms if grids[s])
            day_hit = False
        for s in syms:
            o, h, l_, c = (x[j] for x in arr[s])
            if not np.isfinite(o):
                continue
            g = grids[s]
            if g is not None and len(g["pos"]) < 9:                         # add a level at the bar open
                width = sig[s][1][j - 1]
                dist = 35 * pip * (min(max(width / (70 * pip), 0.5), 2.0) if np.isfinite(width) else 1.0)
                deepest = g["pos"][-1][0]
                if (o - deepest) * g["side"] <= -dist:
                    lvl = len(g["pos"]) + 1
                    lot = g["pos"][-1][1] * waka_mult(lvl)
                    need = sum(lot * waka_mult(x) for x in range(lvl, 10)) * 100_000 * b[s][j] / leverage
                    eq_now = bal + sum(floating(x, arr[x][0][j], j) for x in syms if grids[x])
                    if eq_now - margin_used(j) > need:
                        g["pos"].append((o + g["side"] * spread_pips * pip, lot))
                        tot = sum(x[1] for x in g["pos"])
                        avg = sum(x[0] * x[1] for x in g["pos"]) / tot
                        g["tp"] = avg + g["side"] * 10 * pip
                        levels_hit = max(levels_hit, lvl)
            if g is None and sum(1 for x in grids.values() if x) < 2:      # new grid from the closed bar's signal
                sg = sig[s][0][j - 1]
                if sg != 0:
                    lot = round(bal / 500 * 0.01, 2)
                    grids[s] = g = dict(side=int(sg), pos=[(o + sg * spread_pips * pip, lot)], tp=o + sg * 10 * pip)
            if g is None:
                continue
            adverse = l_ if g["side"] == 1 else h
            fav = h if g["side"] == 1 else l_
            adverse_first = (c >= o) if g["side"] == 1 else (c <= o)
            hit_tp = (fav - g["tp"]) * g["side"] >= 0
            if adverse_first or not hit_tp:
                eqw = bal + sum(floating(x, (arr[x][2][j] if grids[x]["side"] == 1 else arr[x][1][j]), j)
                                for x in syms if grids[x])
                eq_low = min(eq_low, eqw)
                mu = margin_used(j)
                if mu > 0 and eqw <= 0.5 * mu and stop_out is None:
                    stop_out = idx[j]
                    bal = eqw
                    grids = {x: None for x in syms}
                    break
                if eqw <= START * 0.92:
                    first.setdefault("e8_8pct_max_loss", idx[j])
                if eqw <= START * 0.5:
                    first.setdefault("half_account_lost", idx[j])
                if eqw - day_start <= -E8_DAY * day_start and not day_hit:
                    e8_daily += 1
                    day_hit = True
                    first.setdefault("e8_2_5pct_daily", idx[j])
                peak = max(peak, bal)
                max_dd = max(max_dd, (peak - eqw) / peak)
            if hit_tp:
                bal += floating(s, g["tp"], j)
                grids[s] = None
            lots_peak = max(lots_peak, sum(sum(lot for _, lot in x["pos"]) for x in grids.values() if x))
        if stop_out is not None:
            break
        peak = max(peak, bal)
    end_eq = bal + sum(floating(s, arr[s][3][min(j, len(idx) - 1)], min(j, len(idx) - 1)) for s in syms if grids[s])
    return dict(period=f"{idx[0].date()} to {idx[-1].date()}", start=START, end_equity=round(float(end_eq)),
                max_drawdown_pct=round(100 * max_dd, 1), lowest_equity=round(float(eq_low)),
                deepest_grid_level=levels_hit, peak_open_lots=round(lots_peak, 2),
                stop_out_at=str(stop_out) if stop_out is not None else None,
                e8_daily_breach_days=e8_daily, first_breaches={k: str(v) for k, v in first.items()})


def load_fx(interval: str, period: str):
    import yfinance as yf
    out = {}
    for t in ["AUDNZD=X", "AUDCAD=X", "NZDCAD=X", "AUDUSD=X", "NZDUSD=X", "USDCAD=X"]:
        p = Path(f"/tmp/fx_{t.replace('=', '_')}_{interval}_{period}.parquet")
        if p.exists():
            x = pd.read_parquet(p)
        else:
            x = yf.download(t, period=period, interval=interval, progress=False, auto_adjust=False)
            x.columns = [c[0] if isinstance(c, tuple) else c for c in x.columns]
            x = x.rename(columns=str.lower)[["open", "high", "low", "close"]].astype(float).dropna()
            if x.index.tz is not None:
                x.index = x.index.tz_convert("UTC").tz_localize(None)
            x.to_parquet(p)
        x = x[(x.high >= x.low) & (x.close > 0)]
        out[t[:6]] = x
    idx = out["AUDNZD"].index.union(out["AUDCAD"].index).union(out["NZDCAD"].index)
    fx = {s: out[s].reindex(idx) for s in ["AUDNZD", "AUDCAD", "NZDCAD"]}
    cad = 1 / out["USDCAD"].close
    quote = {"AUDNZD": out["NZDUSD"].close, "AUDCAD": cad, "NZDCAD": cad}
    base = {"AUDNZD": out["AUDUSD"].close, "AUDCAD": out["AUDUSD"].close, "NZDCAD": out["NZDUSD"].close}
    return fx, quote, base


# ----------------------------------------------------------------- main
OUR_BOT = dict(name="Our final E8 bot (A347)", trades=2201, profit_usd=8696, worst_day_usd=-174,
               worst_drop_usd=-503, months_positive="26/29", source="07-trading/reports/final-e8-2026-11-26.json")


def main() -> int:
    root = HERE.parent
    g2, g21, m15 = load_gold_2y(), load_gold_21y(), load_gold_m15()
    out = dict(generated=str(date.today()), cost_round_trip=COST, risk_usd=RISK_USD, day_stop_pct=DAY_STOP * 100,
               our_bot=OUR_BOT, choices=CHOICES, bots={})
    for name in STRATEGIES:
        r = {}
        kw2, kw21 = ({}, {"scaled": True}) if name == "architecture" else ({}, {})
        r["gold_h1_2y"] = evaluate(name, g2, "GC=F H1 (same file as final E8)", **kw2)
        r["gold_h1_21y"] = evaluate(name, g21, "XAUUSD H1 2004-2025 (server time)", **kw21)
        if name == "architecture":
            r["gold_h1_2y_scaled"] = evaluate(name, g2, "GC=F H1, doc numbers scaled by ATR", scaled=True)
            r["NOT_DOC_loose_2y"] = evaluate(name, g2, "A315 loose variant (4 filters dropped), 2y", loose=True)
            r["NOT_DOC_loose_21y"] = evaluate(name, g21, "A315 loose variant, scaled, 21y", scaled=True, loose=True)
        if name in ("goldtrend", "fib"):
            r["gold_m15_60d"] = evaluate(name, m15, "GC=F M15, ~60 days (the bot's own timeframe)")
        out["bots"][name] = r
        print(name, json.dumps({k: {x: v.get(x) for x in ("trades", "avg_r", "profit_usd", "worst_drop_usd")}
                                for k, v in r.items()}), flush=True)
    wk = {}
    try:
        fx, qu, ba = load_fx("1h", "730d")
        wk["fx_h1_2y"] = waka(fx, qu, ba)
        fxd, qud, bad = load_fx("1d", "max")
        fxd = {s: v[v.index >= "2004-01-01"] for s, v in fxd.items()}
        wk["fx_daily_2004"] = waka(fxd, qud, bad)
    except Exception as ex:                                    # data outage must not hide the gold results
        wk["error"] = repr(ex)
    out["bots"]["wakawaka"] = wk
    print("wakawaka", json.dumps(wk), flush=True)
    (root / "reports" / "drive-bots-standalone-2026-12-03.json").write_text(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
