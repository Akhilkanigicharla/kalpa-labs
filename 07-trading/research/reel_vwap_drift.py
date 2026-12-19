"""T0056-T0058: the "Drift VWAP Pullback" reel strategy (Matteo Conti, NQ) ported to gold, then the E8 Pro $10K money test.

Rules: research/reel-vwap-drift-2026-12-19.md (written before any result).
Usage (from 07-trading): python3 research/reel_vwap_drift.py /path/oanda_m1.parquet reports/reel-vwap-drift-2026-12-19.json
M1 parquet columns: time_utc, open, high, low, close, vol (OANDA tick volume).
Research only, not investment advice. The demo bot is not touched."""
from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd

TZ = "America/New_York"
STOP, TP_L, TP_S, SPREAD = 0.0040, 0.0020, 0.0025, 0.20
MAX_TRADES, MAX_LOSSES = 4, 2
START, TARGET, DAY_LOSS, MAX_LOSS = 10_000.0, 0.08, 0.025, 0.08
RISKS = (0.25, 0.5, 1.0)


def session_frames(m1: pd.DataFrame) -> pd.DataFrame:
    """NY-clock minutes 09:30-15:59 with day, minute-of-session and tick-weighted session VWAP sampled at 15-min closes."""
    m = m1.set_index(pd.to_datetime(m1.time_utc, utc=True).dt.tz_convert(TZ)).sort_index()
    mins = m.index.hour * 60 + m.index.minute
    m = m[(mins >= 570) & (mins < 960)].copy()
    m["day"] = m.index.normalize()
    m["sm"] = m.index.hour * 60 + m.index.minute - 570  # minute of session, 0 = 09:30
    tp = (m.high + m.low + m.close) / 3; w = m.vol.clip(lower=1.0)
    g = pd.DataFrame(dict(w=w, wp=w * tp)).groupby(m.day).cumsum()
    m["vwap_live"] = g.wp / g.w
    return m


