"""Run the pre-registered crypto strategy tests on free public Binance history. SIMULATED results only.
Usage: python3 crypto_bt_run.py <data dir> <out dir>"""
import json, sys
import numpy as np
import pandas as pd
from crypto_bt_core import (ANN, donchian_fraction, vol_weight, tsmom_fraction, ma_fraction, load_spot,
                            members_by_month, membership_mask, simulate, stats)

START, IS_END, HOLD_START = "2018-08-17", "2025-03-19", "2025-04-01"
MAJORS = ("BTCUSDT", "ETHUSDT")
BASE = {"BTCUSDT": 0.0011, "ETHUSDT": 0.0011, "*": 0.0015}   # per side: Binance spot taker + slippage
DOUBLE = {k: 2 * v for k, v in BASE.items()}


def run_all(data, out):
    O, C, V = load_spot(f"{data}/spot_daily.csv.gz")
    rank = pd.read_csv(f"{data}/monthly_rank.csv.gz")
    rows, curves = [], {}

    def add(name, family, weights, universe, signals=None):
        w = weights.reindex(C.index).fillna(0.0)
        sg = None if signals is None else signals.reindex(C.index).fillna(0.0)
        for label, cost, tax in (("base", BASE, False), ("double", DOUBLE, False), ("india_tax", BASE, True)):
            eq, info = simulate(O, C, w, cost, START, tax=tax, signals=sg)
            for per, a, b in (("full", None, None), ("in_sample", None, IS_END), ("holdout", HOLD_START, None)):
                s = stats(eq, a, b)
                if s:
                    rows.append({"strategy": name, "family": family, "universe": universe, "costs": label, "period": per,
                                 **{k: v for k, v in s.items() if k != "years"}, **info, "years": json.dumps(s["years"])})
            if label == "base":
                curves[name] = eq

    # benchmarks: buy and hold
    for s in MAJORS:
        add(f"hold_{s[:3]}", "buy_and_hold", pd.DataFrame({s: 1.0}, index=C.index), s[:3])
    add("hold_BTC_ETH_50_50", "buy_and_hold", pd.DataFrame({"BTCUSDT": 0.5, "ETHUSDT": 0.5}, index=C.index), "BTC+ETH")

    frac = {s: donchian_fraction(C[s].dropna()).reindex(C.index) for s in C.columns}
    frac = pd.DataFrame(frac)
    vw = pd.DataFrame({s: vol_weight(C[s]) for s in C.columns})
    ts = pd.DataFrame({s: tsmom_fraction(C[s]) for s in C.columns})

    # idea 1: Donchian ensemble, long only
    for s in MAJORS:
        add(f"donchian_voltarget_{s[:3]}", "trend_donchian", (frac[s] * vw[s]).to_frame(s), s[:3], frac[s].to_frame(s))
        add(f"donchian_fullsize_{s[:3]}", "trend_donchian", frac[s].to_frame(s), s[:3])
    add("donchian_voltarget_BTC_ETH", "trend_donchian", pd.DataFrame({s: 0.5 * frac[s] * vw[s] for s in MAJORS}), "BTC+ETH", frac[list(MAJORS)])
    add("donchian_fullsize_BTC_ETH", "trend_donchian", pd.DataFrame({s: 0.5 * frac[s] for s in MAJORS}), "BTC+ETH")
    masks = {n: membership_mask(C.index, C.columns, members_by_month(rank, n)) for n in (10, 20)}
    for n in (10, 20):
        add(f"donchian_voltarget_top{n}", "trend_donchian", (frac * vw).where(masks[n], 0.0) / n, f"top{n}", frac.where(masks[n], 0.0))
        add(f"donchian_fullsize_top{n}", "trend_donchian", frac.where(masks[n], 0.0) / n, f"top{n}")

    # idea 2: 28-day momentum held 5 days (long or cash), and moving-average cross-checks
    for s in MAJORS:
        add(f"tsmom_28_5_{s[:3]}", "trend_tsmom", ts[s].to_frame(s), s[:3])
    add("tsmom_28_5_BTC_ETH", "trend_tsmom", pd.DataFrame({s: 0.5 * ts[s] for s in MAJORS}), "BTC+ETH")
    add("tsmom_28_5_top10", "trend_tsmom", ts.where(masks[10], 0.0) / 10, "top10")
    for win in (20, 50, 100):
        add(f"above_ma{win}_BTC", "trend_ma", ma_fraction(C["BTCUSDT"], win).to_frame("BTCUSDT"), "BTC")
        add(f"above_ma{win}_BTC_ETH", "trend_ma", pd.DataFrame({s: 0.5 * ma_fraction(C[s], win) for s in MAJORS}), "BTC+ETH")

    # idea 3: weekly cross-sectional momentum on the top 20, long only, with and without a trend filter
    r14, monday = C.pct_change(14), C.index.dayofweek == 6   # decided Sunday close, filled Monday open
    for filt in (False, True):
        w = pd.DataFrame(np.nan, index=C.index, columns=C.columns)
        for d in C.index[monday]:
            elig = r14.loc[d].where(masks[20].loc[d]).dropna()
            k = max(1, int(round(0.3 * len(elig)))) if len(elig) else 0
            pick = elig.nlargest(k).index
            row = pd.Series(0.0, index=C.columns)
            if k:
                on = (C.pct_change(28).loc[d, pick] > 0) if filt else pd.Series(True, index=pick)
                row[pick] = on.astype(float) / k
            w.loc[d] = row
        add("xs_momentum_top20" + ("_trend_filter" if filt else ""), "cross_sectional", w.ffill(), "top20")

    res = pd.DataFrame(rows)
    res.to_csv(f"{out}/results.csv", index=False)
    pd.DataFrame(curves).round(2).to_csv(f"{out}/equity_curves_base.csv")
    return res


