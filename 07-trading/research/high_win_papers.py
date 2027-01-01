"""A654: inputs and rules from published research that the gold tests had not used (sources: high-win-2027-01-02.md). Every value at minute i uses only minutes that closed before it."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent)]
import fb_core as C  # noqa: E402
import gq_inputs as GI  # noqa: E402

SIDED = {"p_burst_5", "p_burst_30", "p_ou_z", "p_slope", "p_rev_z", "p_rev_vix", "p_jump", "p_skew", "p_day"}


def clocks(ix):
    """Server time is New York + 7 hours. -> New York and London clock minutes"""
    ny = ix - pd.Timedelta(hours=7); u = ny.tz_localize("America/New_York", ambiguous=False, nonexistent="shift_forward"); lo = u.tz_convert("Europe/London"); return ny.hour * 60 + ny.minute, lo.hour * 60 + lo.minute


def fed(ix):
    """Hours to the next Fed statement (14:00 New York), nan when it is over three days away."""
    b = (C.EXE / "CMlGate_model.mqh").read_text(); b = b[b.index("MLG_NEWS_UTC[]"):]; z = pd.DatetimeIndex(np.array([int(v) for v in b[b.index("{") + 1:b.index("}")].split(",")], np.int64).astype("datetime64[s]")); ny = z.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); ev = np.sort(ny[ny.hour == 14].values.astype("datetime64[ns]")); q = (ix - pd.Timedelta(hours=7)).values.astype("datetime64[ns]"); k = np.searchsorted(ev, q); h = np.full(len(q), np.nan); ok = k < len(ev); h[ok] = (ev[k[ok]] - q[ok]) / np.timedelta64(1, "h"); return np.where(h <= 72, h, np.nan)


def features(m, i, macro):
    c = np.log(m.close.values); r = pd.Series(np.diff(c, prepend=c[0])); gap = np.r_[True, np.diff(m.index.values) > np.timedelta64(30, "m")]; r[gap] = 0.0; at = lambda s: np.asarray(s, float)[i - 1]; ix = m.index[i]; out = {}  # noqa: E731
    for w, v in ((5, 25), (30, 150)): mu, sd = r.ewm(span=w).mean(), np.sqrt((r ** 2).ewm(span=v).mean()); out[f"p_burst_{w}"] = at(mu * np.sqrt(w) / sd.clip(lower=1e-7))
    p15 = pd.Series(c, index=m.index).groupby(m.index.floor("15min")).last(); x, y = p15.shift(), p15; W = 96; cov = (x * y).rolling(W).mean() - x.rolling(W).mean() * y.rolling(W).mean(); var = (x ** 2).rolling(W).mean() - x.rolling(W).mean() ** 2; b = (cov / var.clip(lower=1e-14)).clip(.01, .9999); mean = p15.rolling(W).mean(); sd = p15.rolling(W).std(); half = np.log(.5) / np.log(b) / 4
    ou = pd.DataFrame(dict(z=(p15 - mean) / sd.clip(lower=1e-7), half=half)); ou.index = ou.index + pd.Timedelta(minutes=15); ou = ou.reindex(ix, method="ffill"); out["p_ou_z"], out["p_ou_half"] = ou.z.values, ou.half.values
    ny, lo = clocks(ix); ny, lo = np.asarray(ny, float), np.asarray(lo, float); out["p_fix_am"], out["p_fix_pm"] = 630 - lo, 900 - lo; out["p_fed_hours"] = fed(ix)
    d = pd.Series(m.close.values, index=m.index).groupby(m.index.normalize()).last(); L = np.log(d); e = L.ewm(alpha=.06, adjust=False).mean().diff(); z = ((e - e.expanding(250).mean()) / e.expanding(250).std()).clip(-3, 3); bull = .6 * (z + 3) / 6 + .4 * (L > L.shift(50)); f = pd.DataFrame(dict(bull=bull, slope=np.sign(e) * z.abs())); f.index = f.index + pd.Timedelta(days=1); f = f.reindex(ix, method="ffill"); out["p_bull"], out["p_slope"] = f.bull.values, f.slope.values
    day = np.sqrt((r ** 2).ewm(span=1440).mean()) * np.sqrt(60); out["p_rev_z"] = at(r.rolling(60).sum() / day.clip(lower=1e-7)); vix = GI.ffill_at(GI.macro_frame(macro), ix).mac_vix_lvl.values.astype(float); out["p_rev_vix"] = out["p_rev_z"] * vix / 20
    bv = np.sqrt((r.abs() * r.abs().shift()).rolling(240).mean() * np.pi / 2).shift(); J = (r / bv.clip(lower=1e-7)).fillna(0); hi, lw = J.rolling(60).max(), J.rolling(60).min(); out["p_jump"] = at(np.where(hi > -lw, hi, lw))
    r5 = pd.Series(r.values, index=m.index).groupby(m.index.floor("5min")).sum(); N = 1380; sk = np.sqrt(N) * (r5 ** 3).rolling(N).sum() / ((r5 ** 2).rolling(N).sum() ** 1.5).clip(lower=1e-14); sk.index = sk.index + pd.Timedelta(minutes=5); out["p_skew"] = sk.reindex(ix, method="ffill").values
    hm = np.asarray(m.index.hour * 60 + m.index.minute); s = pd.Series(np.where(hm < 1230, c, np.nan), index=m.index).groupby(m.index.normalize()).last().ffill(); s.index = s.index + pd.Timedelta(minutes=1230); ref = s.reindex(ix, method="ffill").values; out["p_day"] = (c[i - 1] - ref) * 100; out["p_settle"] = np.where(ny < 810, 810 - ny, 2250 - ny)
    return pd.DataFrame(out).astype(float)


def turned(f, n):
    """The buy rows, then the sell rows: an input with a direction is turned to the trade's side."""
    b, s = f.copy(), f.copy()
    for c in SIDED: s[c] = -s[c]
    b["p_bull_side"], s["p_bull_side"] = f.p_bull, 1 - f.p_bull; return pd.concat([b, s], ignore_index=True)


def rules(f):
    """Side of the trade at each moment: 1 buy, -1 sell, 0 none"""
    z = lambda k, s: np.where(np.nan_to_num(k.astype(float)) > 0, s, 0)  # noqa: E731
    return {"Drift burst, against a burst over 4": z(f.p_burst_5.abs() > 4, -np.sign(f.p_burst_5)), "Mean reversion band with a stop": z((f.p_ou_z.abs() >= 2) & (f.p_ou_z.abs() <= 3.5) & (f.p_ou_half < 6), -np.sign(f.p_ou_z)), "London fixing, sell 30 minutes before": z((f.p_fix_am == 30) | (f.p_fix_pm == 30), -1), "Day before the Fed, buy": z((f.p_fed_hours <= 24) & (f.p_fed_hours > 23.5), 1),
            "Forecast-to-Fill, one buy a day": z((f.p_bull >= .52) & (f.p_slope > 0) & (f.p_settle == 810 - 480), 1), "Reversal when fear is high": z((f.p_rev_z.abs() > 3) & ((f.p_rev_vix / f.p_rev_z.replace(0, np.nan)) > 1), -np.sign(f.p_rev_z))}
