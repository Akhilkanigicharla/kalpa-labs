"""A585: the eight scorers of the quant-grade gold brain. Each learns the trade's net R (double costs, clipped -1.5..8) under
exits A, C, D and B, walk-forward by year with purge and embargo (folds()), and returns out-of-sample predictions only.
Fixed settings, nothing tuned on results. Rules: research/gold-quant-brain-2026-12-25.md."""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

MENU = ["A", "C", "D", "B"]
YEARS = range(2015, 2027)
EMBARGO = np.timedelta64(10, "D")
CLIP = (-1.5, 8.0)
GB = dict(n_estimators=200, learning_rate=0.03, num_leaves=15, min_child_samples=120, subsample=0.8, subsample_freq=1,
          colsample_bytree=0.6, reg_lambda=5.0, verbose=-1, deterministic=True, force_row_wise=True, n_jobs=1)


def folds(t_in, last_close, years=YEARS):
    """(year, train rows, test rows). Training: every exit of the trade had closed 10 days before the year began."""
    t_in = np.asarray(t_in).astype("datetime64[ns]"); last_close = np.asarray(last_close).astype("datetime64[ns]")
    for y in years:
        a, b = np.datetime64(f"{y}-01-01"), np.datetime64(f"{y + 1}-01-01")
        te = np.flatnonzero((t_in >= a) & (t_in < b)); tr = np.flatnonzero((last_close < a - EMBARGO) & (t_in < a))
        if len(te) and len(tr) >= 500:
            yield y, tr, te


def onehot(setup):
    s = np.nan_to_num(np.asarray(setup, float), nan=-1).astype(int)
    return np.stack([(s == k).astype(float) for k in range(10)], axis=1)


def prep(Ftr, Fte):
    """Median fill, scale and clip with training numbers only."""
    med = np.nanmedian(Ftr, axis=0); med = np.where(np.isfinite(med), med, 0.0); f = lambda Z: np.where(np.isfinite(Z), Z, med)  # noqa: E731
    A, B = f(Ftr), f(Fte); mu, sd = A.mean(0), A.std(0); sd = np.where(sd > 1e-9, sd, 1.0)
    return np.clip((A - mu) / sd, -4, 4), np.clip((B - mu) / sd, -4, 4)


def base_mean(F, Y, S, tr, te, setup, k=50.0):
    out = np.zeros((len(te), Y.shape[1])); g = Y[tr].mean(0)
    for q in np.unique(setup):
        a = tr[setup[tr] == q]; out[setup[te] == q] = (Y[a].sum(0) + k * g) / (len(a) + k)
    return out


def ridge(F, Y, S, tr, te, setup, alpha=1000.0):
    from sklearn.linear_model import Ridge
    A, B = prep(F[tr], F[te]); A = np.hstack([A, onehot(setup[tr])]); B = np.hstack([B, onehot(setup[te])])
    return Ridge(alpha=alpha).fit(A, Y[tr]).predict(B)


def lgbm(F, Y, S, tr, te, setup, seeds=5):
    import lightgbm as lgb
    out = np.zeros((len(te), Y.shape[1]))
    for j in range(Y.shape[1]):
        for sd in range(seeds):
            out[:, j] += lgb.LGBMRegressor(random_state=sd, **GB).fit(F[tr], Y[tr, j]).predict(F[te]) / seeds
    return out


def tabicl(F, Y, S, tr, te, setup, cap=8000, n_est=4):
    from tabicl import TabICLRegressor
    tr = tr[-cap:]; A, B = prep(F[tr], F[te]); out = np.zeros((len(te), Y.shape[1]))
    for j in range(Y.shape[1]):
        t0 = time.time(); m = TabICLRegressor(n_estimators=n_est, random_state=0, device="cpu", batch_size=1)
        m.fit(A, Y[tr, j]); out[:, j] = m.predict(B); print("TABICL", len(tr), len(te), MENU[j], round(time.time() - t0), "s", flush=True)
    return out


def gru(F, Y, S, tr, te, setup, seeds=3, epochs=12, hid=32):
    import torch
    from torch import nn
    A, B = prep(F[tr], F[te]); A = np.hstack([A, onehot(setup[tr])]); B = np.hstack([B, onehot(setup[te])]); out = np.zeros((len(te), Y.shape[1]))
    my = Y[tr].mean(0); T = lambda z: torch.tensor(np.asarray(z), dtype=torch.float32)  # noqa: E731

    class Net(nn.Module):
        def __init__(s, c, f, k):
            super().__init__(); s.g = nn.GRU(c, hid, batch_first=True); s.f = nn.Sequential(nn.Linear(f, hid), nn.ReLU())
            s.o = nn.Sequential(nn.Dropout(0.3), nn.Linear(2 * hid, hid), nn.ReLU(), nn.Dropout(0.3), nn.Linear(hid, k))

        def forward(s, x, f):
            return s.o(torch.cat([s.g(x)[1][0], s.f(f)], 1))
    Xs, Fs, Ys, Xt, Ft = T(S[tr]), T(A), T(Y[tr] - my), T(S[te]), T(B)
    for sd in range(seeds):
        torch.manual_seed(sd); net = Net(S.shape[2], A.shape[1], Y.shape[1]); op = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1e-2)
        for _ in range(epochs):
            net.train()
            for ix in torch.randperm(len(Xs)).split(256):
                op.zero_grad(); ((net(Xs[ix], Fs[ix]) - Ys[ix]) ** 2).mean().backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.0); op.step()
        net.eval()
        with torch.no_grad():
            out += np.vstack([net(a, b).numpy() for a, b in zip(Xt.split(1024), Ft.split(1024))]) / seeds
    return out + my


