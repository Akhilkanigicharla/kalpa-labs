"""A411: brain v6: a monthly self-updating strategy selector over 8 candidates (also by session), next to the v3
benchmark and v3 + news; and the 200-day-average rule on the benchmark.

Rules: research/validation/brain-v6-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/brain_v6.py /tmp/mq/5m /tmp/gold_m1_stitched_srv.parquet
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
import brain_v4 as B  # noqa: E402
import brain_v5 as W  # noqa: E402
import e8_account as E  # noqa: E402
import forecast_brain as F  # noqa: E402
import live_gates as L  # noqa: E402
import new_families as N  # noqa: E402
import scalp_trend as S  # noqa: E402

OUT = HERE.parent / "reports" / "brain-v6-2026-12-05.json"
CSV = HERE / "validation" / "brain-v6-self-updating-trades-2012-2026.csv"
LOOKBACK, MIN_TRADES, START, E8_FIRST, E8_LAST = 24, 20, "2012-01-01", "2012-01-01", "2025-06-30"
BENCH = ("12h buy", "Donchian H4")


def session(t_in) -> np.ndarray:
    h = pd.DatetimeIndex(t_in).hour.values
    return np.where(h < 10, "Asia", np.where(h < 16, "London", "New York"))


def candidates(folder5, m1_path) -> pd.DataFrame:
    m = L.load(m1_path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); u = V.universe(m, closed)
    parts = [u.assign(strategy=np.where(u.strategy == 0, BENCH[0], BENCH[1]))]
    def add(name, sig):
        t = N.trades(m, closed, sig, N.SPREAD)
        parts.append(pd.DataFrame(dict(strategy=name, t_in=t.t_in.values, t_out=t.t_out.values, side=np.where(t.side == "buy", 1, -1), entry=t.entry.values, stop=t.stop.values, usd_001=t.usd_001.values, r=t.r.values)))
    add("Donchian H1 with H4 trend", S.with_trend(m, N.donchian(m, "1h"), *S.h4_state(m))); add("Overnight buy", N.session(m, "1h5min", "10h"))
    add("ORB London", N.orb(m, "10:00", "10:59", "11:00", "14:59", "18h")); add("ORB New York", N.orb(m, "16:30", "17:29", "17:30", "19:59", "22h")); add("Bollinger M15 with trend", N.bollinger(m, "15min", True))
    m5 = F.load5(folder5); g5 = L.gates(m5, extended=True); t = N.trades(m5, N.closed_mask(m5, *g5), W.news_signals(m5, W.news_moves(m5), False), N.SPREAD)
    parts.append(pd.DataFrame(dict(strategy="News drift", t_in=t.t_in.values, t_out=t.t_out.values, side=np.where(t.side == "buy", 1, -1), entry=t.entry.values, stop=t.stop.values, usd_001=t.usd_001.values, r=t.r.values)))
    a = pd.concat(parts).sort_values("t_in").reset_index(drop=True); a["session"] = session(a.t_in); a.attrs["m"] = m
    return a


def select(a: pd.DataFrame, key: np.ndarray) -> np.ndarray:
    """True for trades taken by the self-updating brain: its key (strategy, or strategy + session) had at least MIN_TRADES
    trades closed in the LOOKBACK months before the first day of the trade's month, averaging above 0R."""
    month = a.t_in.values.astype("datetime64[M]"); take = np.zeros(len(a), bool); tout = a.t_out.values; r = a.r.values
    for k in np.unique(key):
        mk = key == k
        for mth in np.unique(month[mk]):
            start = mth.astype("datetime64[ns]"); lo = (mth - np.timedelta64(LOOKBACK, "M")).astype("datetime64[ns]"); past = mk & (tout < start) & (tout >= lo)
            if past.sum() >= MIN_TRADES and r[past].mean() > 0:
                take[mk & (month == mth)] = True
    return take


