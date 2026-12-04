"""A367: quantitative intraday strategies for gold from published research (noise-area momentum, intraday
momentum, walk-forward time-of-day seasonality, news drift, Asian mean reversion, ensemble).

Pass rules: research/validation/quant-intraday-test-2026-12-04.md section 0 (written before results).
Usage (from 07-trading): python3 research/quant_intraday.py /path/xauusd_M1.parquet /tmp/wa21_1x.pkl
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
import scalp14 as S  # noqa: E402

COST = 0.40
SPLIT = pd.Timestamp("2018-01-01")
N_TRIALS = 88


def ny_minutes(m1):
    ny = m1.index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    return pd.Series(m1.close.values, index=ny)


def session_matrix(px_ny: pd.Series):
    """Rows = NY dates, columns = minutes 08:20..13:30 NY (ffilled inside the session)."""
    s = px_ny.between_time("08:20", "13:30")
    df = pd.DataFrame({"p": s.values, "d": s.index.normalize(), "m": (s.index.hour * 60 + s.index.minute) - 500})
    mat = df.pivot_table(index="d", columns="m", values="p", aggfunc="last").reindex(columns=range(0, 311))
    mat = mat.ffill(axis=1)
    mat = mat[mat[0].notna() & mat[310].notna() & (mat.index.dayofweek < 5)]
    return mat


def daily_from_trades(tr: pd.DataFrame, col="pnl"):
    return tr.groupby(pd.DatetimeIndex(tr.t).normalize())[col].sum()


# ----------------------------------------------------------------- Q1 noise area
def q1(mat):
    P = mat.values; days = mat.index; n = len(days)
    move = np.abs(P / P[:, [0]] - 1)
    prev_close = np.r_[np.nan, P[:-1, 310]]
    checks = list(range(30, 301, 30))                       # 08:50 .. 13:20
    rows = []
    for d in range(15, n):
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
    t["pnl"] = t.gross - COST * t.n; t["pnl2"] = t.gross - 2 * COST * t.n
    return t


# ----------------------------------------------------------------- Q2 intraday momentum
def q2(mat):
    P = mat.values
    prev_close = np.r_[np.nan, P[:-1, 310]]
    r1 = P[:, 30] / prev_close - 1
    side = np.sign(r1)
    gross = side * (P[:, 310] - P[:, 280])
    t = pd.DataFrame(dict(t=mat.index, gross=gross, n=(side != 0).astype(int)))
    t = t[np.isfinite(t.gross) & (t.n > 0)]
    t["pnl"] = t.gross - COST; t["pnl2"] = t.gross - 2 * COST
    return t


# ----------------------------------------------------------------- Q3 time-of-day seasonality
def q3(m1):
    h = m1.close.resample("1h").last().dropna()
    r = h.diff().dropna()                                   # $ move in hour ending at index (label = hour start of next)
    r.index = r.index - pd.Timedelta("1h")                  # label = hour start
    df = pd.DataFrame(dict(r=r, y=r.index.year, hr=r.index.hour))
    rows = []
    for Y in range(2014, df.y.max() + 1):
        past = df[(df.y >= Y - 5) & (df.y < Y)]
        st = past.groupby("hr").r.agg(["mean", "std", "count"])
        tstat = st["mean"] / (st["std"] / np.sqrt(st["count"]))
        sel = {int(hh): int(np.sign(st.loc[hh, "mean"])) for hh in st.index if abs(tstat[hh]) > 2}
        cur = df[df.y == Y]
        prev_side, prev_t = 0, None
        for ts, row in cur.iterrows():
            s_ = sel.get(int(row.hr), 0)
            if s_ == 0:
                prev_side = 0; continue
            new = not (prev_side == s_ and prev_t is not None and ts - prev_t == pd.Timedelta("1h"))
            rows.append(dict(t=ts, gross=s_ * row.r, n=1 if new else 0, hours=str(sorted(sel.items()))))
            prev_side, prev_t = s_, ts
    t = pd.DataFrame(rows)
    t["pnl"] = t.gross - COST * t.n; t["pnl2"] = t.gross - 2 * COST * t.n
    return t


# ----------------------------------------------------------------- Q4 news drift
def q4(m1):
    ev = pd.to_datetime(pd.read_csv("/tmp/hfdata/data/events/high_impact_events.csv").event_utc, utc=True).dt.tz_localize(None)
    c = m1.close
    rows = []
    for e in ev:
        if e < c.index[0] or e > c.index[-1]:
            continue
        a = c.asof(e - pd.Timedelta("1min")); b = c.asof(e + pd.Timedelta("15min")); x = c.asof(e + pd.Timedelta("75min"))
        if not (np.isfinite(a) and np.isfinite(b) and np.isfinite(x)) or b == a:
            continue
        s_ = np.sign(b - a)
        rows.append(dict(t=e, gross=s_ * (x - b), n=1))
    t = pd.DataFrame(rows)
    t["pnl"] = t.gross - COST; t["pnl2"] = t.gross - 2 * COST
    return t


# ----------------------------------------------------------------- Q5 Asian mean reversion
def q5(m1):
    m5 = m1.close.resample("5min").last().dropna()
    ny = m5.index.tz_localize("UTC").tz_convert("America/New_York")
    nym = ny.hour * 60 + ny.minute
    asian = (nym >= 19 * 60) | (nym < 2 * 60)
    mu = m5.rolling(48).mean(); sd = m5.rolling(48).std()
    z = ((m5 - mu) / sd).values
    ret = m5.diff()
    v1 = ret.rolling(288 * 5).var(); v12 = ret.rolling(12).sum().rolling(288 * 5).var()
    vr = (v12 / (12 * v1)).values
    C = m5.values; idx = m5.index
    rows = []; i = 300; n = len(C)
    while i < n - 13:
        if asian[i] and np.isfinite(z[i]) and abs(z[i]) > 2.5 and vr[i] < 1:
            side = -int(np.sign(z[i])); entry = C[i]
            j = i + 1
            while j < min(i + 13, n):
                if (side > 0 and z[j] >= 0) or (side < 0 and z[j] <= 0) or abs(z[j]) > 4:
                    break
                j += 1
            j = min(j, n - 1)
            rows.append(dict(t=idx[i], gross=side * (C[j] - entry), n=1))
            i = j + 1
            continue
        i += 1
    t = pd.DataFrame(rows)
    t["pnl"] = t.gross - COST; t["pnl2"] = t.gross - 2 * COST
    return t


# ----------------------------------------------------------------- evaluation
def sharpe(d):
    d = pd.Series(d).dropna()
    return float(d.mean() / d.std() * np.sqrt(252)) if d.std() > 0 else 0.0


def evaluate(t, all_days, bot_daily):
    d = daily_from_trades(t).reindex(all_days, fill_value=0.0)
    d2 = daily_from_trades(t, "pnl2").reindex(all_days, fill_value=0.0)
    a, b = d[d.index < SPLIT], d[d.index >= SPLIT]
    res = dict(trades=int(t.n.sum()), days_traded=int((daily_from_trades(t) != 0).sum()),
               avg_usd_per_oz_trade=round(float(t.pnl.sum() / max(1, t.n.sum())), 3),
               gross_usd_per_oz_trade=round(float(t.gross.sum() / max(1, t.n.sum())), 3),
               total_usd_per_oz=round(float(t.pnl.sum()), 1), win_pct_days=round(float((d[d != 0] > 0).mean() * 100), 1),
               sharpe=round(sharpe(d), 2), sharpe_2009_2017=round(sharpe(a), 2), sharpe_2018_2026=round(sharpe(b), 2),
               sharpe_2x_cost=round(sharpe(d2), 2), years_positive=f"{int((d.groupby(d.index.year).sum() > 0).sum())}/{d.index.year.nunique()}")
    j = pd.concat([bot_daily, d], axis=1, keys=["bot", "s"]).fillna(0.0)
    j = j[(j.index >= d.index[0]) & (j.index <= d.index[-1])]
    k = j.bot.std() / j.s.std() if j.s.std() > 0 else 0
    res["bot_sharpe"] = round(sharpe(j.bot), 2); res["mix_sharpe"] = round(sharpe(0.5 * j.bot + 0.5 * k * j.s), 2)
    res["corr_with_bot"] = round(float(j.bot.corr(j.s)), 3)
    return res, d


def main(path, pkl):
    m1 = S.load_m1(path)
    px_ny = ny_minutes(m1)
    mat = session_matrix(px_ny)
    from winner_anatomy import srv_to_utc, dsr
    b = pickle.loads(Path(pkl).read_bytes()); b = b[0] if isinstance(b, tuple) else b
    bot_daily = (b.r * b.w * 30.0).groupby(pd.DatetimeIndex(srv_to_utc(b.t_out)).normalize()).sum()   # $ at 0.30% of $10K
    all_days = pd.bdate_range(m1.index[0].normalize(), m1.index[-1].normalize())
    out, dailies = {}, {}
    for name, fn in (("Q1 noise-area momentum", lambda: q1(mat)), ("Q2 intraday momentum", lambda: q2(mat)),
                     ("Q3 time-of-day seasonality", lambda: q3(m1)), ("Q4 news drift", lambda: q4(m1)),
                     ("Q5 Asian mean reversion", lambda: q5(m1))):
        t = fn()
        res, d = evaluate(t, all_days, bot_daily)
        out[name], dailies[name] = res, d
        print(name, res, flush=True)
    D = pd.DataFrame(dailies)
    vol = D.rolling(60).std().shift(1)
    ens = (D / vol.replace(0, np.nan)).mean(axis=1).fillna(0.0)
    a, bb = ens[ens.index < SPLIT], ens[ens.index >= SPLIT]
    j = pd.concat([bot_daily, ens], axis=1, keys=["bot", "s"]).fillna(0.0)
    j = j[(j.index >= ens.index[0]) & (j.index <= ens.index[-1])]
    k = j.bot.std() / j.s.std()
    out["Q6 ensemble"] = dict(days_with_position=int((ens != 0).sum()), sharpe=round(sharpe(ens), 2),
                              sharpe_2009_2017=round(sharpe(a), 2), sharpe_2018_2026=round(sharpe(bb), 2),
                              bot_sharpe=round(sharpe(j.bot), 2), mix_sharpe=round(sharpe(0.5 * j.bot + 0.5 * k * j.s), 2))
    dailies["Q6 ensemble"] = ens
    srs = [dailies[k].mean() / dailies[k].std() for k in dailies if dailies[k].std() > 0]
    var_sr = float(np.var(srs))
    for k_, d in dailies.items():
        dd = dsr(d.values, N_TRIALS, var_sr)
        out[k_]["deflated_sharpe_prob"] = dd["dsr"]
        o = out[k_]
        enough = o.get("trades", o.get("days_with_position", 0)) >= 300
        o["pass"] = bool(enough and o["sharpe_2009_2017"] >= 0.8 and o["sharpe_2018_2026"] >= 0.8
                         and o.get("sharpe_2x_cost", o["sharpe"]) > 0 and dd["dsr"] >= 0.95 and o["mix_sharpe"] > o["bot_sharpe"])
    print("Q6 ensemble", out["Q6 ensemble"], flush=True)
    for k_ in out:
        print(k_, "DSR", out[k_]["deflated_sharpe_prob"], "PASS", out[k_]["pass"])
    (HERE.parent / "reports" / "quant-intraday-2026-12-04.json").write_text(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
