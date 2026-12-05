"""A249: the daily-bar rule-based ideas from the Critical Trading playlist, run through the A168 stress gates.

Paper only. Not advice. No tips to anyone (SEBI): this tests ideas on Akhil's own research data.

Each idea is a long/flat rule on one NSE ETF (NIFTYBEES, BANKBEES, JUNIORBEES, GOLDBEES), daily closes from
Yahoo. A variant is one parameter set on one ETF, so every ETF counts as a trial (PBO and Deflated Sharpe see
all of them). Signals use the close of day t; the position starts at the close of day t+1 (delay 1, like
src/stress.py), so nothing looks ahead. Costs: Indian delivery STT, stamp, exchange, GST on every buy and
sell, DP charge on every sell (src/costs.py). Cash earns nothing while flat (conservative).
Gates are the A168 ones (src/stress.verdict): train Sharpe > 0.5, profit in the 2-year hold-out (looked at
once), better than 95% of random entries with the same count and holding time, PBO < 0.5, DSR > 0.95.
Rules come from the videos' own words (transcripts read 6 Dec 2026, see the research note); where a video
names a range of settings, that range is the grid, nothing tuned here.

Run:  python3 research/a249_playlist.py          (writes reports/a249-<idea>-<date>.md + a summary)
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import costs, metrics  # noqa: E402
from src.stress import verdict  # noqa: E402

ANN = 252
ETFS = ("NIFTYBEES", "BANKBEES", "JUNIORBEES", "GOLDBEES")
START = "2010-02-01"


# ---------- indicators (past and current bar only) ----------
def sma(x: pd.Series, n: int) -> pd.Series:
    return x.rolling(n, min_periods=n).mean()


def rsi(close: pd.Series, n: int) -> pd.Series:
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def atr(df: pd.DataFrame, n: int) -> pd.Series:
    pc = df["close"].shift(1)
    tr = pd.concat([df["high"] - df["low"], (df["high"] - pc).abs(), (df["low"] - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n, min_periods=n).mean()


def adx(df: pd.DataFrame, n: int) -> pd.Series:
    h, l = df["high"], df["low"]
    up, dn = h.diff(), -l.diff()
    pdm = pd.Series(np.where((up > dn) & (up > 0), up, 0.0), index=df.index)
    mdm = pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0), index=df.index)
    a = atr(df, n).replace(0, np.nan)
    pdi = 100 * pdm.ewm(alpha=1 / n, adjust=False).mean() / a
    mdi = 100 * mdm.ewm(alpha=1 / n, adjust=False).mean() / a
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)
    return dx.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()


# ---------- turning entry/exit rules into a long/flat weight ----------
def hold(entry: pd.Series, exit_: pd.Series, close: pd.Series, *, stop: pd.Series | None = None,
         max_days: int | None = None) -> pd.Series:
    """1 while in a trade, else 0. Enter on an entry day's close; leave on the first later close where
    exit_ is true, the close is below the stop fixed at entry, or max_days have passed."""
    e, x, c = entry.fillna(False).to_numpy(), exit_.fillna(False).to_numpy(), close.to_numpy()
    s = None if stop is None else stop.to_numpy()
    w, inside, stop_lvl, days = np.zeros(len(c)), False, np.nan, 0
    for i in range(len(c)):
        if inside:
            days += 1
            if x[i] or (c[i] < stop_lvl) or (max_days is not None and days >= max_days):
                inside = False
        elif e[i]:
            inside, days = True, 0
            stop_lvl = s[i] if s is not None and np.isfinite(s[i]) else -np.inf
        w[i] = 1.0 if inside else 0.0
    return pd.Series(w, index=close.index)


def hold_trail(entry: pd.Series, close: pd.Series, *, trail: float, tp: float | None = None,
               exit_: pd.Series | None = None) -> pd.Series:
    """Like hold(), with a trailing stop (close <= peak * (1 - trail)) and an optional take-profit on closes."""
    e, c = entry.fillna(False).to_numpy(), close.to_numpy()
    x = np.zeros(len(c), bool) if exit_ is None else exit_.fillna(False).to_numpy()
    w, inside, peak, start = np.zeros(len(c)), False, 0.0, 0.0
    for i in range(len(c)):
        if inside:
            peak = max(peak, c[i])
            if x[i] or c[i] <= peak * (1 - trail) or (tp is not None and c[i] >= start * (1 + tp)):
                inside = False
        elif e[i]:
            inside, peak, start = True, c[i], c[i]
        w[i] = 1.0 if inside else 0.0
    return pd.Series(w, index=close.index)


def run_long_flat(close: pd.Series, w: pd.Series, *, delay: int = 1, cost_mult: float = 1.0,
                  capital: float = 100_000.0) -> tuple[pd.Series, pd.Series, int]:
    """Daily net returns, the held weight, and the number of entries. One buy per entry, one sell per exit."""
    if delay < 1:
        raise ValueError("delay must be >= 1 (delay 0 would look ahead)")
    if cost_mult <= 0:
        raise ValueError("zero-cost runs are not allowed")
    held = w.reindex(close.index).fillna(0.0).clip(0, 1).shift(delay).fillna(0.0)
    gross = held * close.pct_change().fillna(0.0)
    step = held.diff().fillna(held)          # +1 on the first day held, -1 on the first day flat
    buy_side, sell_side = costs.delivery_side_rates()
    dp = costs.rate("dp_per_scrip_sell") / capital
    # trade happens at the close before the change, so its cost lands on the previous day
    cost = cost_mult * (buy_side * step.clip(lower=0) + (sell_side + dp) * (-step).clip(lower=0)).shift(-1).fillna(0.0)
    return gross - cost, held, int((step > 0).sum())


def random_entries_sharpes(close: pd.Series, n_entries: int, hold_days: int, draws: int, seed: int = 0) -> np.ndarray:
    """Chance baseline: the same number of entries on random days, each held the same average time."""
    rng, n, out = np.random.default_rng(seed), len(close), []
    k, hd = max(1, n_entries), max(1, hold_days)
    for _ in range(draws):
        w = np.zeros(n)
        for s in rng.choice(np.arange(n - 1), size=min(k, n - 1), replace=False):
            w[s:s + hd] = 1.0
        r, _, _ = run_long_flat(close, pd.Series(w, index=close.index))
        out.append(float(metrics.sharpe(r)))
    return np.array(out)


def funnel(closes: dict[str, pd.Series], variants: dict[str, pd.Series], *, holdout_years: int = 2,
           min_trades: int = 10, min_sharpe: float = 0.5, random_draws: int = 200) -> dict:
    """variants: 'ETF|params' -> weight. Same stages and gates as src/stress.funnel."""
    rows, train_returns, h = [], {}, holdout_years * ANN
    splits = {}
    for key, w in variants.items():
        etf = key.split("|")[0]
        c = closes[etf]
        if len(c) <= h + 300:
            raise ValueError("not enough history for a hold-out")
        train_end, ho_start = c.index[-h - 1], c.index[-h]
        splits[etf] = (train_end, ho_start)
        r, held, _ = run_long_flat(c, w)
        tr, ho = r.loc[:train_end], r.loc[ho_start:]
        ht = held.loc[:train_end]
        entries = int((ht.diff().fillna(ht) > 0).sum())
        train_returns[key] = tr.reset_index(drop=True)
        rows.append({"variant": key, "trades": entries, "exposure": float(ht.mean()),
                     "train_total": float((1 + tr).prod() - 1), "train_sharpe": float(metrics.sharpe(tr)),
                     "holdout_total": float((1 + ho).prod() - 1), "holdout_sharpe": float(metrics.sharpe(ho))})
    df = pd.DataFrame(rows)
    enough = df[df.trades >= min_trades]
    prof = enough[enough.train_total > 0]
    ok = prof[prof.train_sharpe > min_sharpe]
    best = (ok if len(ok) else df).sort_values("train_sharpe", ascending=False).iloc[0]
    etf = best.variant.split("|")[0]
    train_end, ho_start = splits[etf]
    c_tr = closes[etf].loc[:train_end]
    hold_days = int(round(best.exposure * len(c_tr) / max(1, best.trades)))
    rand = random_entries_sharpes(c_tr, int(best.trades), hold_days, random_draws)
    matrix = pd.DataFrame(train_returns).dropna()
    bh = closes[etf].loc[ho_start:]
    return {
        "stages": {"variants": len(df), "enough_trades": len(enough), "profitable": len(prof), "sharpe_ok": len(ok)},
        "survivors_profitable_in_holdout": int((ok.holdout_total > 0).sum()),
        "best": best.to_dict(), "best_vs_random_pct": float((rand < best.train_sharpe).mean() * 100),
        "pbo": float(metrics.pbo_cscv(matrix)) if matrix.shape[1] > 1 else 1.0,
        "dsr_best": float(metrics.dsr(train_returns[best.variant], n_trials=len(df))),
        "train_end": train_end, "holdout_start": ho_start,
        "buy_hold_holdout_total": float(bh.iloc[-1] / bh.iloc[0] - 1), "table": df,
    }


# ---------- the ideas (rules as the videos state them) ----------
def connors_7day(df, p):           # video 01: close < prior 7-day low and > 200-day MA; exit close > prior 7-day high
    c = df["close"]
    e = (c < c.shift(1).rolling(p["n"]).min()) & (c > sma(c, 200))
    x = c > c.shift(1).rolling(p["n"]).max()
    return hold(e, x, c, stop=c - p["atr_k"] * atr(df, 20) if p["atr_k"] else None)


def _above_prior_high(df):        # the series' usual exit: close above the previous day's high
    return df["close"] > df["high"].shift(1)


def breakout_pullback(df, p):      # 02/03: new 3-month high, buy a pullback to (breakout bar low - k*ATR20) within 10 bars
    c, a = df["close"], atr(df, 20)
    new_hi = df["high"] >= df["high"].rolling(63, min_periods=63).max()
    level = (df["low"] - p["k"] * a).where(new_hi).ffill(limit=10)
    e = c <= level
    x = c > c.shift(1).rolling(2).max()   # close above the prior two closes
    return hold(e, x, c, stop=c - 2 * a)


def five_bar_low(df, p):           # 05: low < lowest low of prior n; exit high > highest high of prior n
    e = df["low"] < df["low"].shift(1).rolling(p["n"]).min()
    x = df["high"] > df["high"].shift(1).rolling(p["n"]).max()
    return hold(e, x, df["close"])


def ma_channel(df, p):             # 07: n bars fully above the 10-day high/low MA channel; out after n bars below
    c = df["close"]
    up = (df["low"] > sma(df["high"], p["len"])).astype(int).rolling(p["n"]).sum() == p["n"]
    dn = (df["high"] < sma(df["low"], p["len"])).astype(int).rolling(p["n"]).sum() == p["n"]
    return hold(up & (c > sma(c, 200)), dn, c)


def bollinger_trend(df, p):        # 08a: close > 100-bar upper band (sd_in); exit close < lower band (1 sd); trend filter
    c, m, s = df["close"], sma(df["close"], 100), df["close"].rolling(100).std()
    return hold((c > m + p["sd_in"] * s) & (c > sma(c, 200)), c < m - s, c, stop=c - 2 * atr(df, 20))


def twenty_pct(df, p):             # 08b: close pct above the 50-day lowest low; exit pct below the 50-day highest high
    c = df["close"]
    e = (c >= (1 + p["pct"]) * df["low"].shift(1).rolling(50).min()) & (c > sma(c, 200))
    x = c <= (1 - p["pct"]) * df["high"].shift(1).rolling(50).max()
    return hold(e, x, c, stop=c - 2 * atr(df, 20))


def elder_screen(df, p):           # 09: weekly MACD histogram > 0, bear power < 0 but rising, buy above prior high; TP / trailing stop
    c = df["close"]
    wk = c.resample("W-FRI").last()
    macd = wk.ewm(span=12, adjust=False).mean() - wk.ewm(span=26, adjust=False).mean()
    hist = (macd - macd.ewm(span=9, adjust=False).mean()).shift(1).reindex(c.index, method="ffill")  # last finished week
    bp = df["low"] - c.ewm(span=13, adjust=False).mean()
    setup = (hist > 0) & (bp < 0) & (bp > bp.shift(1))
    e = setup.shift(1, fill_value=False) & (df["high"] > df["high"].shift(1))
    return hold_trail(e, c, trail=p["trail"], tp=p["tp"])


def engulfing(df, p):              # 10: buy the bearish (or bullish) engulfing pattern; exit close > prior high
    o, c = df["open"], df["close"]
    if p["kind"] == "bear":
        e = (c.shift(1) > o.shift(1)) & (c < o) & (o > c.shift(1)) & (c < o.shift(1))
    else:
        e = (c.shift(1) < o.shift(1)) & (c > o) & (o < c.shift(1)) & (c > o.shift(1))
    return hold(e, _above_prior_high(df), c)


def rsi2_adx(df, p):               # 11 (+19): RSI(2) below trigger, optional ADX filter (level not stated: grid); exit close > prior high
    c = df["close"]
    e = rsi(c, 2) < p["rsi"]
    if p["adx"]:
        e &= adx(df, 14) > p["adx"]
    return hold(e, _above_prior_high(df), c)


def harami_piercing(df, p):        # 12: bullish harami or piercing line; exit close > prior high; 2 x ATR(20) stop
    o, c = df["open"], df["close"]
    po, pc = o.shift(1), c.shift(1)
    bear_prev = pc < po
    if p["kind"] == "harami":
        e = bear_prev & (c > o) & (o > pc) & (c < po)
    else:
        e = bear_prev & (c > o) & (o < pc) & (c > (po + pc) / 2) & (c < po)
    return hold(e, _above_prior_high(df), c, stop=c - 2 * atr(df, 20))


def williams_r(df, p):             # 13: %R(5) < -90 above the 200-day MA; exit %R > -20 (or first rise of the MACD histogram)
    c = df["close"]
    hh, ll = df["high"].rolling(5).max(), df["low"].rolling(5).min()
    wr = -100 * (hh - c) / (hh - ll).replace(0, np.nan)
    e = (wr < -90) & (c > sma(c, 200))
    if p["variant"] == "macd":
        m = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
        h = m - m.ewm(span=9, adjust=False).mean()
        e &= h <= h.rolling(5).min()
        x = h > h.shift(1)
    else:
        x = wr > -20
    return hold(e, x, c, stop=c - 2 * atr(df, 20))


def calendar(df, p):               # 14: last trading day of the month above the 200-day MA, or Thursday close below the 5-day MA
    c = df["close"]
    if p["kind"] == "month_end":
        last = pd.Series(c.index.to_period("M"), index=c.index)
        e = (last != last.shift(-1)) & (c > sma(c, 200))
        e.iloc[-1] = False                      # the last row's month may not be over yet
    else:
        e = (c.index.dayofweek == 3) & (c < sma(c, 5))
    return hold(e, _above_prior_high(df), c)


def ma_cross(df, p):               # 15: fast/slow SMA cross in, its own pair crossing down out, 10% trailing stop, 126-day momentum filter
    c = df["close"]
    f, s = sma(c, p["in"][0]), sma(c, p["in"][1])
    e = (f > s) & (f.shift(1) <= s.shift(1)) & (c > c.shift(126))
    f2, s2 = sma(c, p["out"][0]), sma(c, p["out"][1])
    x = (f2 < s2) & (f2.shift(1) >= s2.shift(1))
    return hold_trail(e, c, trail=0.10, exit_=x)


IDEAS: dict[str, dict] = {
    "connors-7day-low": {"video": "01 _9Bmxylp63Y", "fn": connors_7day,
                         "grid": [{"n": n, "atr_k": k} for n in (5, 7, 10) for k in (0, 2)]},
    "breakout-pullback": {"video": "02+03 rKGXIopVeQ0", "fn": breakout_pullback, "grid": [{"k": k} for k in (1, 2, 3)]},
    "five-bar-low": {"video": "05 1-jTLe6e2JU", "fn": five_bar_low, "grid": [{"n": n} for n in (3, 5, 7)]},
    "ma-channel": {"video": "07 T62NrcrgeWc", "fn": ma_channel,
                   "grid": [{"n": n, "len": l} for n in (3, 5) for l in (10, 20)]},
    "bollinger-trend": {"video": "08 FdU3q1wspbk", "fn": bollinger_trend, "grid": [{"sd_in": s} for s in (2, 3)]},
    "twenty-pct": {"video": "08 FdU3q1wspbk", "fn": twenty_pct, "grid": [{"pct": x} for x in (0.10, 0.15, 0.20)]},
    "elder-screen": {"video": "09 tbronjDYeUs", "fn": elder_screen,
                     "grid": [{"tp": t, "trail": r} for t in (0.15, 0.30) for r in (0.10, 0.20)]},
    "engulfing": {"video": "10 Q3JaarfshV0", "fn": engulfing, "grid": [{"kind": k} for k in ("bear", "bull")]},
    "rsi2-adx": {"video": "11+19 4zQ9ArQXlS8", "fn": rsi2_adx,
                 "grid": [{"rsi": r, "adx": a} for r in (5, 10, 15) for a in (0, 20, 30)]},
    "harami-piercing": {"video": "12 PEVbcfejet4", "fn": harami_piercing, "grid": [{"kind": k} for k in ("harami", "piercing")]},
    "williams-r": {"video": "13 OtTQWlGFMhU", "fn": williams_r, "grid": [{"variant": v} for v in ("plain", "macd")]},
    "calendar": {"video": "14 6BjHuc_F8Lk", "fn": calendar, "grid": [{"kind": k} for k in ("month_end", "thursday")]},
    "ma-cross": {"video": "15 BQMJ9jqu7fc", "fn": ma_cross,
                 "grid": [{"in": (50, 200), "out": (50, 200)}, {"in": (70, 210), "out": (110, 230)}]},
}


def report_md(name: str, idea: dict, rep: dict, source: str) -> str:
    s, b = rep["stages"], rep["best"]
    ok, fails = verdict(rep)
    lines = [
        f"# A249 stress test: {name} ({date.today():%d %b %Y})", "",
        f"Paper only. Not advice. Video {idea['video']} (Critical Trading playlist). {idea.get('rule', '')}",
        f"Data: {source}. Indian delivery costs on every buy and sell; flat days earn 0.", "",
        "## Funnel (train period)",
        f"- Variants (settings x 4 ETFs): **{s['variants']}** → 10+ trades: **{s['enough_trades']}** → profitable after "
        f"costs: **{s['profitable']}** → Sharpe > 0.5: **{s['sharpe_ok']}**",
        f"- Train ends {rep['train_end']:%d %b %Y}; hold-out starts {rep['holdout_start']:%d %b %Y} (looked at once).", "",
        "## Best variant",
        f"- {b['variant']}: {int(b['trades'])} trades, in the market {b['exposure']:.0%} of days, train Sharpe "
        f"{b['train_sharpe']:.2f}, train return {b['train_total']:+.0%}, hold-out return {b['holdout_total']:+.1%} "
        f"(buy-and-hold same ETF: {rep['buy_hold_holdout_total']:+.1%}).",
        f"- Better than **{rep['best_vs_random_pct']:.0f}%** of random entries (same count, same holding time).",
        f"- Survivors still profitable in the hold-out: **{rep['survivors_profitable_in_holdout']} of {s['sharpe_ok']}**.",
        f"- PBO: **{rep['pbo']:.2f}**; Deflated Sharpe of best: **{rep['dsr_best']:.2f}**.", "",
        "## Verdict",
        ("**PASS**: may go to paper trading (90 days) before Akhil decides anything." if ok else
         "**FAIL**: " + "; ".join(fails) + ". Not traded, not even on paper."), "",
        "Gates (A168): train Sharpe > 0.5, profit in the hold-out, better than 95% of random, PBO < 0.5, DSR > 0.95.",
    ]
    return "\n".join(lines) + "\n"


def load(etfs=ETFS) -> tuple[dict[str, pd.DataFrame], str]:
    from src import data
    out = {}
    for s in etfs:
        d = data.get_daily(s, start=START, refresh=False, strict=False)
        d, _ = data.repair_spikes(d)
        out[s] = d
    first = max(d.index[0] for d in out.values()); last = min(d.index[-1] for d in out.values())
    return out, f"Yahoo Finance daily bars ({', '.join(e + '.NS' for e in etfs)}), {first:%d %b %Y} to {last:%d %b %Y}"


def run_idea(name: str, frames: dict[str, pd.DataFrame], **kw) -> dict:
    idea = IDEAS[name]
    variants = {f"{etf}|" + ",".join(f"{k}={v}" for k, v in p.items()): idea["fn"](df, p)
                for etf, df in frames.items() for p in idea["grid"]}
    return funnel({e: d["close"] for e, d in frames.items()}, variants, **kw)


def main(argv: list[str] | None = None) -> int:
    frames, source = load()
    out = ROOT / "reports"; out.mkdir(exist_ok=True)
    summary = [f"# A249 summary ({date.today():%d %b %Y}): Critical Trading daily-bar ideas on NSE ETFs", "",
               "| Idea | Video | Best variant | Train Sharpe | Hold-out | vs random | PBO | DSR | Verdict |",
               "|---|---|---|---|---|---|---|---|---|"]
    for name, idea in IDEAS.items():
        rep = run_idea(name, frames)
        (out / f"a249-{name}-{date.today():%Y-%m-%d}.md").write_text(report_md(name, idea, rep, source), encoding="utf-8")
        b, (ok, _) = rep["best"], verdict(rep)
        summary.append(f"| {name} | {idea['video']} | {b['variant']} | {b['train_sharpe']:.2f} | {b['holdout_total']:+.1%} "
                       f"| {rep['best_vs_random_pct']:.0f}% | {rep['pbo']:.2f} | {rep['dsr_best']:.2f} | {'PASS' if ok else 'FAIL'} |")
        print(summary[-1])
    summary += ["", "Paper only. Not advice. Gates and method: each idea's own report in this folder."]
    (out / f"a249-summary-{date.today():%Y-%m-%d}.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
