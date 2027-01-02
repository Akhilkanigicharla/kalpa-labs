"""A658 part 3: grounds no test here has used: June 2004 to December 2008, and the same later years on another price source (the public MetaTrader file "XAUUSD 2004 to 2025"). Plan: high-win-why-2027-01-02.md.
Usage: high_win_grounds.py clock XAU_1m_data.jsonl M1_VOL.parquet OUT.parquet | back FX_DIR M1_VOL.parquet OUTSIDE.csv MACRO.csv MT.parquet OUT_DIR | other PREDICTIONS_DIR (the same files) OUT_DIR.
Its clock (run 53149894653): one hour behind ours until early 2011 (Friday releases at 14:30 in 2004 and 2008), ours from July 2011 on; 5-minute moves then agree 0.94 to 0.998. Simulated, research only: no server, no orders, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE / "validation")]
import all_asks as A  # noqa: E402
import fb_run as B  # noqa: E402
import high_win as H  # noqa: E402
import high_win_more as M5  # noqa: E402
import high_win_papers as P  # noqa: E402
import high_win_why as Y  # noqa: E402
import ten_a_day as T  # noqa: E402

say, OURS = A.say, B.prices; ns = Y.ns


def load(path):
    L = []
    with open(path, encoding="utf-8") as f:
        first = f.readline(); say("FIRST LINE", first[:300]); L.append(json.loads(first)); L += [json.loads(x) for x in f if x.strip()]
    d = pd.DataFrame(L)
    if len(d.columns) == 1: c = d.columns[0]; d = d[c].str.split(";", expand=True); d.columns = [x.strip() for x in c.split(";")]
    d.columns = [str(c).strip().lower() for c in d.columns]; k = [c for c in d if "date" in c or "time" in c][0]; t = pd.to_datetime(d[k].astype(str).str.replace(".", "-", regex=False)); m = pd.DataFrame({c: pd.to_numeric(d[c], errors="coerce").values for c in ("open", "high", "low", "close", "volume")}, index=pd.DatetimeIndex(t)).rename(columns=dict(volume="vol")).dropna(); return m[~m.index.duplicated()].sort_index()


def clock(path, price, out):
    """Which clock is it? The hour gold rests, and the shift that fits our own prices best, month by month."""
    m = load(path); say("ROWS", [len(m), str(m.index[0]), str(m.index[-1])]); say("MINUTES A YEAR", {int(y): int(v) for y, v in m.groupby(m.index.year).size().items()}); m.to_parquet(out); o = B.prices(price)
    for y in range(2004, 2026):
        for nm, mo in (("January", 1), ("July", 7)):
            z = m[(m.index.year == y) & (m.index.month == mo)]
            if len(z) < 2000: continue
            h = z.groupby(z.index.hour).size().reindex(range(24), fill_value=0); w = o[(o.index >= z.index[0] - pd.Timedelta("1D")) & (o.index <= z.index[-1] + pd.Timedelta("1D"))]; best = None
            if len(w) > 5000:
                a = np.log(w.close).groupby(w.index.floor("5min")).last().diff(); b = np.log(z.close).groupby(z.index.floor("5min")).last().diff(); c = {s: float(b.corr(a.set_axis(a.index - pd.Timedelta(minutes=s)))) for s in range(-180, 481, 30)}; s = max(c, key=c.get); gap = (z.close - w.close.set_axis(w.index - pd.Timedelta(minutes=s)).reindex(z.index)).dropna(); best = [s, round(c[s], 3), round(float(gap.median()), 3), round(float(gap.abs().quantile(.95)), 3)]
            r = np.log(z.close).diff().abs(); fri = z.index.weekday == 4; q = r[fri].groupby([z.index[fri].hour, z.index[fri].minute]).mean().sort_values(ascending=False).index[:4].tolist(); say(f"CLOCK | {y} {nm} | quietest hours, minutes to add for server time with correlation, middle price gap, 95% of gaps | wildest Friday minutes", [h.sort_values().index[:3].tolist(), best, q])


def second(path, a, b):
    """The other source on our clock, as the tests read prices."""
    m = pd.read_parquet(path); m.index = m.index.where(m.index >= "2011-07-01", m.index + pd.Timedelta(hours=1)); m = m[(m.index >= a) & (m.index < b)]; return m[~m.index.duplicated()].sort_index()


def auc(win, v):
    r = pd.Series(v).rank().values; k = win.sum(); return (r[win].sum() - k * (k + 1) / 2) / (k * (~win).sum())


def rising(v, t, n):
    """Half hours whose score is among the best ten a day of every earlier half hour of this file (from half a year on); the size by the earlier thirds of the expected result."""
    z = np.where(v[:, 1] > 0, v[:, 0], -1.0); best = np.where(z[:n] >= z[n:], 0, n) + np.arange(n); q, e = z[best], v[best, 1]; w = np.zeros(n)
    for a in pd.date_range("2005-01-01", "2008-12-01", freq="MS"):
        ref, k = t < a, np.flatnonzero((t >= a) & (t < a + pd.offsets.MonthBegin(1)))
        if ref.sum() < 1000 or not len(k): continue
        cut = np.sort(q[ref])[::-1][min(int(M5.N * len(np.unique(t[ref].normalize()))), ref.sum() - 1)]; took = e[ref & (q >= cut) & (q > -1)]; lo, hi = np.quantile(took, [1 / 3, 2 / 3]) if len(took) > 50 else (-9.0, 9.0); on = k[(q[k] >= cut) & (q[k] > -1)]; w[on] = np.where(e[on] < lo, .5, np.where(e[on] < hi, 1.0, 1.5))
    k = np.flatnonzero(w > 0); return best[k], w[k]


def line(name, Z, u, w, t, n, years, k=10):
    q = Z.iloc[u].reset_index(drop=True); say(f"{name}", H.show(H.judge(q, w))); x = q.net.values * w; yr = pd.DatetimeIndex(q.end).year; say(f"{name} | results in risks a year; without its best 1% of trades", [{int(y): round(float(x[yr == y].sum()), 1) for y in years}, round(float(np.sort(x)[:-max(1, len(x) // 100)].sum()), 1)])
    r = np.random.default_rng(5); ok = np.flatnonzero((t.year >= years[0]) & (t.year <= years[-1])); J = [H.judge(Z.iloc[np.sort(r.choice(ok, len(u), replace=False)) + n * r.integers(0, 2, len(u))].reset_index(drop=True), w) for _ in range(k)]; say(f"{name} | average dollars of {k} random picks as many", {p: round(float(np.mean([j[p]["profit"] for j in J]))) for p in J[0]})


def back(fx, price, ext, macro, mt, out):
    """June 2004 to December 2008, judged once: the brain learns from 2009 to 2026, and what is nearer in time counts more, as in line 5."""
    _, _, t, n, Z, X = M5.ready(fx, price, ext, macro); at = np.datetime64("2009-01-01", "ns"); tin = ns(np.r_[t, t]); M = T.brains(X, Z.net.values, (2 * at.astype("int64") - tin.astype("int64")).astype("datetime64[ns]"), at); del X
    old = second(mt, "2004-06-01", "2009-01-01"); say("OLD YEARS", [len(old), str(old.index[0]), str(old.index[-1])]); B.prices = lambda _: old; A.PERIODS = ((2005, 2008), (2005, 2006), (2007, 2008)); m, tp, t, n, Z, X = M5.ready(fx, "", ext, macro); v = T.ask(M, X); net = Z.net.values; yy = np.r_[t.year, t.year]
    say("INPUTS MISSING in the old years, share", round(float(np.isnan(X).mean()), 3)); say("RANKS | year: how well (0.5 = not at all), share above zero, average result, middle stop in dollars", {int(y): [round(float(a), 4) for a in (auc(net[k] > 0, v[k, 0]), (net[k] > 0).mean(), net[k].mean(), np.median(Z.risk_px.values[k]))] for y in range(2004, 2009) for k in [yy == y] if k.sum() > 500})
    bull = P.turned(P.features(m, H.moments(m, tp.g.wide), macro), n).p_bull_side.values; u, w = rising(v, t, n); yrs = range(2005, 2009); line("OLD | line 0, the 67% version", Z, u, w, t, n, yrs); k = bull[u] >= .5; line("OLD | line 3, the chosen fix", Z, u[k], w[k], t, n, yrs); Path(out).mkdir(parents=True, exist_ok=True); Z.iloc[u].assign(w=w, bull=bull[u]).to_parquet(Path(out) / "old.parquet")


def other(preds, fx, price, ext, macro, mt, out):
    """The same decisions, 2013 to September 2025, on the other source's prices; and the trades that made the most."""
    m, tp, t, n, Z, _ = M5.ready(fx, price, ext, macro, False); v = np.full((2 * n, 2), np.nan)
    for f in sorted(Path(preds).rglob("*.npz")): z = np.load(f); v[z["k"]] = np.mean([z[f"quarter-recent-{s}"] for s in M5.SEEDS], axis=0)
    bull = P.turned(P.features(m, H.moments(m, tp.g.wide), macro), n).p_bull_side.values; u, w = Y.choose(v[:, 0], v[:, 1], t, n); q = Z.iloc[u].assign(w=w, bull=bull[u]).reset_index(drop=True); b = q.assign(x=q.net * q.w).sort_values("x", ascending=False).head(40); say("THE 40 BEST PICKS | in, out, side, stop in dollars, result in risks", [[str(a)[:16], str(c)[:16], int(s), round(float(d), 2), round(float(x), 1)] for a, c, s, d, x in zip(b.t_in, b.end, b.side, b.risk_px, b.net)])
    line("OURS | line 0 to 2025, all picks", Z, u, w, t, n, range(2013, 2027), 1); new = second(mt, "2011-07-01", "2025-10-01"); B.prices = lambda _: new; _, _, t2, n2, Z2, _ = M5.ready(fx, "", ext, macro, False); at = pd.Series(np.arange(n2), index=t2); j = at.reindex(t[u % n]).values; ok = np.isfinite(j); say("PICKS FOUND on the other source", [int(ok.sum()), len(u)]); r = j[ok].astype(int) + np.where(u[ok] < n, 0, n2); a, c = Z.net.values[u[ok]], Z2.net.values[r]; say("SAME TRADE, both sources | correlation of results, same sign, average ours, average theirs", [round(float(x), 4) for x in (np.corrcoef(a, c)[0, 1], ((a > 0) == (c > 0)).mean(), a.mean(), c.mean())])
    line("OTHER SOURCE | line 0", Z2, r, w[ok], t2, n2, range(2013, 2026), 1); k = bull[u][ok] >= .5; line("OTHER SOURCE | line 3", Z2, r[k], w[ok][k], t2, n2, range(2013, 2026), 1)


if __name__ == "__main__":
    dict(clock=clock, back=back, other=other)[sys.argv[1]](*sys.argv[2:])
