"""Crypto backtest engine and signals (research only; nothing here places an order).

Rules are fixed from published papers before running (see crypto-strategies note, 24 Dec 2026):
Donchian ensemble = Zarattini, Pagani, Barbon 2025; 28/5 momentum = Han, Kang, Ryu; moving averages = Detzel et al.
Decisions use data up to a day's close and are filled at the NEXT day's open, with a cost on every fill.
"""
import numpy as np
import pandas as pd

LOOKBACKS = (5, 10, 20, 30, 60, 90, 150, 250, 360)
ANN = 365
INDIA_VDA_TAX = 0.312  # 30% + 4% cess, no surcharge; losses never offset gains (illustration)


def load_spot(path):
    df = pd.read_csv(path, parse_dates=["date"])
    piv = lambda col: df.pivot(index="date", columns="symbol", values=col).sort_index()
    return piv("open"), piv("close"), piv("quote_volume")


def donchian_fraction(close, lookbacks=LOOKBACKS):
    """Share of the breakout models that are long (0..1) at each day's close."""
    c = close.to_numpy(float)
    out = np.zeros(len(c))
    for n in lookbacks:
        hi = close.rolling(n, min_periods=n).max().to_numpy()
        lo = close.rolling(n, min_periods=n).min().to_numpy()
        pos, stop = False, np.nan
        for t in range(len(c)):
            if np.isnan(hi[t]) or np.isnan(c[t]):
                pos = False
                continue
            mid = (hi[t] + lo[t]) / 2
            if not pos:
                if c[t] >= hi[t]:
                    pos, stop = True, mid
            else:
                stop = max(stop, mid)
                if c[t] <= stop:
                    pos = False
            out[t] += pos
    return pd.Series(out / len(lookbacks), index=close.index)


def vol_weight(close, target=0.25, window=90, cap=1.0):
    vol = close.pct_change().rolling(window, min_periods=window).std() * np.sqrt(ANN)
    return (target / vol).clip(upper=cap)


def tsmom_fraction(close, lookback=28, hold=5):
    """Han et al.: long if the past `lookback`-day return is positive, held `hold` days, start days staggered."""
    on = (close.pct_change(lookback) > 0).astype(float).where(close.pct_change(lookback).notna())
    return on.rolling(hold, min_periods=hold).mean()


def ma_fraction(close, window):
    return (close > close.rolling(window, min_periods=window).mean()).astype(float)


def members_by_month(rank, n):
    """Dict month-start -> list of the top-n symbols by 30-day median volume (decided on past data only)."""
    r = rank[rank["rank"] <= n]
    return {pd.Timestamp(m): list(g["symbol"]) for m, g in r.groupby("month")}


def membership_mask(index, columns, members):
    mask = pd.DataFrame(False, index=index, columns=columns)
    months = sorted(members)
    for i, m in enumerate(months):
        end = months[i + 1] if i + 1 < len(months) else index[-1] + pd.Timedelta(days=1)
        cols = [s for s in members[m] if s in mask.columns]
        mask.loc[(mask.index >= m) & (mask.index < end), cols] = True
    return mask


