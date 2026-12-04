"""A368: noise-area momentum combined with the bot (as a filter, and as an extra strategy at 5/15/30/60-min checks,
with and without the H4 EMA9 trend filter).

Pass rules: research/validation/noise-combo-test-2026-12-04.md section 0 (written before results).
Usage (from 07-trading): python3 research/noise_combo.py /path/xauusd_M1.parquet /tmp/wa21_1x.pkl
Research only, not investment advice."""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import quant_intraday as Q  # noqa: E402
import scalp14 as S  # noqa: E402
from winner_anatomy import srv_to_utc, dsr  # noqa: E402

SPLIT = Q.SPLIT
N_TRIALS = 95


# ----------------------------------------------------------------- 24-hour noise state for the filters
def state_lookup(m1: pd.DataFrame):
    ny = m1.index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    day = (ny + pd.Timedelta("6h")).normalize()
    minute = ((ny - (day - pd.Timedelta("6h"))) / pd.Timedelta("1min")).astype(int)
    df = pd.DataFrame(dict(p=m1.close.values, d=day, m=minute))
    df = df[df.m < 1380]
    mat = df.pivot_table(index="d", columns="m", values="p", aggfunc="last").reindex(columns=range(1380)).ffill(axis=1)
    mat = mat[mat[0].notna()]
    P = mat.values
    move = np.abs(P / P[:, [0]] - 1)
    prev = np.r_[np.nan, P[:-1, 1379]]
    st = np.zeros_like(P, dtype=np.int8)
    for d in range(15, len(P)):
        if not np.isfinite(prev[d]):
            continue
        sig = np.nanmean(move[d - 14:d], axis=0)
        up = max(P[d, 0], prev[d]) * (1 + sig); lo = min(P[d, 0], prev[d]) * (1 - sig)
        st[d] = np.where(P[d] > up, 1, np.where(P[d] < lo, -1, 0))
        st[d, :15] = 0
    return mat.index, st


def state_at(days, st, utc_times):
    ny = pd.DatetimeIndex(utc_times).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    d = (ny + pd.Timedelta("6h")).normalize()
    m = ((ny - (d - pd.Timedelta("6h"))) / pd.Timedelta("1min")).astype(int) - 1     # last closed minute
    di = days.get_indexer(d)
    ok = (di >= 0) & (m >= 0) & (m < 1380)
    out = np.zeros(len(ny), np.int8)
    out[ok] = st[di[ok], m[ok]]
    return out


# ----------------------------------------------------------------- sleeves
def sleeve(mat, step: int, trend=None, cost=Q.COST):
    """A367 Q1 with checks every `step` minutes; trend (per day x minute, +1/-1/0) limits the side."""
    P = mat.values; days = mat.index
    move = np.abs(P / P[:, [0]] - 1)
    prev_close = np.r_[np.nan, P[:-1, 310]]
    checks = list(range(step, 301, step))
    rows = []
    for d in range(15, len(days)):
        sig = move[d - 14:d].mean(axis=0)
        o, pc = P[d, 0], prev_close[d]
        if not np.isfinite(pc):
            continue
        up = max(o, pc) * (1 + sig); lo = min(o, pc) * (1 - sig)
        pos, entry, pnl, ntr = 0, 0.0, 0.0, 0
        for m in checks:
            px = P[d, m]
            want = pos
            if pos == 0:
                want = 1 if px > up[m] else -1 if px < lo[m] else 0
            elif pos > 0 and px < up[m]:
                want = -1 if px < lo[m] else 0
            elif pos < 0 and px > lo[m]:
                want = 1 if px > up[m] else 0
            if trend is not None and want != 0 and want != trend[d, m]:
                want = 0 if pos == 0 or want != pos else want
            if want != pos:
                if pos != 0:
                    pnl += pos * (px - entry); ntr += 1
                if want != 0:
                    entry = px
                pos = want
        if pos != 0:
            pnl += pos * (P[d, 310] - entry); ntr += 1
        if ntr:
            rows.append(dict(t=days[d], gross=pnl, n=ntr))
    t = pd.DataFrame(rows)
    t["pnl"] = t.gross - cost * t.n; t["pnl2"] = t.gross - 2 * cost * t.n
    return t


def h4_trend(m1, mat):
    h4 = m1.resample("4h").agg(S.AGG).dropna()
    flag = np.sign(h4.close - h4.close.ewm(span=9, adjust=False).mean())
    flag.index = flag.index + pd.Timedelta("4h")                       # known when the bar closes
    when_ny = [d + pd.Timedelta(minutes=500 + m) for d in mat.index for m in range(311)]
    utc = pd.DatetimeIndex(when_ny).tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").tz_convert("UTC").tz_localize(None)
    v = flag.reindex(utc, method="ffill").fillna(0).values.reshape(len(mat), 311)
    return v.astype(int)


