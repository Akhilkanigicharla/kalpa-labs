"""A509: work out Gold Reaper's entry and exit rules from its PUBLIC live trade list (SignalStart 289110, 971 trades,
22 Oct 2024 - 16 Dec 2026, saved in research/validation/live-gold-bots/) by matching every trade to OANDA 1-minute gold.
No EA code, demo or tester was used. Read-only research.

Steps: (1) find the clock of the trade list (offset in hours vs our server clock, NY + 7) by matching entry prices to
1-minute bars; (2) for each entry, distance in basis points to recent highs/lows on H1/H4/D1 (Donchian N bars) and to
the prior day's high/low, whether the level was being broken for the first time since the last bar close, and whether
the entry minute crossed the price (stop order); the same measured at random minutes of the same hours as a baseline;
(3) take profit and stop sizes in %, in H1 ATR and in D1 ATR (lowest spread wins); (4) for exits with no SL/TP shown,
whether an M15 close back through the entry price came just before.
Usage (from 07-trading): python3 research/gr_infer.py /tmp/oanda_m1.parquet [out_dir]"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import live_gates as L  # noqa: E402

LIST = HERE / "validation" / "live-gold-bots" / "gold-reaper-v2-trades.csv"
FAM = [("H1", "1h", n) for n in (3, 5, 8, 12, 24, 48, 96)] + [("H4", "4h", n) for n in (3, 6, 12, 30)] + [("D1", "1D", n) for n in (1, 2, 5, 10, 20)]
NEAR_BP = 8.0


def trades() -> pd.DataFrame:
    d = pd.read_csv(LIST); t = d[d.Symbol == "XAUUSD"].copy()
    for c in ("Open Date", "Close date"):
        t[c] = pd.to_datetime(t[c], format="%d.%m.%Y %H:%M:%S")
    for c in ("Lots", "Open", "Close", "Pips", "Profit"):
        t[c] = pd.to_numeric(t[c], errors="coerce")
    t["sl"] = pd.to_numeric(t.SL.replace("-", np.nan)); t["tp"] = pd.to_numeric(t.TP.replace("-", np.nan))
    t["s"] = np.where(t.Action == "Buy", 1, -1)
    return t.sort_values("Open Date").reset_index(drop=True)


def find_offset(m, t) -> dict:
    out = {}
    for h in range(-3, 4):
        tt = (t["Open Date"] + pd.Timedelta(hours=h)).dt.floor("min")
        bar = m.reindex(tt.values)
        ok = (t.Open.values >= bar.low.values - 0.6) & (t.Open.values <= bar.high.values + 0.6)
        out[h] = round(float(np.nanmean(ok)), 3)
    return out


def tf_bars(m, rule):
    return m.resample(rule, label="left", closed="left").agg(high=("high", "max"), low=("low", "min"), close=("close", "last")).dropna()


def levels_at(b: pd.DataFrame, rule: str, times: pd.DatetimeIndex, n: int):
    """Highest high / lowest low of the last n COMPLETED bars before each time, and that bar set's last close time."""
    dt = pd.Timedelta(rule)
    hh = b.high.rolling(n).max(); ll = b.low.rolling(n).min()
    end = b.index + dt                                                   # bar k is complete at end[k]
    k = np.searchsorted(end.values, times.values, "right") - 1
    k = np.clip(k, 0, len(b) - 1)
    return hh.values[k], ll.values[k], end.values[k]


