"""A407: a public pretrained forecasting model (amazon/chronos-bolt-small, Apache-2.0) as the quant brain, zero-shot,
against the v3 benchmark: forecast accuracy, a trading rule per timeframe, a filter on the benchmark trades.

Rules: research/validation/ml-brain-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/ml_brain.py /tmp/gold_m1_stitched_srv.parquet [cache folder]
Needs: pip install torch chronos-forecasting (not in requirements.txt: research run only, results are committed).
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import brain_v3 as V  # noqa: E402
import live_gates as L  # noqa: E402
import new_families as N  # noqa: E402

OUT = HERE.parent / "reports" / "ml-brain-2026-12-05.json"
MODEL, CONTEXT, HORIZON, TOP = "amazon/chronos-bolt-small", 256, 6, 0.80
TFS = {"4h": 1, "1h": 2, "15min": 8}                       # timeframe: forecast every n-th bar
EDGE = 0.03


def forecast(close: np.ndarray, every: int, cache: Path):
    """(k, median, low, high): the model's 6-bar-ahead quantiles made at bar k from closes k-255..k."""
    if cache.exists():
        z = np.load(cache); return z["k"], z["med"], z["lo"], z["hi"]
    import torch
    from chronos import BaseChronosPipeline
    pipe = BaseChronosPipeline.from_pretrained(MODEL, device_map="cpu"); w = np.lib.stride_tricks.sliding_window_view(close.astype(np.float32), CONTEXT)
    k = np.arange(CONTEXT - 1, len(close), every); out = []
    for a in range(0, len(k), 512):
        q, _ = pipe.predict_quantiles(torch.from_numpy(np.ascontiguousarray(w[k[a:a + 512] - CONTEXT + 1])), prediction_length=HORIZON, quantile_levels=[0.1, 0.5, 0.9])
        out.append(q[:, HORIZON - 1, :].numpy())
    q = np.concatenate(out); np.savez(cache, k=k, med=q[:, 1], lo=q[:, 0], hi=q[:, 2])
    return k, q[:, 1], q[:, 0], q[:, 2]


def accuracy(c, k, med, when) -> dict:
    """Direction hit rate 6 bars ahead for the model, 'always up' and 'same as the last 6 bars'; by period."""
    ok = (k + HORIZON < len(c)) & (k - HORIZON >= 0); k, med, when = k[ok], med[ok], when[ok]
    act = np.sign(c[k + HORIZON] - c[k]); mdl = np.sign(med - c[k]); mom = np.sign(c[k] - c[k - HORIZON]); nz = act != 0
    def part(mask):
        mk = mask & nz; f = lambda x: round(float(x[mk].mean()), 4) if mk.any() else None
        return dict(n=int(mk.sum()), model=f(mdl == act), always_up=f(act > 0), last_6_bars=f(mom == act))
    return dict(all=part(np.ones(len(k), bool)), first_half=part(when < np.datetime64(N.SPLIT)), second_half=part(when >= np.datetime64(N.SPLIT)), last_two_years=part(when >= np.datetime64(N.RECENT)))


def rule(m, b, k, med, lo, hi, tf) -> pd.DataFrame:
    """Signals: strength above the 80th percentile of all earlier forecasts; stop 2 x ATR(20); out after 6 bars."""
    c = b.close.values; pc = b.close.shift(1); atr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1).rolling(20).mean().values
    width = np.maximum(hi - lo, 1e-9); s = np.abs(med - c[k]) / width; thr = pd.Series(s).expanding(min_periods=500).quantile(TOP).shift(1).values
    side = np.sign(med - c[k]).astype(int); go = (s > thr) & (side != 0) & ~np.isnan(atr[k]); step = pd.Timedelta(tf); end = b.index[k[go]] + step
    return N._sig(N._at(m, end), side[go], N._at(m, end + HORIZON * step), stop_dist=2.0 * atr[k[go]])


def filter_test(u: pd.DataFrame, end, c, k, med) -> dict:
    """Benchmark trades kept when the last H4 forecast before entry points the trade's way; baseline = last-6-bars direction."""
    j = np.searchsorted(end[k], u.t_in.values, "right") - 1; has = j >= 0; jj = np.maximum(j, 0)
    mdl = has & (np.sign(med[jj] - c[k[jj]]) == u.side.values); mom = has & (np.sign(c[k[jj]] - c[np.maximum(k[jj] - HORIZON, 0)]) == u.side.values)
    r = u.r.values; t = u.t_in.values; mid = np.sort(t[has])[has.sum() // 2]; f = lambda mk: round(float(r[mk].mean()), 3) if mk.any() else None
    h1 = has & (t < mid); h2 = has & (t >= mid); rec = has & (t >= np.datetime64(N.RECENT))
    d = dict(trades=int(has.sum()), kept=int(mdl.sum()), all_r=f(has), kept_r=f(mdl), skipped_r=f(has & ~mdl), baseline_kept=int(mom.sum()), baseline_kept_r=f(mom),
             h1=dict(all=f(h1), kept=f(h1 & mdl)), h2=dict(all=f(h2), kept=f(h2 & mdl)), last_two_years=dict(all=f(rec), kept=f(rec & mdl)))
    d["skill"] = bool(d["h1"]["kept"] - d["h1"]["all"] >= EDGE and d["h2"]["kept"] - d["h2"]["all"] >= EDGE)
    return d, mdl


def main(path, folder="/tmp"):
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); weeks = (m.index[-1] - m.index[0]).days / 7; res = dict(model=MODEL, accuracy={}, rules={})
    keep = {}
    for tf, every in TFS.items():
        b = m.resample(tf).agg(N.AGG).dropna(); c = b.close.values; k, med, lo, hi = forecast(c, every, Path(folder) / f"chronos-bolt-small-{tf}.npz")
        end = (b.index + pd.Timedelta(tf)).values; res["accuracy"][tf] = accuracy(c, k, med, end[k]); print(tf, "accuracy", res["accuracy"][tf], flush=True)
        sig = rule(m, b, k, med, lo, hi, tf); t = N.trades(m, closed, sig, N.SPREAD); s = N.stats(t, weeks); s["r_stress"] = N.stats(N.trades(m, closed, sig, N.STRESS), weeks)["r"]
        s["pass"] = N.passes(s); res["rules"][tf] = s; print(tf, "rule", s, flush=True)
        if tf == "4h":
            keep = dict(end=end, c=c, k=k, med=med)
    u = V.universe(m, closed); res["filter"], mdl = filter_test(u, keep["end"], keep["c"], keep["k"], keep["med"]); print("filter", res["filter"], flush=True)
    res["anything_passed"] = bool(res["filter"]["skill"] or any(s["pass"] for s in res["rules"].values()))
    if res["filter"]["skill"]:
        res["e8_filtered_0.50%"] = V.e8(u[mdl], 0.50); res["filtered_universe"] = V.summary(u[mdl]); print("e8 filtered", res["e8_filtered_0.50%"])
    OUT.write_text(json.dumps(res, indent=1)); print("anything passed:", res["anything_passed"])
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
