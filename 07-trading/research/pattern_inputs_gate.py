"""A495, trial 634: do the chart patterns of A494 help the ML gate judge lower-timeframe gold trades?
Rules: research/validation/pattern-inputs-gate-2026-12-18.md section 1 (pushed before results).
Usage (from 07-trading): python3 research/pattern_inputs_gate.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import all_tf_firms as A  # noqa: E402
import fourteen_patterns as F  # noqa: E402
import new_families as N  # noqa: E402

OUT = HERE.parent / "reports" / "pattern-inputs-gate-2026-12-18.json"
PAT_F = ["pat_with_candle", "pat_against_candle", "pat_with_chart", "pat_against_chart"]
CANDLE, LOOK = {"hammer", "engulf", "star"}, np.timedelta64(6, "h")


def pattern_times(b: pd.DataFrame) -> dict:
    """{(side, kind): sorted times at which a pattern's last bar closed}; side +1 buy shapes, -1 their mirrors."""
    o, h, l, c = (b[x].values.astype(float) for x in ("open", "high", "low", "close")); bt = b.index.values; out = {}
    for side, got in ((1, F.detect(o, h, l, c)), (-1, F.detect(-o, -l, -h, -c))):
        for kind in ("candle", "chart"):
            ks = [k for name, k, _, _ in got if (name in CANDLE) == (kind == "candle")]
            out[(side, kind)] = np.sort(bt[np.array(ks, dtype=int)] + np.timedelta64(1, "h")) if ks else np.array([], dtype=bt.dtype)
    return out


def pattern_inputs(pt: dict, t_in, side) -> pd.DataFrame:
    """Counts of pattern signals that closed in (entry - 6 h, entry], with and against the trade."""
    t = pd.DatetimeIndex(t_in).values.astype(pt[(1, "candle")].dtype) if len(pt[(1, "candle")]) else pd.DatetimeIndex(t_in).values
    cnt = lambda a: np.searchsorted(a, t, "right") - np.searchsorted(a, t - LOOK, "right")
    s = np.asarray(side) > 0; col = {}
    for kind in ("candle", "chart"):
        up, dn = cnt(pt[(1, kind)]), cnt(pt[(-1, kind)])
        col[f"pat_with_{kind}"] = np.where(s, up, dn).astype(float); col[f"pat_against_{kind}"] = np.where(s, dn, up).astype(float)
    return pd.DataFrame(col)[PAT_F]


def main(m1):
    import live_gates as L
    import ml_brain_v2 as V2
    import ml_meta as M
    m = L.load(m1); b = m.resample("1h").agg(N.AGG).dropna(); pt = pattern_times(b)
    t = pd.read_csv(A.V / "all-timeframes-brain-trades-2009-2026.csv", parse_dates=["t_in", "t_out"])
    t = t[t.strategy.isin(A.LOWER) & (t.t_in >= "2009-01-01")].sort_values("t_in").reset_index(drop=True)
    Fm = M.features(m, t, M.news_server()); X0 = Fm[M.FEATS_A].copy(); P = pattern_inputs(pt, t.t_in.values, Fm.side.values); X1 = pd.concat([X0, P], axis=1)
    for X in (X0, X1):
        for c in M.CATS:
            X[c] = X[c].astype("category")
    y = (t.r.values > 0).astype(int); ti, to = t.t_in.values, t.t_out.values; mem = t.strategy.values; M.MIN_TRAIN = 250; r = t.r.values
    p0, _ = V2.walk_forward(X0, y, ti, to, "ensemble"); p1, _ = V2.walk_forward(X1, y, ti, to, "ensemble")
    ok = ~np.isnan(p0) & ~np.isnan(p1); a0, a1 = V2.within(y[ok], p0[ok], mem[ok]), V2.within(y[ok], p1[ok], mem[ok]); print("auc", a0, a1, flush=True)
    ctrl = []
    for s in range(1, 6):                                              # controls: the same 4 inputs handed to the wrong trades
        Xs = pd.concat([X0, P.iloc[np.random.default_rng(s).permutation(len(P))].reset_index(drop=True)], axis=1)
        ps, _ = V2.walk_forward(Xs, y, ti, to, "ensemble"); k = ok & ~np.isnan(ps); ctrl.append(V2.within(y[k], ps[k], mem[k])); print("ctrl", ctrl[-1], flush=True)
    yr = pd.DatetimeIndex(ti).year.values

    def kept(p):
        k = np.zeros(len(y), bool)
        for Y in np.unique(yr[ok]):                                    # gate I1: base rate = member win rate in the training years
            for m_ in np.unique(mem):
                tr = (to < np.datetime64(f"{Y}-01-01")) & (mem == m_); te = ok & (yr == Y) & (mem == m_)
                if tr.any():
                    k[te] = p[te] >= y[tr].mean()
        return dict(n=int(k.sum()), total_r=round(float(r[k].sum()), 1), avg_r=round(float(r[k].mean()), 4) if k.any() else 0.0)
    k0, k1 = kept(p0), kept(p1); m1_pass = bool(a1 - a0 >= 0.02 and a1 > max(ctrl)); m2_pass = bool(k1["total_r"] > k0["total_r"] and k1["avg_r"] > k0["avg_r"])
    res = dict(trades_scored=int(ok.sum()), share_with_any_pattern=round(float((P[ok].sum(axis=1) > 0).mean()), 3), input_means={c: round(float(P[c][ok].mean()), 3) for c in PAT_F},
               all_r=dict(n=int(ok.sum()), total_r=round(float(r[ok].sum()), 1), avg_r=round(float(r[ok].mean()), 4)),
               auc_without=a0, auc_with=a1, gain=round(a1 - a0, 4), controls=ctrl, m1_pass=m1_pass, gate_23=k0, gate_27=k1, m2_pass=m2_pass,
               verdict="helps" if (m1_pass and m2_pass) else "no proven gain; not ported until Akhil decides")
    OUT.write_text(json.dumps(res, indent=1, default=float)); print(res); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