def simulate(opens, closes, weights, cost, start, band=0.20, tax=False, cash0=1000.0, signals=None):
    """Walk day by day. weights[t] is decided at close t and filled at open t+1.
    cost: dict symbol -> cost per side (fraction); key '*' is the default.
    signals (optional): the entry/exit signal behind each weight; a change in it is traded at once, while a
    change in size alone (volatility drift) is traded only when the weight is off by more than `band`.
    Returns daily equity (at close), and a dict of counters."""
    syms = [s for s in weights.columns if s in closes.columns]
    O, C = opens[syms].to_numpy(float), closes[syms].to_numpy(float)
    W = weights[syms].fillna(0.0).to_numpy(float)
    S = W if signals is None else signals.reindex(weights.index)[syms].fillna(0.0).to_numpy(float)
    kc = np.array([cost.get(s, cost["*"]) for s in syms])
    idx = closes.index
    i0 = idx.searchsorted(pd.Timestamp(start))
    units, avg_cost = np.zeros(len(syms)), np.zeros(len(syms))
    last_sig = np.zeros(len(syms))
    cash, eq, fees, taxes, fills, turnover = cash0, [], 0.0, 0.0, 0, 0.0
    expo = []
    for t in range(i0, len(idx)):
        px = np.where(np.isnan(O[t]), 0.0, O[t])
        equity = cash + float(units @ px)
        tgt_w = W[t - 1] if t > 0 else np.zeros(len(syms))
        tot = tgt_w.sum()
        if tot > 1.0:
            tgt_w = tgt_w / tot  # never borrow
        cur_w = units * px / equity if equity > 0 else np.zeros(len(syms))
        for i in np.argsort(tgt_w - cur_w):  # sells first, then buys
            if px[i] <= 0:
                continue
            sig = S[t - 1][i] if t > 0 else 0.0
            changed = abs(sig - last_sig[i]) > 1e-9
            off = abs(tgt_w[i] - cur_w[i]) > band * max(tgt_w[i], 1e-9)
            if not (changed or (off and tgt_w[i] > 0)) and not (tgt_w[i] == 0 and units[i] > 0):
                continue
            dv = tgt_w[i] * equity - units[i] * px[i]
            if abs(dv) < 1.0:  # under one dollar: skip
                last_sig[i] = sig
                continue
            if dv > 0:
                dv = min(dv, max(cash / (1 + kc[i]), 0.0))
                if dv < 1.0:
                    continue
                q = dv / px[i]
                avg_cost[i] = (avg_cost[i] * units[i] + dv) / (units[i] + q)
                units[i] += q
                cash -= dv * (1 + kc[i])
            else:
                q = min(-dv / px[i], units[i])
                gain = q * (px[i] - avg_cost[i])
                if tax and gain > 0:
                    taxes += INDIA_VDA_TAX * gain
                    cash -= INDIA_VDA_TAX * gain
                units[i] -= q
                cash += q * px[i] * (1 - kc[i])
                dv = -q * px[i]
            fees += abs(dv) * kc[i]
            turnover += abs(dv) / equity
            fills += 1
            last_sig[i] = sig
        pc = np.where(np.isnan(C[t]), px, C[t])
        e = cash + float(units @ pc)
        eq.append(e)
        expo.append(float(units @ pc) / e if e > 0 else 0.0)
    eqs = pd.Series(eq, index=idx[i0:])
    years = len(eqs) / ANN
    info = {"fills": fills, "fees_pct_of_start": 100 * fees / cash0, "tax_pct_of_start": 100 * taxes / cash0,
            "turnover_per_year": turnover / years, "avg_exposure": float(np.mean(expo))}
    return eqs, info


def stats(eq, start=None, end=None):
    e = eq.loc[start:end] if (start or end) else eq
    if len(e) < 30:
        return None
    r = e.pct_change().dropna()
    yrs = len(r) / ANN
    cagr = (e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1
    vol = r.std() * np.sqrt(ANN)
    dd = (e / e.cummax() - 1).min()
    by_year = e.groupby(e.index.year).agg(lambda s: s.iloc[-1]) / e.groupby(e.index.year).agg(lambda s: s.iloc[0]) - 1
    return {"total_return_pct": round(float(100 * (e.iloc[-1] / e.iloc[0] - 1)), 1), "cagr_pct": round(float(100 * cagr), 1),
            "vol_pct": round(float(100 * vol), 1), "sharpe": round(float(r.mean() / r.std() * np.sqrt(ANN)) if r.std() > 0 else 0.0, 2),
            "max_drawdown_pct": round(float(100 * dd), 1), "worst_year_pct": round(float(100 * by_year.min()), 1),
            "losing_years": int((by_year < 0).sum()), "years": {int(k): round(float(100 * v), 1) for k, v in by_year.items()}}
