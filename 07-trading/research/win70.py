"""A416: a 70% win-rate strategy for M15 and M5: Connors' RSI(2) pullback as published (R) and with the H4 trend and
Asia/London filters (R+).

Research and rules: research/validation/win70-lower-tf-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/win70.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import brain_v7 as B7  # noqa: E402
import live_gates as L  # noqa: E402
import new_families as N  # noqa: E402
import scalp_trend as S  # noqa: E402
import trend_session as T  # noqa: E402

OUT = HERE.parent / "reports" / "win70-lower-tf-2026-12-05.json"
TFS, WIN_BAR, MAX_BARS, K_STOP = ("15min", "5min"), 0.70, 48, 3.0


def rsi2(close: pd.Series) -> pd.Series:
    """Wilder's RSI with length 2."""
    d = close.diff(); up = d.clip(lower=0).ewm(alpha=0.5, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=0.5, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.where(dn > 0, np.nan)).fillna(np.inf).replace(np.inf, 1e12)


def _next_true(flag: np.ndarray) -> np.ndarray:
    out = np.full(len(flag), len(flag)); last = len(flag)
    for i in range(len(flag) - 1, -1, -1):
        out[i] = last
        if flag[i]:
            last = i
    return out


def signals(m, tf, times=None, state=None) -> pd.DataFrame:
    """R: side from the 200-bar average. R+ (times/state given): side from the H4 trend. Exit at the first close back beyond
    the 5-bar average, at the latest after MAX_BARS; protective stop K_STOP x ATR(14)."""
    b = m.resample(tf).agg(N.AGG).dropna(); c = b.close; step = pd.Timedelta(tf); r = rsi2(c).values; s5 = c.rolling(5).mean().values; s200 = c.rolling(200).mean().values; pc = c.shift(1)
    atr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1).rolling(14).mean().values; end = (b.index + step); cv = c.values
    if state is None:
        up = cv > s200; dn = cv < s200
    else:
        j = np.searchsorted(times, end.values, "right") - 1; st = np.where(j >= 0, state[np.maximum(j, 0)], 0); up = st == 1; dn = st == -1
    ok = ~np.isnan(s200) & ~np.isnan(atr) & ~np.isnan(r); endx = np.append(N._at(m, end), len(m)); parts = []
    for flag, side, exit_flag in ((ok & up & (r < 10), 1, cv > s5), (ok & dn & (r > 90), -1, cv < s5)):
        i = np.flatnonzero(flag); x = np.minimum(_next_true(exit_flag)[i], np.minimum(i + MAX_BARS, len(b)))
        parts.append(N._sig(endx[i], side, endx[np.minimum(x, len(b))], stop_dist=K_STOP * atr[i]))
    return pd.concat(parts).sort_values("ei").reset_index(drop=True)


def detail(t: pd.DataFrame) -> dict:
    w = t.r[t.r > 0]; l = t.r[t.r <= 0]
    return dict(avg_win_r=round(float(w.mean()), 3) if len(w) else None, avg_loss_r=round(float(l.mean()), 3) if len(l) else None, stopped_share=round(float((t.r <= -0.95).mean()), 3),
                median_minutes_held=round(float((t.t_out - t.t_in).dt.total_seconds().median() / 60), 0), breakeven_win=round(float(-l.mean() / (w.mean() - l.mean())), 3) if len(w) and len(l) else None)


def passes(s: dict) -> bool:
    return bool(s["win"] is not None and s["win"] >= WIN_BAR and N.passes(s))


def main(path):
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); weeks = (m.index[-1] - m.index[0]).days / 7; times, state = S.h4_state(m); res = dict(rules={}); lists = {}
    for tf in TFS:
        for name, sig in ((f"R {tf} (published rules)", signals(m, tf)), (f"R+ {tf} (H4 trend, Asia/London)", T.in_session(m, signals(m, tf, times, state)))):
            t = N.trades(m, closed, sig, N.SPREAD); s = N.stats(t, weeks); s["r_stress"] = N.stats(N.trades(m, closed, sig, N.STRESS), weeks)["r"]; s["r_zero_spread"] = N.stats(N.trades(m, closed, sig, 0.0), weeks)["r"]
            s.update(detail(t)); s["win_70"] = bool(s["win"] >= WIN_BAR); s["profitable"] = N.passes(s); s["pass"] = passes(s); res["rules"][name] = s; lists[name] = t; print(name, s, flush=True)
    ok = [n for n, s in res["rules"].items() if s["pass"]]; res["passers"] = ok
    if ok:
        best = max(ok, key=lambda n: res["rules"][n]["r"]); bench = pd.read_csv(B7.CSV, parse_dates=["t_in", "t_out"]); bench = bench[bench.strategy.isin(["12h buy", "Donchian H4"])].assign(side=lambda x: np.where(x.side == "buy", 1, -1))
        big = pd.concat([bench, B7.as_list(lists[best], best, 0.25)]).sort_values("t_in").reset_index(drop=True); be = B7.e8w(bench, 0.50); ve = B7.e8w(big, 0.50)
        res["more_money"] = dict(rule=best, benchmark=B7.wsummary(bench), enlarged=B7.wsummary(big), e8_benchmark=be, e8_enlarged=ve, met=B7.more_money(B7.wsummary(bench), B7.wsummary(big), be, ve)); print("more money", res["more_money"])
        lists[best].assign(r=lists[best].r.round(3)).to_csv(HERE / "validation" / "win70-trades-2009-2026.csv", index=False)
    print("passers", ok); OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