def signals(m: pd.DataFrame, m1_close_utc: pd.Series) -> pd.DataFrame:
    """5-minute bars; at each close: 15-min VWAP (last completed 15-min bar), its value 15 min earlier, 60-min return."""
    b = m.groupby([m.day, m.sm // 5]).agg(open=("open", "first"), close=("close", "last"), vw=("vwap_live", "last"),
                                          t=("sm", "last"))
    b = b.reset_index().rename(columns={"sm": "b5"})
    b["close_sm"] = (b.b5 + 1) * 5  # session minute at which the 5-min bar is closed
    # 15-min VWAP: value at the end of the last completed 15-min bar (close_sm floored to 15)
    vw_at = m.groupby([m.day, m.sm]).vwap_live.last()
    def vw15(day, sm):
        k = (sm // 15) * 15 - 1
        return vw_at.get((day, k), np.nan) if k >= 0 else np.nan
    b["v15"] = [vw15(d, s) for d, s in zip(b.day, b.close_sm)]
    b["v15_prev"] = [vw15(d, s - 15) for d, s in zip(b.day, b.close_sm)]
    # close 60 min before the bar close, from the full 24h minute series (gold trades overnight)
    tclose = b.day + pd.to_timedelta(570 + b.close_sm - 1, unit="m")
    ref = m1_close_utc.reindex((tclose - pd.Timedelta(minutes=60)).dt.tz_convert("UTC"), method="ffill").values
    b["ret60"] = b.close.values / ref - 1
    b["red"] = b.close < b.open; b["green"] = b.close > b.open
    prev_red = b.groupby("day").red.shift(1, fill_value=False); prev_green = b.groupby("day").green.shift(1, fill_value=False)
    long_trend = (b.close > b.v15) & (b.v15 > b.v15_prev) & (b.ret60 >= 0.001)
    short_trend = (b.close < b.v15) & (b.v15 < b.v15_prev) & (b.ret60 <= -0.001)
    b["sig"] = np.where(long_trend & b.red & ~prev_red, 1, np.where(short_trend & b.green & ~prev_green, -1, 0))
    return b


def trades(m: pd.DataFrame, b: pd.DataFrame, spread: float = SPREAD) -> pd.DataFrame:
    """Walk each day: entry at the next minute open after a signal bar (fill from 10:30 to 15:30), stop first inside a minute."""
    out = []
    by_day = {d: g for d, g in m.groupby("day")}
    for day, bd in b[b.sig != 0].groupby("day"):
        g = by_day[day]; sm = g.sm.values; o, h, l, c = g.open.values, g.high.values, g.low.values, g.close.values
        free_at, n, losses = -1, 0, 0
        for _, r in bd.iterrows():
            e_sm = r.close_sm
            if e_sm < 60 or e_sm > 360 or e_sm < free_at or n >= MAX_TRADES or losses >= MAX_LOSSES:
                continue
            i = np.searchsorted(sm, e_sm)
            if i >= len(sm):
                continue
            side = int(r.sig); px = o[i]; sd = px * STOP; tp = px * (TP_L if side == 1 else TP_S)
            stop_px, tgt_px = px - side * sd, px + side * tp
            exit_px, j = None, i
            for j in range(i, len(sm)):
                if sm[j] >= 385:  # 15:55 flat
                    exit_px = o[j]; break
                if (side == 1 and l[j] <= stop_px) or (side == -1 and h[j] >= stop_px):
                    exit_px = stop_px; break
                if (side == 1 and h[j] >= tgt_px) or (side == -1 and l[j] <= tgt_px):
                    exit_px = tgt_px; break
            if exit_px is None:
                exit_px = c[-1]; j = len(sm) - 1
            R = (side * (exit_px - px) - spread) / sd
            out.append(dict(day=day.tz_localize(None), side=side, entry_sm=e_sm, R=R))
            n += 1; losses += R < 0; free_at = sm[j] + 1
    return pd.DataFrame(out)


def summary(t: pd.DataFrame) -> dict:
    d = t.day
    part = lambda x: round(float(x.R.mean()), 4) if len(x) else None
    return dict(trades=len(t), win=round(float((t.R > 0).mean()), 4), avg_R=part(t), before_2018=part(t[d < "2018-01-01"]),
                after_2018=part(t[d >= "2018-01-01"]), since_2024_12_19=part(t[d >= "2024-12-19"]),
                longs=int((t.side == 1).sum()), shorts=int((t.side == -1).sum()))


def attempt(day_lists: list, risk: float) -> tuple[str, int]:
    """One E8 Pro attempt over a sequence of days (each a list of trade R). Fixed $ risk on the $10K start."""
    bal, usd = START, START * risk / 100
    for k, rs in enumerate(day_lists, 1):
        day_start = bal
        for R in rs:
            bal += R * usd
            if bal - day_start <= -DAY_LOSS * START or bal <= START * (1 - MAX_LOSS):
                return "fail", k
            if bal >= START * (1 + TARGET):
                return "pass", k
    return "open", len(day_lists)


def money_test(t: pd.DataFrame, cal: pd.DatetimeIndex, seed: int = 7) -> dict:
    per_day = t.groupby("day").R.apply(list)
    days = [per_day.get(d, []) for d in cal]
    res = {}
    rng = np.random.default_rng(seed)
    pool = [per_day.get(d, []) for d in cal if d >= pd.Timestamp("2018-01-01")]
    for risk in RISKS:
        real = []
        for s in [i for i, d in enumerate(cal) if d >= pd.Timestamp("2024-01-01") and d.dayofweek == 0]:
            real.append(attempt(days[s:], risk))
        idx = rng.integers(0, len(pool), size=(20_000, 1500))
        mc = [attempt([pool[i] for i in row], risk) for row in idx]
        def tally(x):
            k = pd.Series([a for a, _ in x]).value_counts()
            passed = [n for a, n in x if a == "pass"]
            return dict(attempts=len(x), pass_rate=round(k.get("pass", 0) / len(x), 4), fail=int(k.get("fail", 0)),
                        open=int(k.get("open", 0)), median_days_to_pass=float(np.median(passed)) if passed else None)
        mr = tally(mc); p = mr["pass_rate"]
        mr["pass_at_least_one_of_4"] = round(1 - (1 - p) ** 4, 4)
        res[f"{risk}%"] = dict(real_path_2024_on=tally(real), monte_carlo=mr)
    return res


def main(src: str, dst: str) -> None:
    m1 = pd.read_parquet(src)
    c_utc = pd.Series(m1.close.values, index=pd.to_datetime(m1.time_utc, utc=True)).sort_index()
    m = session_frames(m1)
    b = signals(m, c_utc)
    t = trades(m, b); t2 = trades(m, b, spread=2 * SPREAD)
    s = summary(t); s["doubled_spread_avg_R"] = round(float(t2.R.mean()), 4)
    s["A401_pass"] = bool(s["trades"] >= 200 and all(s[k] is not None and s[k] > 0 for k in
                          ("before_2018", "after_2018", "since_2024_12_19", "doubled_spread_avg_R")))
    cal = pd.DatetimeIndex(sorted(m.day.dt.tz_localize(None).unique()))
    out = dict(step1=s, by_year=t.groupby(t.day.dt.year).R.agg(["count", "mean"]).round(4).reset_index().values.tolist())
    out["step2_e8_pro_10k"] = money_test(t, cal)  # run regardless, for the record; a step-1 fail still ends the test
    json.dump(out, open(dst, "w"), indent=1, default=str)
    print(json.dumps(dict(step1=s), default=str))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
