"""A564 parts: extra inputs at each trade's entry (closed bars and published data only), purged walk-forward folds,
and the take/size policies fixed before the run (research/quant-ml-2026-12-23.md). Tests: tests/test_quant_ml_parts.py.
Research only, not investment advice."""
from __future__ import annotations

import numpy as np
import pandas as pd

from of_features import atr, bars, last_closed

TFS = {"m5": "5min", "m15": "15min", "h1": "1h", "h4": "4h"}
SPANS = (9, 21, 50)
BLOCKS = [("2017-2019", "2017-01-01", "2020-01-01"), ("2020-2022", "2020-01-01", "2023-01-01"), ("2023-2026", "2023-01-01", "2027-01-01")]


def mtf_ema(m: pd.DataFrame, t: pd.DataFrame) -> pd.DataFrame:
    """EMA 9/21/50 on M5, M15, H1, H4: side of the last closed bar's close (+1 with the trade, -1 against), slope over
    3 bars, and an alignment score (how many of the 12 sides agree with the trade, -12..12)."""
    t = t.copy(); ti = pd.DatetimeIndex(t.t_in); s = np.where(t.side.values.astype(float) > 0, 1.0, -1.0); score = np.zeros(len(t))
    for tf, rule in TFS.items():
        b = bars(m, rule); k = last_closed(b, ti); ok = k >= 55; kk = np.maximum(k, 0); c = b.close.values
        for sp in SPANS:
            e = b.close.ewm(span=sp, adjust=False).mean().values
            side = np.where(ok, np.sign(c[kk] - e[kk]) * s, 0.0); slope = np.where(ok, np.sign(e[kk] - e[np.maximum(kk - 3, 0)]) * s, 0.0)
            t[f"ema{sp}_{tf}_side"] = side; t[f"ema{sp}_{tf}_slope"] = slope; score += side
    t["ema_align"] = score
    return t


def regime(m: pd.DataFrame, t: pd.DataFrame) -> pd.DataFrame:
    """Volatility regime: D1 ATR's rank among the last 250 days (0..1), and, when hmmlearn is installed, the chance that
    yesterday was in the high-volatility state of a 2-state Gaussian HMM on daily returns, fitted each year on the
    years before only."""
    t = t.copy(); ti = pd.DatetimeIndex(t.t_in)
    d = bars(m, "1D"); a = pd.Series(atr(d), index=d.index); k = last_closed(d, ti); kk = np.maximum(k, 0)
    rank = a.rolling(250, min_periods=120).apply(lambda x: (x[:-1] < x[-1]).mean(), raw=True).values
    t["vol_rank250"] = np.where(k >= 0, rank[kk], np.nan); t["hmm_hivol"] = np.nan
    try:
        from hmmlearn.hmm import GaussianHMM
    except ImportError:
        return t
    r = np.log(d.close).diff().fillna(0.0).values.reshape(-1, 1) * 100; prob = np.full(len(d), np.nan)
    years = sorted(set(d.index.year))
    for y in years[3:]:
        tr = d.index.year < y; te = d.index.year == y
        try:
            h = GaussianHMM(2, covariance_type="diag", n_iter=200, random_state=0).fit(r[tr])
        except Exception:  # noqa: BLE001
            continue
        hi = int(np.argmax(h.covars_.reshape(2, -1)[:, 0])); upto = np.flatnonzero(te)
        prob[upto] = hmm_filter(r[: upto[-1] + 1, 0], h.startprob_, h.transmat_, h.means_[:, 0],
                                np.sqrt(h.covars_.reshape(2, -1)[:, 0]))[upto, hi]   # forward filter: data up to that day only
    t["hmm_hivol"] = np.where(k >= 0, prob[kk], np.nan)
    return t


def hmm_filter(x: np.ndarray, start: np.ndarray, trans: np.ndarray, mu: np.ndarray, sd: np.ndarray) -> np.ndarray:
    """P(state at day i | returns up to day i) for a Gaussian HMM (no smoothing, so no look-ahead)."""
    lik = np.exp(-0.5 * ((x[:, None] - mu[None, :]) / sd[None, :]) ** 2) / sd[None, :] + 1e-300
    out = np.empty((len(x), len(mu))); a = start * lik[0]; out[0] = a / a.sum()
    for i in range(1, len(x)):
        a = (out[i - 1] @ trans) * lik[i]; out[i] = a / a.sum()
    return out


def session(t: pd.DataFrame) -> pd.DataFrame:
    """Broker server hour (UTC+2 winter / +3 summer) -> Asia, London, New York overlap, New York afternoon."""
    t = t.copy(); h = pd.DatetimeIndex(t.t_in).hour
    t["sess_asia"] = ((h >= 1) & (h < 9)).astype(float); t["sess_london"] = ((h >= 9) & (h < 15)).astype(float)
    t["sess_overlap"] = ((h >= 15) & (h < 19)).astype(float); t["sess_ny_late"] = ((h >= 19) | (h < 1)).astype(float)
    return t