def sequences(m: pd.DataFrame, vol, t: pd.DataFrame, n=96) -> np.ndarray:
    """Last n closed M15 bars before each entry, seen from the trade's side, in units of the last ATR."""
    b = m.resample("15min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    b["vol"] = 1.0 if vol is None else vol.resample("15min").sum().reindex(b.index).fillna(0).values
    end = b.index.values + np.timedelta64(15, "m"); k = np.searchsorted(end, t.t_in.values.astype("datetime64[ns]"), "right")
    o, h, l, c, v = (b[x].values for x in ("open", "high", "low", "close", "vol")); pc = np.r_[c[0], c[:-1]]
    atr = pd.Series(np.maximum.reduce([h - l, np.abs(h - pc), np.abs(l - pc)])).rolling(14).mean().values
    lv = np.log1p(v); lv = lv - pd.Series(lv).rolling(480, min_periods=20).mean().values; s = t.side.values.astype(float); e = t.entry.values
    out = np.zeros((len(t), n, 5), np.float32)
    for j in range(len(t)):
        a = k[j] - n
        if a < 14:
            continue
        w = slice(a, k[j]); q = atr[k[j] - 1]; hi, lo = (h[w], l[w]) if s[j] > 0 else (l[w], h[w])
        out[j] = np.column_stack([s[j] * (c[w] - e[j]), s[j] * (c[w] - o[w]), s[j] * (hi - e[j]), s[j] * (lo - e[j]), lv[w] * q]) / q
    return np.clip(np.nan_to_num(out), -15, 15)


def top20(F: np.ndarray, Y: np.ndarray, last_close, t_in, names) -> list:
    """The 20 inputs with the most LightGBM gain on trades closed before 2014 (no test year is touched)."""
    import lightgbm as lgb
    tr = np.flatnonzero(np.asarray(last_close).astype("datetime64[ns]") < np.datetime64("2014-01-01")); g = np.zeros(F.shape[1])
    for j in range(Y.shape[1]):
        for sd in range(5):
            g += lgb.LGBMRegressor(random_state=sd, **GB).fit(F[tr], Y[tr, j]).booster_.feature_importance("gain")
    return [names[i] for i in np.argsort(-g)[:20]]


def walk(kind, F, Y, S, t_in, last_close, setup, years=YEARS):
    fn = {"base": base_mean, "ridge": ridge, "lgbm": lgbm, "tabicl": tabicl, "gru": gru}[kind]; out = np.full(Y.shape, np.nan); Yc = np.clip(Y, *CLIP)
    for y, tr, te in folds(t_in, last_close, years):
        t0 = time.time(); out[te] = fn(F, Yc, S, tr, te, setup); print("FOLD", kind, y, len(tr), len(te), round(time.time() - t0), "s", flush=True)
    return out


def live_clock(E: np.ndarray, t_in, names) -> np.ndarray:
    """The 10 demo inputs as CExitBrain::Features fills them today: hour and weekday in UTC, while the models were trained
    on the trade list's server time (New York + 7 h)."""
    E = np.array(E, float); ti = pd.DatetimeIndex(t_in); u = (ti - pd.Timedelta("7h")).tz_localize("America/New_York", ambiguous=False, nonexistent="shift_forward").tz_convert("UTC")
    E[:, names.index("hour")] = u.hour; E[:, names.index("wday")] = u.weekday; return E


def demo_copy(E, Y, t_in, last_close, years=YEARS, live=None):
    """The demo's v2.5 brain, refitted each year the way exit_brain_export / size_brain_export fit it: LightGBM picks A or B,
    a second one sets 1.5x / 0.5x. -> pick (0 A, 3 B in MENU order), size. live = the inputs as the running EA reads them."""
    L = E if live is None else live
    import lightgbm as lgb
    import exit_brain_export as EX
    import size_brain_export as SZ
    n = len(Y); pick = np.full(n, -1); size = np.ones(n); ra, rb = Y[:, 0], Y[:, 3]; y = (ra > rb).astype(int); w = np.abs(ra - rb) + 1e-3
    for _, tr, te in folds(t_in, last_close, years):
        ex = lgb.LGBMClassifier(**EX.PRM, n_jobs=1).fit(E[tr], y[tr], sample_weight=w[tr]); pick[te] = np.where(ex.predict_proba(L[te])[:, 1] > .5, 0, 3)
        r = np.where(ex.predict_proba(E[tr])[:, 1] > .5, ra[tr], rb[tr])
        sz = lgb.LGBMClassifier(**SZ.PRM, n_jobs=1).fit(E[tr], (r > 0).astype(int), sample_weight=np.abs(r) + 1e-3)
        size[te] = np.where(sz.predict_proba(L[te])[:, 1] > .5, SZ.UP, SZ.DOWN)
    return pick, size
