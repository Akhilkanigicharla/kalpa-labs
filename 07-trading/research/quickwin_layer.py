"""A558: a quick-win strategy layer BESIDE v1.9 (23 Dec 2026, Akhil: "The main purpose of all the things is to take quick
wins"). v1.9's own trades and runners are left exactly as they are; the quick wins are separate trades with their own
size (0.5x weight = 0.15% risk each) inside the same account rails. Rules fixed before the run (research/quickwin-
layer-2026-12-23.md, trials T0089-T0096). Every idea takes profit fast (1R or a set point) and leaves within 2 hours.

  A0 session sweep fade: in the London morning (server 09:00-12:00), the first M5 bar that trades under the Asian range
     (server 01:00-09:00) and closes back inside is bought (mirror for the high); stop under that bar - $0.10; target 1R.
  A1 A0, only when the 24-hour forecast gives the trade's direction >= 50%.
  B  forecast-aligned M5 pull-back scalp: 4H EMA50 side and the 24-hour forecast (>= 55%) agree; an M5 bar dips to the
     M5 EMA20 and closes back on the trend side; stop 1 M5 ATR; target 1R; out after 60 minutes; at most 3 a day.
  C  level fade at the plan's levels: first touch of the previous day's high/low in a day; the M5 bar closes back
     inside; fade it; stop beyond the touch + $0.10; target 1R; out after 90 minutes; only when the forecast agrees (>= 50%).
  D  news-spike fade: 5 minutes after a high-impact release, if gold moved more than 2 M5 ATRs, fade it; stop beyond the
     spike + $0.10; target half the spike back; out after 60 minutes.
  E  ML quick picker: B's and C's signals together, taken only when a LightGBM model (quarterly walk-forward on earlier
     quick trades, purge + 5-day embargo) predicts R after double costs above 0.
The 24-hour forecast is the A557 LightGBM (quarterly walk-forward). Costs: the A408 simulator's $0.20 spread with the stop
checked first inside a minute, plus another $0.20 per trade for slippage (double costs) in every money figure.
Judged on 2017 to Dec 2026 (out of sample). A layer passes (A401): 200+ trades, average R after double costs above zero
before and after 2018 and in the last two years. Then the money test: v1.9 + the layer vs v1.9 at double costs, worst
drop, green days, last 12 months.
Usage (from 07-trading): python3 research/quickwin_layer.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import brain_findings as BF  # noqa: E402
import brain_sizing as BS  # noqa: E402
import forecast_bench as FB  # noqa: E402
import green_days as GD  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import meta_brain as MB  # noqa: E402
import new_families as N  # noqa: E402
import quant_ml_final as QF  # noqa: E402
import stack_hours_v17 as S  # noqa: E402

QW_W = 0.5
SLIP = 0.20
BASE = "v1.9 (on the demo now)"


def p_up_at(m, times: pd.DatetimeIndex, seed=0):
    """Walk-forward P(gold higher in 24 h) from the last closed hour before each time (quarterly refits from 2016)."""
    import lightgbm as lgb
    h = m.resample("1h", label="left", closed="left").agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                                                          close=("close", "last")).dropna()
    X = FB.features(h).values; c = h.close.values; y = (np.r_[c[24:], [np.nan] * 24] > c).astype(float); y[-24:] = np.nan
    known = (h.index + pd.Timedelta("1h")).values; tv = pd.DatetimeIndex(times).values; j = np.searchsorted(known, tv, "right") - 1
    p = np.full(len(tv), np.nan)
    for qs in pd.date_range("2016-01-01", pd.Timestamp(tv.max()) if len(tv) else "2016-01-01", freq="QS-JAN"):
        te = np.flatnonzero((tv >= np.datetime64(qs)) & (tv < np.datetime64(qs + pd.DateOffset(months=3))) & (j >= 0))
        if not len(te):
            continue
        cut = np.searchsorted(known, np.datetime64(qs - MB.EMBARGO)) - 24; tr = np.arange(250, max(cut, 250)); tr = tr[~np.isnan(y[tr])]
        if len(tr) < 5000:
            continue
        md = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=300, subsample=0.8, subsample_freq=1,
                                colsample_bytree=0.8, random_state=seed, deterministic=True, force_row_wise=True, verbose=-1)
        md.fit(X[tr], y[tr].astype(int)); p[te] = md.predict_proba(X[j[te]])[:, 1]
    return p


def m5_bars(m):
    b = m.resample("5min", label="left", closed="left").agg(N.AGG).dropna(); b["end"] = b.index + pd.Timedelta("5min")
    pc = b.close.shift(); b["atr"] = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1).rolling(14).mean()
    b["ema20"] = b.close.ewm(span=20, adjust=False).mean()
    return b


def sig_A(m, b):
    day = b.index.normalize(); hrs = b.index.hour
    asia = b[(hrs >= 1) & (hrs < 9)].groupby(day[(hrs >= 1) & (hrs < 9)]).agg(hi=("high", "max"), lo=("low", "min"), n=("high", "size"))
    asia = asia[asia.n >= 60]; w = b[(hrs >= 9) & (hrs < 12)]; wd = w.index.normalize()
    hi = asia.hi.reindex(wd).values; lo = asia.lo.reindex(wd).values
    up = (w.low.values < lo) & (w.close.values > lo); dn = (w.high.values > hi) & (w.close.values < hi); any_ = up | dn
    first = pd.Series(np.flatnonzero(any_)).groupby(wd[any_]).first().values
    t = w.end.values[first]; long = up[first]; ei = N._at(m, t)
    stop = np.where(long, w.low.values[first] - 0.10, w.high.values[first] + 0.10)
    return N._sig(ei, np.where(long, 1, -1), ei + 120, stop_px=stop, tgt_r=1.0), pd.DatetimeIndex(t)


def sig_B(m, b, p_at_bar):
    b4 = m.resample("4h", label="left", closed="left").agg(N.AGG).dropna(); e50 = b4.close.ewm(span=50, adjust=False).mean()
    side4 = np.sign(b4.close - e50); side4.index = side4.index + pd.Timedelta("4h")
    s4 = side4.reindex(pd.DatetimeIndex(b.end), method="ffill").values
    pdir_up = p_at_bar >= 0.55; pdir_dn = p_at_bar <= 0.45
    lng = (s4 > 0) & pdir_up & (b.low.values <= b.ema20.values) & (b.close.values > b.ema20.values)
    sht = (s4 < 0) & pdir_dn & (b.high.values >= b.ema20.values) & (b.close.values < b.ema20.values)
    k = np.flatnonzero((lng | sht) & ~np.isnan(b.atr.values))
    k = pd.Series(k).groupby(b.index.normalize()[k]).head(3).values
    ei = N._at(m, b.end.values[k]); long = lng[k]
    return N._sig(ei, np.where(long, 1, -1), ei + 60, stop_dist=b.atr.values[k], tgt_r=1.0), pd.DatetimeIndex(b.end.values[k])


def sig_C(m, b):
    d1 = m.resample("1D").agg(N.AGG).dropna(); pdh = d1.high.shift(); pdl = d1.low.shift(); day = b.index.normalize()
    H = pdh.reindex(day).values; Lo = pdl.reindex(day).values
    hit_h = (b.high.values >= H) & (b.close.values < H); hit_l = (b.low.values <= Lo) & (b.close.values > Lo)
    out = []
    for nm, hit, side in (("h", hit_h, -1), ("l", hit_l, 1)):
        k = np.flatnonzero(hit); k = pd.Series(k).groupby(day[k]).first().values
        stop = (b.high.values[k] + 0.10) if side < 0 else (b.low.values[k] - 0.10)
        out.append(pd.DataFrame(dict(t=b.end.values[k], side=side, stop=stop)))
    o = pd.concat(out).sort_values("t"); ei = N._at(m, o.t.values)
    return N._sig(ei, o.side.values, ei + 90, stop_px=o.stop.values, tgt_r=1.0), pd.DatetimeIndex(o.t.values)


def sig_D(m, b, events_csv):
    from winner_anatomy import utc_to_srv
    ev = pd.read_csv(events_csv); eu = pd.DatetimeIndex(pd.to_datetime(ev.event_utc, utc=True).dt.tz_localize(None))
    es = utc_to_srv(eu); i0 = N._at(m, es); i5 = i0 + 5; ok = (i5 < len(m)) & (i0 > 0)
    i0, i5 = i0[ok], i5[ok]; base = m.open.values[i0]; now = m.close.values[i5 - 1]
    atr5 = b.atr.reindex(pd.DatetimeIndex(m.index.values[i0]), method="ffill").values
    mv = now - base; big = np.abs(mv) > 2 * atr5
    hi = np.array([m.high.values[a:c].max() for a, c in zip(i0, i5)]); lo = np.array([m.low.values[a:c].min() for a, c in zip(i0, i5)])
    k = np.flatnonzero(big & ~np.isnan(atr5)); side = np.where(mv[k] > 0, -1, 1)
    stop = np.where(side < 0, hi[k] + 0.10, lo[k] - 0.10); tgt = now[k] - mv[k] * 0.5
    return N._sig(i5[k], side, i5[k] + 60, stop_px=stop, tgt_px=tgt), pd.DatetimeIndex(m.index.values[i5[k]])


def to_trades(m, closed, sig, name):
    t = N.trades(m, closed, sig, N.SPREAD)
    t["side"] = np.where(t.side == "buy", 1, -1); t["name"] = name; t["w"] = QW_W; t["setup"] = name
    return t[MB.COLS]


def ab_stats(t):
    risk = (t.entry - t.stop).abs(); rs = t.r - SLIP / risk
    def part(mask):
        x = rs[mask]; return dict(n=int(mask.sum()), avg_r=round(float(x.mean()), 4) if mask.any() else None)
    ti = t.t_in.values
    s = dict(all=part(ti >= np.datetime64("2017-01-01")), before_2018=part(ti < np.datetime64("2018-01-01")),
             from_2018=part(ti >= np.datetime64("2018-01-01")), last_two_years=part(ti >= np.datetime64("2024-12-11")),
             win=round(float((t.r[ti >= np.datetime64("2017-01-01")] > 0).mean()), 3) if len(t) else None)
    s["passes"] = bool(s["all"]["n"] >= 200 and all((s[k]["avg_r"] or -1) > 0 for k in ("before_2018", "from_2018", "last_two_years")))
    return s


def ml_pick(t):
    """E: keep a quick trade only if LightGBM (quarterly walk-forward on earlier quick trades) predicts R after double costs > 0."""
    import lightgbm as lgb
    keep = np.zeros(len(t), bool); X = t[MB.NUM].fillna(0.0).values; r = t.r_stress.values
    for qs, tr, te in QF.quarters(t):
        md = lgb.LGBMRegressor(n_estimators=200, learning_rate=0.03, num_leaves=7, min_child_samples=100, subsample=0.8, subsample_freq=1,
                               colsample_bytree=0.8, random_state=0, deterministic=True, force_row_wise=True, verbose=-1)
        md.fit(X[tr], np.clip(r[tr], -3, 3)); keep[te] = md.predict(X[te]) > 0
    return keep


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); ev = S.events_file(m); gs, ge = L.gates(m, events_csv=ev, extended=True); closed = N.closed_mask(m, gs, ge)
    print("DATA", m.index.min(), m.index.max(), flush=True)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18 = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))[MB.COLS]
    tv = BF.features(m, v18); oos = tv.t_in.values >= np.datetime64(MB.FIRST_TEST); k1 = np.where(oos, QF.q1_wild(tv), True)
    v19 = tv[k1 & (tv.t_in.values >= np.datetime64("2016-01-01"))][MB.COLS]
    b = m5_bars(m); pb = p_up_at(m, pd.DatetimeIndex(b.end.values)); print("forecast on M5 bars done", flush=True)
    ends = pd.DatetimeIndex(b.end.values)
    def p_at(ts):                                                               # A's and C's signals sit on M5 bar ends
        return pb[np.clip(np.searchsorted(ends.values, pd.DatetimeIndex(ts).values), 0, len(pb) - 1)]
    sA, tA = sig_A(m, b); pA = p_at(tA); sB, _ = sig_B(m, b, pb); sC, tC = sig_C(m, b); pC = p_at(tC)
    a_dir = np.where(sA.side.values > 0, pA, 1 - pA); c_dir = np.where(sC.side.values > 0, pC, 1 - pC)
    gs2, ge2 = L.gates(m, events_csv=ev, extended=False, news_min=0)            # D trades the news itself: only rollover/weekend shut
    closed_news = N.closed_mask(m, gs2, ge2)
    lists = {"A0 session sweep fade": to_trades(m, closed, sA, "A0"),
             "A1 session sweep fade + forecast": to_trades(m, closed, sA[a_dir >= 0.5].reset_index(drop=True), "A1"),
             "B forecast-aligned M5 pull-back": to_trades(m, closed, sB, "B"),
             "C prior-day level fade + forecast": to_trades(m, closed, sC[c_dir >= 0.5].reset_index(drop=True), "C"),
             "D news-spike fade": to_trades(m, closed_news, sig_D(m, b, ev)[0], "D")}
    bc = pd.concat([lists["B forecast-aligned M5 pull-back"], lists["C prior-day level fade + forecast"]]).sort_values("t_in").reset_index(drop=True)
    bcf = BF.features(m, bc); lists["E ML quick picker (B+C)"] = bcf[np.where(bcf.t_in.values >= np.datetime64(MB.FIRST_TEST), ml_pick(MB.extra_features(bcf, gs, ge)) if len(bcf) > 600 else False, False)][MB.COLS]
    res = {"periods": BS.PERIODS, "standalone": {}, "variants": {}, "rule": "A401 at double costs, then the money test"}
    for nm, t in lists.items():
        res["standalone"][nm] = ab_stats(t); print("STANDALONE", nm, json.dumps(res["standalone"][nm]), flush=True)
    frames = []
    def acc(nm, sel):
        r, d = BS.account(nm, sel)
        for p_, (x, y) in BS.PERIODS.items():
            r[p_].update(GD.daily(d[(d.t_in >= x) & (d.t_in < y)]))
        res["variants"][nm] = r; frames.append(d)
    acc(BASE, v19)
    for nm, t in lists.items():
        acc("layer only: " + nm, t[t.t_in >= "2016-01-01"])
        acc("v1.9 + " + nm, pd.concat([v19, t[t.t_in >= "2016-01-01"]], ignore_index=True))
    b0 = res["variants"][BASE][BS.MAIN]; res["money_test"] = {}
    for nm in lists:
        v = res["variants"]["v1.9 + " + nm][BS.MAIN]
        res["money_test"][nm] = dict(passes_A401=res["standalone"][nm]["passes"], more_profit=bool(v["usd_stress"] > b0["usd_stress"]),
                                     drop_not_bigger=bool(v["max_dd"] <= b0["max_dd"]), more_green_days=bool(v.get("green_share", 0) > b0.get("green_share", 0)))
        res["money_test"][nm]["wins"] = all(res["money_test"][nm].values())
        print("MONEY", nm, json.dumps(res["money_test"][nm]), flush=True)
    ok = [n for n in lists if res["standalone"][n]["passes"]]                     # T0096: every layer that passes A401
    if "A1 session sweep fade + forecast" in ok and "A0 session sweep fade" in ok:
        ok.remove("A0 session sweep fade")                                      # A1's trades are a subset of A0's
    if len(ok) > 1:
        acc("v1.9 + all passing layers", pd.concat([v19] + [lists[n][lists[n].t_in >= "2016-01-01"] for n in ok], ignore_index=True))
        v = res["variants"]["v1.9 + all passing layers"][BS.MAIN]; res["money_test"]["all passing layers"] = dict(layers=ok, more_profit=bool(v["usd_stress"] > b0["usd_stress"]), drop_not_bigger=bool(v["max_dd"] <= b0["max_dd"]))
    res["verdict"] = dict(winners=[n for n in lists if res["money_test"][n]["wins"]])
    print("VERDICT", res["verdict"], flush=True)
    (out / "quickwin-layer-2026-12-23.json").write_text(json.dumps(res, indent=1, default=str))
    pd.concat(frames, ignore_index=True)[["variant", "t_in", "t_out", "name", "side", "entry", "stop", "r", "w", "lot", "usd"]].to_csv(out / "quickwin-layer-account-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