def e8(t: pd.DataFrame, risk: float) -> dict:
    sec = lambda s: s.values.astype("datetime64[s]").astype("int64"); t = t.sort_values("t_in")
    rows = pd.DataFrame([E.replay(sec(t.t_in), sec(t.t_out), (t.entry - t.stop).abs().values, t.usd_001.values, int(s.timestamp()), risk, 36500, 60) for s in pd.date_range(E8_FIRST, E8_LAST, freq="MS")])
    d = E.tally(rows); d["idle"] = int((rows.outcome == "idle").sum()); return d


def report(t: pd.DataFrame) -> dict:
    t = t[t.t_in >= START]; return dict(V.summary(t), e8_050=e8(t, 0.50), e8_025=e8(t, 0.25))


def sma200_rule(m, u: pd.DataFrame) -> np.ndarray:
    d = m.close.resample("1D").last().dropna(); sma = d.rolling(200).mean(); above = (d > sma).where(~sma.isna()); above.index = above.index + pd.Timedelta("1D")     # known when the day has closed
    k = np.searchsorted(above.index.values, u.t_in.values, "right") - 1; v = above.values[np.maximum(k, 0)]
    ok = (k >= 0) & ~pd.isna(v); up = np.where(ok, v, False).astype(bool)
    return np.where(u.side.values > 0, up, ~up) & ok, ok


def followup(folder5, m1_path):
    """Trial 412, added after the session table of the first run: benchmark trades entered in Asia or London only."""
    a = candidates(folder5, m1_path); bench = a[a.strategy.isin(BENCH)].reset_index(drop=True); keep = (bench.session != "New York").values
    res = json.loads(OUT.read_text()); d = B.halves(bench, keep, np.ones(len(bench), bool)); res["no_new_york"] = d; print("no New York entries", d, flush=True)
    if d["skill"]:
        k = report(bench[keep]); b = res["brains"]["1 benchmark v3"]; res["no_new_york_brain"] = k; res["more_money"]["no New York entries"] = S.more_money(b, k, b["e8_050"], k["e8_050"])
        print(k, res["more_money"]["no New York entries"], flush=True)
    OUT.write_text(json.dumps(res, indent=1))
    return 0


def main(folder5, m1_path):
    a = candidates(folder5, m1_path); m = a.attrs["m"]; res = dict(candidates={}, sessions={})
    for k, g in a[a.t_in >= START].groupby("strategy"):
        res["candidates"][k] = dict(trades=int(len(g)), r=round(float(g.r.mean()), 3), by_session={s: [int(len(x)), round(float(x.r.mean()), 3)] for s, x in g.groupby("session")})
    print("candidates", res["candidates"], flush=True)
    bench = a[a.strategy.isin(BENCH)]; news = a[a.strategy.isin(BENCH + ("News drift",))]
    t3 = select(a, a.strategy.values); t4 = select(a, (a.strategy + " | " + a.session).values)
    res["brains"] = {"1 benchmark v3": report(bench), "2 v3 + news": report(news), "3 self-updating": report(a[t3]), "4 self-updating by session": report(a[t4])}
    for k, v in res["brains"].items():
        print(k, v, flush=True)
    month = a.t_in.dt.to_period("M"); on = a[t3 & (a.t_in >= START).values]; n_months = int(month[a.t_in >= START].nunique())
    res["months_on"] = {k: int(g.t_in.dt.to_period("M").nunique()) for k, g in on.groupby("strategy")}; res["months"] = n_months; print("months on", res["months_on"], "of", n_months)
    b = res["brains"]; res["more_money"] = {k: S.more_money(b["1 benchmark v3"], b[k], b["1 benchmark v3"]["e8_050"], b[k]["e8_050"]) for k in list(b)[1:]}; print("more money", res["more_money"])
    keep, ok = sma200_rule(m, bench.reset_index(drop=True)); res["sma200"] = B.halves(bench.reset_index(drop=True), keep, ok); print("sma200", res["sma200"], flush=True)
    a[t3 & (a.t_in >= START).values].assign(side=lambda x: np.where(x.side > 0, "buy", "sell"), r=lambda x: x.r.round(3)).to_csv(CSV, index=False)
    OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(followup(*sys.argv[2:4]) if sys.argv[1] == "followup" else main(*sys.argv[1:3]))