# ----------------------------------------------------------------- filters on bot trades
def bot_metrics(b, wcol="w"):
    x = b.sort_values("t_out_u")
    rr = x.r * x[wcol]
    eq = rr.cumsum().values
    dd = float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min())
    daily = rr.groupby(pd.DatetimeIndex(x.t_out_u).normalize()).sum()
    alld = pd.bdate_range(daily.index.min(), daily.index.max())
    daily = daily.reindex(alld, fill_value=0.0)
    h = lambda s: (s[s.index < SPLIT], s[s.index >= SPLIT])  # noqa: E731
    a, bb = h(daily)
    ta = float(rr[x.t_out_u < SPLIT].sum()); tb = float(rr[x.t_out_u >= SPLIT].sum())
    return dict(trades=int((x[wcol] > 0).sum()), total_r=round(float(rr.sum()), 1), total_r_2009_2017=round(ta, 1),
                total_r_2018_2026=round(tb, 1), worst_drop_r=round(dd, 1), sharpe=round(Q.sharpe(daily), 2),
                sharpe_2009_2017=round(Q.sharpe(a), 2), sharpe_2018_2026=round(Q.sharpe(bb), 2))


def main(path, pkl):
    m1 = S.load_m1(path)
    b = pickle.loads(Path(pkl).read_bytes()); b = b[0] if isinstance(b, tuple) else b
    b = b.assign(t_in_u=srv_to_utc(b.t_in), t_out_u=srv_to_utc(b.t_out))
    b = b[(b.t_in_u >= m1.index[0] + pd.Timedelta("20D")) & (b.t_out_u <= m1.index[-1])].reset_index(drop=True)
    days, st = state_lookup(m1)
    b["state"] = state_at(days, st, b.t_in_u)
    res = {"bot": bot_metrics(b)}
    agree = (b.state != 0) & (b.state == b.side); oppose = (b.state != 0) & (b.state != b.side)
    res["state_mix"] = dict(agree=int(agree.sum()), oppose=int(oppose.sum()), inside=int((b.state == 0).sum()),
                            avg_r_agree=round(float(b.r[agree].mean()), 4), avg_r_oppose=round(float(b.r[oppose].mean()), 4),
                            avg_r_inside=round(float(b.r[b.state == 0].mean()), 4))
    print("bot", res["bot"], "\nstate", res["state_mix"], flush=True)
    b["w_a"] = np.where(oppose, 0.0, b.w); b["w_b"] = np.where(agree, b.w * 1.5, b.w)
    r_a, r_b, base = bot_metrics(b, "w_a"), bot_metrics(b, "w_b"), res["bot"]
    r_a["pass"] = bool(r_a["sharpe_2009_2017"] > base["sharpe_2009_2017"] and r_a["sharpe_2018_2026"] > base["sharpe_2018_2026"]
                       and r_a["total_r"] >= 0.95 * base["total_r"])
    r_b["pass"] = bool(r_b["total_r_2009_2017"] > base["total_r_2009_2017"] and r_b["total_r_2018_2026"] > base["total_r_2018_2026"]
                       and r_b["worst_drop_r"] >= 1.10 * base["worst_drop_r"])
    res["N1a skip opposite"], res["N1b x1.5 when agree"] = r_a, r_b
    print("N1a", r_a, "\nN1b", r_b, flush=True)

    mat = Q.session_matrix(Q.ny_minutes(m1))
    tr = h4_trend(m1, mat)
    bot_daily = (b.r * b.w * 30.0).groupby(pd.DatetimeIndex(b.t_out_u).normalize()).sum()
    all_days = pd.bdate_range(m1.index[0].normalize(), m1.index[-1].normalize())
    sleeves = {"N2-5": (5, None), "N2-15": (15, None), "Q1-30 (A367 reference)": (30, None), "N2-60": (60, None),
               "N3-30 H4 trend": (30, tr), "N3-15 H4 trend": (15, tr)}
    dailies = {}
    for k, (step, trend) in sleeves.items():
        t = sleeve(mat, step, trend)
        r, d = Q.evaluate(t, all_days, bot_daily)
        t20 = sleeve(mat, step, trend, cost=0.20)
        r["info_at_0.20_cost"] = dict(usd_per_trade=round(float(t20.pnl.sum() / t20.n.sum()), 3),
                                      sharpe=round(Q.sharpe(Q.daily_from_trades(t20).reindex(all_days, fill_value=0.0)), 2))
        res[k], dailies[k] = r, d
    srs = [d.mean() / d.std() for d in dailies.values() if d.std() > 0]
    var_sr = float(np.var(srs))
    for k, d in dailies.items():
        o = res[k]; o["deflated_sharpe_prob"] = dsr(d.values, N_TRIALS, var_sr)["dsr"]
        o["pass"] = bool(o["trades"] >= 300 and o["sharpe_2009_2017"] >= 0.8 and o["sharpe_2018_2026"] >= 0.8
                         and o["sharpe_2x_cost"] > 0 and o["deflated_sharpe_prob"] >= 0.95 and o["mix_sharpe"] > o["bot_sharpe"])
        print(k, o, flush=True)
    (HERE.parent / "reports" / "noise-combo-2026-12-04.json").write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