def macro(t: pd.DataFrame, csv_path) -> pd.DataFrame:
    """FRED daily series (dollar index, 10-year real and nominal yields, VIX) usable from the end of the NEXT day."""
    t = t.copy(); cols = ["mac_dxy_ret5", "mac_dxy_ret20", "mac_ry_chg5", "mac_ry_lvl", "mac_us10_chg5", "mac_vix", "mac_vix_chg5"]
    try:
        d = pd.read_csv(csv_path, parse_dates=["date"]).set_index("date").sort_index().ffill()
    except Exception:  # noqa: BLE001
        for c in cols:
            t[c] = np.nan
        return t
    o = pd.DataFrame(index=d.index)
    g = lambda c: d[c] if c in d else pd.Series(np.nan, index=d.index)  # noqa: E731
    o["mac_dxy_ret5"] = np.log(g("dxy") / g("dxy").shift(5)); o["mac_dxy_ret20"] = np.log(g("dxy") / g("dxy").shift(20))
    o["mac_ry_chg5"] = g("ry") - g("ry").shift(5); o["mac_ry_lvl"] = g("ry"); o["mac_us10_chg5"] = g("us10") - g("us10").shift(5)
    o["mac_vix"] = g("vix"); o["mac_vix_chg5"] = g("vix") - g("vix").shift(5)
    o.index = o.index + pd.Timedelta(days=1, hours=23)
    s = np.where(t.side.values.astype(float) > 0, 1.0, -1.0); x = o.reindex(pd.DatetimeIndex(t.t_in), method="ffill")
    for c in cols:
        t[c] = x[c].values * (s if c in ("mac_dxy_ret5", "mac_dxy_ret20", "mac_ry_chg5", "mac_us10_chg5") else 1.0)
    return t


def cot(t: pd.DataFrame, frame: pd.DataFrame | None) -> pd.DataFrame:
    """Managed money net position (share of open interest), its 3-year rank and 13-week change, signed for the trade."""
    t = t.copy(); s = np.where(t.side.values.astype(float) > 0, 1.0, -1.0)
    for c in ("mm_net_share", "pct3y", "chg13"):
        v = frame[c].reindex(pd.DatetimeIndex(t.t_in), method="ffill").values if frame is not None else np.full(len(t), np.nan)
        t[f"cot_{c}"] = v * s if c != "pct3y" else np.where(s > 0, v, 1 - v)
    return t


def calendar(t: pd.DataFrame, events: pd.DatetimeIndex) -> pd.DataFrame:
    """Hours to the next and since the last scheduled high-impact US release (capped at 72)."""
    t = t.copy(); e = np.sort(events.values); ti = pd.DatetimeIndex(t.t_in).values; j = np.searchsorted(e, ti, "left")
    nxt = np.where(j < len(e), (e[np.minimum(j, len(e) - 1)] - ti) / np.timedelta64(1, "h"), 72.0)
    prv = np.where(j > 0, (ti - e[np.maximum(j - 1, 0)]) / np.timedelta64(1, "h"), 72.0)
    t["cal_h_to_next"] = np.minimum(nxt, 72.0); t["cal_h_since"] = np.minimum(prv, 72.0)
    return t


def folds(t_in: np.ndarray, t_out: np.ndarray, first: str = "2017-01-01", embargo_days: int = 5):
    """Quarterly walk-forward: each test quarter trains only on trades CLOSED before the quarter start minus the embargo
    (purged: a trade still open at the cut is left out of training)."""
    last = pd.Timestamp(t_in.max())
    for qs in pd.date_range(first, last, freq="QS-JAN"):
        qe = qs + pd.DateOffset(months=3)
        te = np.flatnonzero((t_in >= np.datetime64(qs)) & (t_in < np.datetime64(qe)))
        tr = np.flatnonzero(t_out < np.datetime64(qs - pd.Timedelta(days=embargo_days)))
        if len(te) and len(tr) >= 300:
            yield qs, tr, te


def kelly_mult(p: np.ndarray, b, f_ref, cap: float = 1.5) -> np.ndarray:
    """Capped fractional Kelly: f = p - (1-p)/b (b = average win R / average loss R from training); size = f / f_ref,
    0 when f <= 0 (skip), at most `cap` times the base risk."""
    b = np.maximum(np.asarray(b, float), 1e-6); fr = np.asarray(f_ref, float) * np.ones_like(p, dtype=float)
    f = p - (1 - p) / b; pos = (f > 0).astype(float)
    return np.where(fr > 0, np.clip(f / np.where(fr > 0, fr, 1.0), 0.0, cap) * pos, pos)


def vol_mult(atr_pct: np.ndarray, ref: float, lo: float = 0.5, hi: float = 1.5) -> np.ndarray:
    """Volatility target: base risk x (training median D1 ATR % / today's), kept within 0.5x..1.5x; missing -> 1."""
    x = np.where(np.isfinite(atr_pct) & (atr_pct > 0), ref / np.where(atr_pct > 0, atr_pct, 1.0), 1.0)
    x = np.clip(x, lo, hi)
    return np.where(np.isfinite(x), x, 1.0)