def carry(data, sym, enter=0.10, leave=0.0):
    """Long spot, short the same notional of the perpetual; half the money on each side (no borrowing)."""
    spot = pd.read_csv(f"{data}/spot_daily.csv.gz", parse_dates=["date"])
    spot = spot[spot.symbol == sym].set_index("date")["close"]
    perp = pd.read_csv(f"{data}/perp_daily_{sym}.csv.gz", parse_dates=["date"]).set_index("date")["close"]
    f = pd.read_csv(f"{data}/funding_{sym}.csv.gz", parse_dates=["time_utc"])
    fday = f.set_index("time_utc")["funding_rate"].resample("1D").sum()
    df = pd.DataFrame({"spot": spot, "perp": perp, "fund": fday}).dropna()
    gross = 0.5 * (df.spot.pct_change() - df.perp.pct_change()) + 0.5 * df.fund   # short perp receives funding
    trail = df.fund.rolling(7).mean() * ANN
    on, state = [], False
    for x in trail:
        state = (x > enter) if not state else (x > leave)
        on.append(state)
    on = pd.Series(on, index=df.index).shift(1, fill_value=False)   # act the next day
    side_cost = 0.5 * (0.0011 + 0.0006)                             # spot taker + perp taker on half the money each
    out = {}
    for name, pos in (("always_on", pd.Series(True, index=df.index)), ("only_when_funding_above_10pct", on)):
        for label, mult in (("base", 1), ("double", 2)):
            flips = pos.astype(int).diff().abs().fillna(pos.astype(int))
            r = gross.where(pos, 0.0).fillna(0.0) - flips * side_cost * mult
            eq = (1 + r).cumprod() * 1000
            out[f"{name}|{label}"] = {p: stats(eq, a, b) for p, a, b in (("full", None, None), ("in_sample", None, IS_END), ("holdout", HOLD_START, None))}
            out[f"{name}|{label}"]["days_in_trade_pct"] = round(float(100 * pos.mean()), 1)
    out["funding_annualised_pct_by_year"] = {int(y): round(float(100 * v * ANN), 1) for y, v in df.fund.groupby(df.index.year).mean().items()}
    out["first_day"] = str(df.index[0].date())
    return out


def time_of_day(data):
    h = pd.read_csv(f"{data}/btc_hourly_21_23.csv.gz")
    h["day"], h["hr"] = h.hour_utc.str[:10], h.hour_utc.str[11:13].astype(int)
    p = h.pivot_table(index="day", columns="hr", values="open").dropna()
    p.index = pd.to_datetime(p.index)
    g = p[23] / p[21] - 1
    out = {}
    for label, c in (("gross", 0.0), ("perp_taker_6bps", 0.0006), ("spot_taker_11bps", 0.0011)):
        eq = (1 + g - 2 * c).cumprod() * 1000
        out[label] = {p_: stats(eq, a, b) for p_, a, b in (("full", START, None), ("in_sample", START, IS_END), ("holdout", HOLD_START, None))}
    out["avg_gross_move_bps"] = round(float(1e4 * g.loc[START:].mean()), 2)
    return out


if __name__ == "__main__":
    data, out = sys.argv[1], sys.argv[2]
    res = run_all(data, out)
    extra = {"carry": {s: carry(data, s) for s in MAJORS}, "time_of_day_btc_21_23_utc": time_of_day(data)}
    json.dump(extra, open(f"{out}/carry_and_time_of_day.json", "w"), indent=1)
    cols = ["strategy", "costs", "period", "total_return_pct", "cagr_pct", "sharpe", "max_drawdown_pct", "worst_year_pct", "losing_years", "fills", "avg_exposure"]
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
    print(res[cols].to_string(index=False))
    print(json.dumps(extra, indent=1)[:6000])