def features(m, times: pd.DatetimeIndex, price: np.ndarray, side: np.ndarray, atr_h1, atr_d1) -> pd.DataFrame:
    hi_m = m.high; lo_m = m.low
    f = pd.DataFrame(index=range(len(times)))
    cm = hi_m.cummax()  # not used for windows; explicit windows below
    for fam, rule, n in FAM:
        b = tf_bars(m, rule)
        hh, ll, since = levels_at(b, rule, times, n)
        lvl = np.where(side > 0, hh, ll)
        dist = (price - lvl) / price * 1e4 * side                       # + = beyond the level in the trade direction
        # first touch: the level not exceeded between the last bar close and the minute before entry
        first = np.zeros(len(times), bool)
        for j in range(len(times)):
            a, z = pd.Timestamp(since[j]), times[j] - pd.Timedelta("1min")
            if z < a:
                first[j] = True; continue
            w = (hi_m.loc[a:z].max() if side[j] > 0 else lo_m.loc[a:z].min())
            first[j] = (w < lvl[j]) if side[j] > 0 else (w > lvl[j])
        f[f"{fam}{n}_bp"] = dist; f[f"{fam}{n}_first"] = first
    f["atr_h1"] = atr_h1.reindex(times, method="ffill").values; f["atr_d1"] = atr_d1.reindex(times, method="ffill").values
    return f


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); print("DATA", m.index.min(), m.index.max(), flush=True)
    t = trades(); t = t[t["Open Date"] <= m.index.max() - pd.Timedelta("1D")].reset_index(drop=True)
    res = {"trades_used": int(len(t))}
    off = find_offset(m, t); res["clock_offset_match"] = off; h = max(off, key=off.get); res["offset_h"] = h
    print("OFFSET", off, flush=True)
    t["t_in"] = (t["Open Date"] + pd.Timedelta(hours=h)).dt.floor("min"); t["t_out"] = (t["Close date"] + pd.Timedelta(hours=h)).dt.floor("min")
    hb = tf_bars(m, "1h"); pc = hb.close.shift(); tr = pd.concat([hb.high - hb.low, (hb.high - pc).abs(), (hb.low - pc).abs()], axis=1).max(axis=1)
    atr_h1 = tr.rolling(14).mean(); atr_h1.index = atr_h1.index + pd.Timedelta("1h")
    db = tf_bars(m, "1D"); pc = db.close.shift(); tr = pd.concat([db.high - db.low, (db.high - pc).abs(), (db.low - pc).abs()], axis=1).max(axis=1)
    atr_d1 = tr.rolling(14).mean(); atr_d1.index = atr_d1.index + pd.Timedelta("1D")
    times = pd.DatetimeIndex(t.t_in)
    F = features(m, times, t.Open.values, t.s.values, atr_h1, atr_d1)
    # random baseline: same hour of day, random day within 60 days, same side
    rng = np.random.default_rng(11); bt, bp, bs = [], [], []
    idx = m.index
    for j in range(len(t)):
        for _ in range(3):
            cand = times[j] + pd.Timedelta(days=int(rng.integers(-60, 61)))
            if cand < idx[1000] or cand > idx[-2]:
                continue
            k = idx.searchsorted(cand)
            bt.append(idx[k]); bp.append(m.open.iat[k]); bs.append(t.s.iat[j])
    B = features(m, pd.DatetimeIndex(bt), np.array(bp), np.array(bs), atr_h1, atr_d1)
    fam_rows = {}
    for fam, rule, n in FAM:
        c = f"{fam}{n}_bp"
        near = (F[c].abs() <= NEAR_BP); nearB = (B[c].abs() <= NEAR_BP)
        fam_rows[f"{fam}{n}"] = dict(trades_near=round(float(near.mean()), 3), trades_near_first=round(float((near & F[f'{fam}{n}_first']).mean()), 3),
                                     base_near=round(float(nearB.mean()), 3), base_near_first=round(float((nearB & B[f'{fam}{n}_first']).mean()), 3),
                                     lift=round(float((near & F[f'{fam}{n}_first']).mean() / max((nearB & B[f'{fam}{n}_first']).mean(), 1e-6)), 2),
                                     median_bp_when_near=round(float(F[c][near].median()), 2) if near.any() else None)
        print("LEVEL", fam, n, fam_rows[f"{fam}{n}"], flush=True)
    res["levels"] = fam_rows
    # best family per trade (closest first-touch level)
    cols = [f"{fam}{n}" for fam, _, n in FAM]
    dd = pd.DataFrame({c: np.where(F[f"{c}_first"], F[f"{c}_bp"].abs(), np.inf) for c in cols})
    best = dd.idxmin(axis=1).where(dd.min(axis=1) <= NEAR_BP, "none")
    res["closest_level_family"] = best.value_counts().to_dict(); print("CLOSEST", res["closest_level_family"], flush=True)
    res["explained_share"] = round(float((best != "none").mean()), 3)
    # entry minute crossing (stop order) test
    o = m.open.reindex(times).values; hm = m.high.reindex(times).values; lm = m.low.reindex(times).values
    prev_c = m.close.shift().reindex(times).values
    cross = np.where(t.s > 0, (prev_c < t.Open.values) & (hm >= t.Open.values - 0.6), (prev_c > t.Open.values) & (lm <= t.Open.values + 0.6))
    res["entry_crosses_price_share"] = round(float(np.nanmean(cross)), 3); print("CROSS", res["entry_crosses_price_share"], flush=True)
    # sizes: tp and stop shown at close
    tpd = (t.tp - t.Open) * t.s; sld = (t.Open - t.sl) * t.s
    for nm, x in (("tp", tpd), ("loss_stop", sld.where((t.Profit <= 0) & t.sl.notna()))):
        x = x.where(x > 0); ok = x.notna()
        res[f"{nm}_size"] = {u: dict(median=round(float(v[ok].median()), 4), cv=round(float(v[ok].std() / v[ok].mean()), 3)) for u, v in
                             (("pct", x / t.Open * 100), ("atr_h1", x / F.atr_h1), ("atr_d1", x / F.atr_d1), ("usd", x))}
        res[f"{nm}_size"]["n"] = int(ok.sum()); print("SIZE", nm, res[f"{nm}_size"], flush=True)
    # exits with no SL/TP: M15 close back through entry just before?
    q = t[t.sl.isna() & t.tp.isna()]
    c15 = m.close.resample("15min").last().dropna(); c15.index = c15.index + pd.Timedelta("15min")
    back = []
    for _, r in q.iterrows():
        k = c15.index.searchsorted(r.t_out + pd.Timedelta("1min"), "right") - 1
        if k < 0:
            back.append(np.nan); continue
        back.append(float((c15.iat[k] - r.Open) * r.s < 0))
    res["no_sltp_exits"] = dict(n=int(len(q)), share_m15_close_back_through_entry=round(float(np.nanmean(back)), 3),
                                exit_minute_quarter_share=round(float(q["Close date"].dt.minute.isin([0, 15, 30, 45]).mean()), 3))
    print("NOSLTP", res["no_sltp_exits"], flush=True)
    res["by_hour_server"] = t.groupby(t.t_in.dt.hour).Profit.agg(["size", "sum"]).round(0).to_dict("index")
    t2 = pd.concat([t, F], axis=1); t2.to_csv(out / "gr-infer-trades.csv", index=False)
    (out / "gr-infer-2026-12-19.json").write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
