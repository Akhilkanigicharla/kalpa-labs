"""A546 step 1: which free model predicts gold best? (23 Dec 2026, Akhil: "pick best gold prediction model ... setups ahead").

Rules fixed before the run (research/quant-brain-2026-12-23.md section 2):
- Data: OANDA XAU/USD 1-minute (same file as every gold test), resampled to 1-hour closes on UTC time.
- Clean test window: forecasts made from 1 Nov 2025 to the end of the data (11 Dec 2026). Every foundation model below
  was published before that (Kronos-small Sep 2025, TimesFM 2.5 Sep/Oct 2025, Chronos-2 Oct 2025, Chronos-Bolt 2024), so
  none can have seen these prices in training. A forecast is made every 4th hour from the last 512 closed hours.
- Horizons: 1, 4 and 24 hours ahead.
- Models: random walk (no change; the bar every model must beat on error), "same as the last 24 h" momentum, always-up,
  LightGBM (direction classifier + return regressor on 20 price inputs, refitted monthly on all hours before the month),
  a small LSTM (trained on 2015 to Oct 2025 hourly returns), Chronos-Bolt-small, Chronos-2, TimesFM 2.5 200M and
  Kronos-small (vendored MIT code, 5 samples). Moirai is left out: its weights are CC BY-NC 4.0 (non-commercial).
- Scores: direction hit rate with a 95% interval, mean absolute error as a share of the random walk's (below 1 = better),
  and a trading check: go with the forecast's sign for the horizon at double costs ($0.40 a round trip per ounce).
- Pass bar for "this model adds edge": the hit rate's 95% interval is above 50%, error below the random walk's, and
  the trading check is positive after costs at that horizon.
Usage (from 07-trading): python3 research/forecast_bench.py /tmp/oanda_m1.parquet [out_dir]
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
import time
import traceback
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
TEST_FROM = pd.Timestamp("2025-11-01")
CTX, EVERY, HORIZONS, COST = 512, 4, (1, 4, 24), 0.40


def hourly(path) -> pd.DataFrame:
    d = pd.read_parquet(path)
    t = pd.DatetimeIndex(pd.to_datetime(d["time_utc"], utc=True)).tz_localize(None)
    m = pd.DataFrame(dict(open=d.open.values, high=d.high.values, low=d.low.values, close=d.close.values), index=t)
    h = m.resample("1h", label="left", closed="left").agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                                                          close=("close", "last")).dropna()
    return h                                       # index = hour start; the bar is closed one hour later


def origins(h: pd.DataFrame) -> np.ndarray:
    k = np.arange(CTX, len(h) - max(HORIZONS))
    k = k[(h.index[k] >= TEST_FROM)]
    return k[::EVERY]


def features(h: pd.DataFrame) -> pd.DataFrame:
    """20 inputs known at the close of hour k (no lookahead: only closes <= k)."""
    c = h.close; lr = np.log(c).diff(); f = {}
    for n in (1, 2, 4, 8, 24, 48, 120):
        f[f"ret{n}"] = np.log(c / c.shift(n))
    for n in (24, 120):
        f[f"vol{n}"] = lr.rolling(n).std()
    tr = pd.concat([h.high - h.low, (h.high - c.shift()).abs(), (h.low - c.shift()).abs()], axis=1).max(axis=1); atr = tr.rolling(14).mean()
    for n in (20, 50, 200):
        f[f"ema{n}"] = (c - c.ewm(span=n, adjust=False).mean()) / atr
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    f["rsi14"] = 100 - 100 / (1 + up / dn.replace(0, np.nan))
    f["hi24"] = (c - h.high.rolling(24).max()) / atr; f["lo24"] = (c - h.low.rolling(24).min()) / atr
    f["range_atr"] = (h.high - h.low) / atr
    f["hour"] = h.index.hour + 1; f["dow"] = h.index.dayofweek
    return pd.DataFrame(f, index=h.index).replace([np.inf, -np.inf], np.nan)


def score(name, c, k, pred, hz) -> dict:
    """pred = forecast close at k+hz (array aligned with k); NaN = no forecast."""
    ok = ~np.isnan(pred); k, pred = k[ok], pred[ok]
    if not len(k):
        return dict(model=name, horizon_h=hz, n=0)
    now, fut = c[k], c[k + hz]; act = np.sign(fut - now); fc = np.sign(pred - now); nz = (act != 0) & (fc != 0)
    hit = (fc == act)[nz]; n = int(nz.sum()); p = float(hit.mean()) if n else np.nan; se = np.sqrt(p * (1 - p) / max(n, 1))
    mae = float(np.mean(np.abs(pred - fut))); mae_rw = float(np.mean(np.abs(now - fut)))
    pnl = fc[nz] * (fut - now)[nz] - COST
    return dict(model=name, horizon_h=hz, n=n, hit=round(p, 4), hit_lo95=round(p - 1.96 * se, 4), hit_hi95=round(p + 1.96 * se, 4),
                mae_vs_random_walk=round(mae / mae_rw, 4) if mae_rw > 0 else None, usd_per_oz_after_costs=round(float(pnl.mean()), 4),
                t_stat=round(float(pnl.mean() / (pnl.std(ddof=1) / np.sqrt(len(pnl)))), 2) if len(pnl) > 2 else None,
                passes=bool(n >= 200 and p - 1.96 * se > 0.5 and mae < mae_rw and pnl.mean() > 0))


# ---------------------------------------------------------------- models: each returns {hz: forecast close at k+hz}
def m_baselines(h, k):
    c = h.close.values
    mom = c[k] + np.sign(c[k] - c[k - 24]) * 1e-6
    return {"random walk (no change)": {hz: c[k].astype(float) for hz in HORIZONS},
            "momentum (same as last 24 h)": {hz: mom for hz in HORIZONS},
            "always up": {hz: c[k] + 1e-6 for hz in HORIZONS}}


def m_lightgbm(h, k):
    import lightgbm as lgb
    X = features(h); c = h.close.values; out = {}
    for hz in HORIZONS:
        y = np.log(np.r_[c[hz:], [np.nan] * hz] / c); pred = np.full(len(k), np.nan)
        months = pd.DatetimeIndex(h.index[k]).to_period("M")
        for mo in np.unique(months):
            te = np.flatnonzero(months == mo); start = mo.to_timestamp()
            tr_end = np.searchsorted(h.index.values, np.datetime64(start)) - hz      # target fully known before the month
            tr = np.arange(200, max(tr_end, 200)); tr = tr[~np.isnan(y[tr])]
            if len(tr) < 5000:
                continue
            md = lgb.LGBMRegressor(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=200, subsample=0.8, subsample_freq=1,
                                   colsample_bytree=0.8, random_state=0, deterministic=True, force_row_wise=True, verbose=-1)
            md.fit(X.values[tr], y[tr]); pred[te] = c[k[te]] * np.exp(md.predict(X.values[k[te]]))
        out[hz] = pred
    return {"LightGBM (monthly walk-forward)": out}


def m_lstm(h, k):
    import torch
    torch.manual_seed(0); np.random.seed(0)
    c = h.close.values.astype(np.float64); lr = np.diff(np.log(c), prepend=np.nan); W = 64; H = max(HORIZONS)
    end = int(np.searchsorted(h.index.values, np.datetime64(TEST_FROM))) - H
    idx = np.arange(max(W + 1, end - 60000), end); idx = idx[::3]
    sd = np.nanstd(lr[:end])
    def win(ix):
        return torch.tensor(np.stack([lr[i - W + 1:i + 1] for i in ix]) / sd, dtype=torch.float32).unsqueeze(-1)
    def tgt(ix):
        return torch.tensor(np.stack([[np.log(c[i + hz] / c[i]) / sd for hz in HORIZONS] for i in ix]), dtype=torch.float32)
    class Net(torch.nn.Module):
        def __init__(self):
            super().__init__(); self.l = torch.nn.LSTM(1, 32, batch_first=True); self.o = torch.nn.Linear(32, len(HORIZONS))
        def forward(self, x):
            return self.o(self.l(x)[0][:, -1])
    net = Net(); opt = torch.optim.Adam(net.parameters(), 1e-3); Xa, Ya = win(idx), tgt(idx)
    for ep in range(4):
        perm = torch.randperm(len(Xa))
        for s in range(0, len(perm), 512):
            b = perm[s:s + 512]; opt.zero_grad(); loss = torch.nn.functional.mse_loss(net(Xa[b]), Ya[b]); loss.backward(); opt.step()
        print("lstm epoch", ep, float(loss), flush=True)
    with torch.no_grad():
        p = net(win(k)).numpy() * sd
    return {"LSTM (small, trained to Oct 2025)": {hz: c[k] * np.exp(p[:, j]) for j, hz in enumerate(HORIZONS)}}


def _ctx(h, k):
    v = h.close.values.astype(np.float32)
    return [v[i - CTX + 1:i + 1] for i in k]


def m_chronos(h, k):
    import torch
    from chronos import BaseChronosPipeline
    out = {}
    for name, rid in (("Chronos-Bolt-small", "amazon/chronos-bolt-small"), ("Chronos-2", "amazon/chronos-2")):
        try:
            p = BaseChronosPipeline.from_pretrained(rid, device_map="cpu"); ctx = _ctx(h, k); med = []
            for s in range(0, len(ctx), 128):
                q, _ = p.predict_quantiles([torch.tensor(x) for x in ctx[s:s + 128]], prediction_length=max(HORIZONS), quantile_levels=[0.5])
                q = q if not isinstance(q, list) else torch.stack([x.squeeze(0) if x.dim() == 3 else x for x in q])
                med.append(q[..., 0].reshape(len(ctx[s:s + 128]), -1)[:, :max(HORIZONS)].numpy())
            med = np.concatenate(med); out[name] = {hz: med[:, hz - 1] for hz in HORIZONS}
        except Exception:
            out[name] = {"error": traceback.format_exc()[-600:]}
    return out


def m_timesfm(h, k):
    import timesfm
    mdl = timesfm.TimesFM_2p5_200M_torch.from_pretrained("google/timesfm-2.5-200m-pytorch")
    mdl.compile(timesfm.ForecastConfig(max_context=CTX, max_horizon=128, normalize_inputs=True, use_continuous_quantile_head=True,
                                       fix_quantile_crossing=True))
    ctx = _ctx(h, k); pts = []
    for s in range(0, len(ctx), 128):
        pt, _ = mdl.forecast(horizon=max(HORIZONS), inputs=ctx[s:s + 128]); pts.append(np.asarray(pt)[:, :max(HORIZONS)])
    pt = np.concatenate(pts)
    return {"TimesFM 2.5 200M": {hz: pt[:, hz - 1] for hz in HORIZONS}}


def m_kronos(h, k):
    import torch
    sys.path.insert(0, str(HERE.parent / "vendor" / "kronos"))
    from model import Kronos, KronosPredictor, KronosTokenizer  # vendored MIT code
    sys.path.insert(0, str(HERE.parent)); from src.kronos_paper import MODEL, TOKENIZER
    torch.manual_seed(0); np.random.seed(0)
    tok = KronosTokenizer.from_pretrained(TOKENIZER[0], revision=TOKENIZER[1]); mdl = Kronos.from_pretrained(MODEL[0], revision=MODEL[1])
    p = KronosPredictor(mdl, tok, device="cpu", max_context=512)
    kk = k[::2]; res = np.full((len(k), max(HORIZONS)), np.nan); t0 = time.time()
    for n, i in enumerate(kk):
        x = h.iloc[i - 400 + 1:i + 1].copy(); x["volume"] = 1.0; x["amount"] = x.close
        ts = pd.Series(x.index); nxt = pd.Series(pd.date_range(x.index[-1] + pd.Timedelta("1h"), periods=max(HORIZONS), freq="1h"))
        o = p.predict(x.reset_index(drop=True), ts, nxt, pred_len=max(HORIZONS), T=1.0, top_p=0.9, sample_count=5, verbose=False)
        res[np.searchsorted(k, i)] = o["close"].values[:max(HORIZONS)]
        if n % 100 == 0:
            print("kronos", n, len(kk), round(time.time() - t0), flush=True)
    return {"Kronos-small (every 8th hour)": {hz: res[:, hz - 1] for hz in HORIZONS}}


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    h = hourly(path); k = origins(h); c = h.close.values
    print("DATA", h.index.min(), h.index.max(), "hours", len(h), "origins", len(k), flush=True)
    res = dict(test_from=str(TEST_FROM.date()), data_to=str(h.index.max()), origins=int(len(k)), every_h=EVERY, context_h=CTX,
               cost_round_trip_usd_oz=COST, scores=[], errors={})
    for fn in (m_baselines, m_lightgbm, m_lstm, m_chronos, m_timesfm, m_kronos):
        t0 = time.time()
        try:
            preds = fn(h, k)
        except Exception:
            res["errors"][fn.__name__] = traceback.format_exc()[-800:]; print("ERROR", fn.__name__, res["errors"][fn.__name__], flush=True); continue
        for name, ph in preds.items():
            if "error" in ph:
                res["errors"][name] = ph["error"]; print("ERROR", name, ph["error"], flush=True); continue
            for hz in HORIZONS:
                s = score(name, c, k, np.asarray(ph[hz], float), hz); res["scores"].append(s); print("SCORE", json.dumps(s), flush=True)
        print("TIME", fn.__name__, round(time.time() - t0), flush=True)
    sc = [s for s in res["scores"] if s.get("n") and not s["model"].startswith(("random walk", "always up"))]
    best = max(sc, key=lambda s: (s["passes"], s["hit_lo95"])) if sc else None
    res["best"] = best; res["any_passes"] = any(s["passes"] for s in sc)
    print("BEST", json.dumps(best), "ANY_PASSES", res["any_passes"], flush=True)
    (out / "forecast-bench-2026-12-23.json").write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
