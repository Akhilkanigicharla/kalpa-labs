"""A506 (T0070): the running gold bot v1.7 checked against the reel's "20 trading mistakes quants never make" (19 Dec 2026).

Rules were pushed before any result (research/reel-quant-mistakes-2026-12-19.md section 1). No parameter is searched
here: every check is a description of the v1.7 replay as built in research/min_lot_v17.py (2x min-lot budget, lower
trend setups 2 per setup, any hour, $150 day stop, 2% open-risk cap), 2016 to the end of the data.

  D1 averaging down (mistake 5): stacked trades of the same setup and side, split by whether the new entry is at a
     worse price than the open one (adding to a loser) or a better one (adding to a winner).
  D2 revenge / gambler's fallacy (2, 7): R of a trade by the result of the last closed trade before it.
  D3 small samples (11): trades a setup; under 30 = too few to judge, under 100 = thin.
  D4 recency and regime (13, 17): R by setup in calm / normal / wild gold (20-day volatility rank over the past 500
     days, known the day before) and in up / down trend (close vs 200-day average the day before); last 12 months.
  D5 tail risk (20): worst day, worst 5 days, CVaR 95/99 of days with a close, longest losing run, and a 5-day-block
     bootstrap of 252-day years (10,000 paths, seed 7): chance of an $800 fall from a peak (E8 8%) and of a -$250 day.
  D6 ignoring costs (8): one more spread (0.20 per oz) and a swap of 0.13 per oz a night (Wednesday x3), the top of
     what the live demo paid (research/validation/live-match-2026-12-05.md), with the same lots.
  D7 all-in on one (19): share of profit by setup; days whose trades all point the same way.
  D8 the v1.7 trade list from 2026-09-01, for the daily demo check (research/demo_vs_replay.py).
Usage (from 07-trading): python3 research/quant_mistakes_v17.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SWAP_PER_OZ_NIGHT, EXTRA_SPREAD, E8_MAX_LOSS, E8_DAY_LINE = 0.13, 0.20, 800.0, 250.0


def side_of(t: pd.DataFrame) -> np.ndarray:
    return np.where(t.entry.values > t.stop.values, 1, -1)


def stacking(d: pd.DataFrame, names) -> pd.DataFrame:
    """D1: label each taken trade of a stacking setup 'single', 'add to winner' or 'add to loser'."""
    d = d.sort_values("t_in").reset_index(drop=True); side = side_of(d); lab = np.array(["-"] * len(d), dtype=object)
    for name in names:
        idx = np.flatnonzero(d.name.values == name)
        for k, j in enumerate(idx):
            prev = [i for i in idx[:k] if d.t_out.iat[i] > d.t_in.iat[j] and side[i] == side[j]]
            if not prev:
                lab[j] = "single"; continue
            ref = d.entry.iat[prev[-1]]
            lab[j] = "add to loser" if (d.entry.iat[j] - ref) * side[j] < 0 else "add to winner"
    return d.assign(stacked=lab)


def after_last(d: pd.DataFrame) -> pd.Series:
    """D2: the result of the last trade that closed before each entry: first / after win / after loss / after 2+ losses."""
    d = d.sort_values("t_in").reset_index(drop=True); closed = d.sort_values("t_out")
    t_out = closed.t_out.values; r = closed.r.values
    run = np.zeros(len(r), dtype=int)
    for i in range(len(r)):
        run[i] = (run[i - 1] + 1 if i else 1) if r[i] <= 0 else 0
    pos = np.searchsorted(t_out, d.t_in.values, side="right") - 1
    out = np.where(pos < 0, "first", np.where(run[np.maximum(pos, 0)] >= 2, "after 2+ losses",
                                              np.where(r[np.maximum(pos, 0)] > 0, "after win", "after loss")))
    return pd.Series(out, index=d.index)


def regimes(daily_close: pd.Series) -> pd.DataFrame:
    """D4: vol and trend label for each day, from data up to the day before (no look-ahead)."""
    lr = np.log(daily_close).diff(); vol = lr.rolling(20).std()
    rank = vol.rolling(500, min_periods=250).apply(lambda x: (x[:-1] < x[-1]).mean() if len(x) > 1 else np.nan, raw=True)
    vol_lab = pd.cut(rank, [-0.01, 1 / 3, 2 / 3, 1.01], labels=["calm", "normal", "wild"]).astype(object)
    trend = np.where(daily_close > daily_close.rolling(200).mean(), "up", "down")
    trend = pd.Series(trend, index=daily_close.index).where(daily_close.rolling(200).mean().notna())
    return pd.DataFrame(dict(vol=vol_lab, trend=trend), index=daily_close.index).shift(1)


def nights(t_in: pd.Series, t_out: pd.Series) -> np.ndarray:
    """Server-day rollovers held, Wednesday rollover counted 3 times (the usual metals triple swap)."""
    out = []
    for a, b in zip(t_in, t_out):
        days = pd.date_range(a.normalize() + pd.Timedelta(days=1), b.normalize(), freq="D")
        out.append(sum(3 if x.dayofweek == 3 else (0 if x.dayofweek in (6, 0) else 1) for x in days))   # into Thu = Wed night x3; Fri night once; none into Sun/Mon
    return np.array(out, dtype=float)


def per_10k(d: pd.DataFrame, start: float = 10_000.0) -> pd.Series:
    """D5b: each trade's $ scaled to a $10K balance (the replay compounds: later trades are sized on a larger balance)."""
    closed = d.sort_values("t_out"); bal = start + closed.usd.cumsum()
    pos = np.searchsorted(closed.t_out.values, d.t_in.values, side="right") - 1
    at_entry = np.where(pos < 0, start, bal.values[np.maximum(pos, 0)])
    return pd.Series(d.usd.values * start / at_entry, index=d.index)


def tail(d: pd.DataFrame, paths: int = 10_000, seed: int = 7) -> dict:
    day = d.groupby(d.t_out.dt.normalize()).usd.sum()
    full = day.reindex(pd.bdate_range(day.index.min(), day.index.max()), fill_value=0.0)
    traded = day[day != 0]
    q95, q99 = np.quantile(traded, 0.05), np.quantile(traded, 0.01)
    r = d.sort_values("t_out").r.values; run = best = 0
    for x in r:
        run = run + 1 if x <= 0 else 0; best = max(best, run)
    rng = np.random.default_rng(seed); v = full.values; n = len(v); blocks = 252 // 5 + 1
    starts = rng.integers(0, n - 5, size=(paths, blocks))
    sim = v[(starts[:, :, None] + np.arange(5)[None, None, :]).reshape(paths, -1)[:, :252]]
    eq = sim.cumsum(axis=1); dd = (np.maximum.accumulate(np.maximum(eq, 0), axis=1) - eq).max(axis=1)
    return dict(worst_day=round(float(day.min()), 0), worst_5d=round(float(full.rolling(5).sum().min()), 0),
                cvar95=round(float(traded[traded <= q95].mean()), 0), cvar99=round(float(traded[traded <= q99].mean()), 0),
                days_below_minus_250=int((day <= -E8_DAY_LINE).sum()), longest_losing_run=int(best),
                p_fall_800_in_a_year=round(float((dd >= E8_MAX_LOSS).mean()), 4),
                p_day_minus_250_in_a_year=round(float((sim <= -E8_DAY_LINE).any(axis=1).mean()), 4),
                median_year_usd=round(float(np.median(eq[:, -1])), 0), p5_year_usd=round(float(np.quantile(eq[:, -1], 0.05)), 0))


def group(d: pd.DataFrame, by) -> dict:
    g = d.groupby(by)
    return {str(k): dict(trades=int(len(x)), mean_r=round(float(x.r.mean()), 3), win=round(float((x.r > 0).mean()), 3),
                         usd=round(float(x.usd.sum()), 0)) for k, x in g}


def diagnose(a: pd.DataFrame, daily_close: pd.Series, stack_names) -> dict:
    d = a[a.skip == ""].sort_values("t_in").reset_index(drop=True)
    d = stacking(d, stack_names); d["after"] = after_last(d).values
    reg = regimes(daily_close); key = d.t_in.dt.normalize()
    d["vol"] = reg.vol.reindex(key).values; d["trend"] = reg.trend.reindex(key).values
    risk_px = (d.entry - d.stop).abs()
    nt = nights(d.t_in, d.t_out)
    spread_x, swap_x = d.lot * 100.0 * EXTRA_SPREAD, d.lot * 100.0 * SWAP_PER_OZ_NIGHT * nt; extra = spread_x + swap_x
    last12 = d[d.t_in >= d.t_in.max() - pd.Timedelta(days=365)]
    per = {n: dict(trades=int(len(x)), mean_r=round(float(x.r.mean()), 3), usd=round(float(x.usd.sum()), 0),
                   sample=("too few" if len(x) < 30 else "thin" if len(x) < 100 else "ok"),
                   vol=group(x.dropna(subset=["vol"]), "vol"), trend=group(x.dropna(subset=["trend"]), "trend"),
                   last_12m=dict(trades=int(len(x[x.index.isin(last12.index)])), mean_r=round(float(x[x.index.isin(last12.index)].r.mean()), 3) if x.index.isin(last12.index).any() else None))
           for n, x in d.groupby("name")}
    flags = []
    for n, p in per.items():
        for kind in ("vol", "trend"):
            flags += [f"{n}: loses in {kind} '{c}' ({v['trades']} trades, {v['mean_r']:+.3f}R)" for c, v in p[kind].items() if v["trades"] >= 30 and v["mean_r"] < 0]
        if p["last_12m"]["trades"] >= 30 and p["last_12m"]["mean_r"] < 0:
            flags.append(f"{n}: negative over the last 12 months ({p['last_12m']['trades']} trades, {p['last_12m']['mean_r']:+.3f}R)")
    st = group(d[d.stacked != "-"], "stacked")
    if st.get("add to loser", {}).get("trades", 0) >= 30 and st["add to loser"]["mean_r"] < 0:
        flags.append(f"adding to a losing trade of the same setup loses ({st['add to loser']['trades']} trades, {st['add to loser']['mean_r']:+.3f}R)")
    ag = group(d, "after")
    if ag.get("after 2+ losses", {}).get("trades", 0) >= 30 and ag["after 2+ losses"]["mean_r"] < 0:
        flags.append(f"trades after 2+ losses lose ({ag['after 2+ losses']['trades']} trades, {ag['after 2+ losses']['mean_r']:+.3f}R)")
    usd = d.groupby("name").usd.sum(); pos = usd[usd > 0]
    sd = pd.DataFrame(dict(day=d.t_in.dt.normalize(), side=side_of(d))).groupby("day").side.agg(["count", "min", "max"])
    multi = list((sd["min"] == sd["max"])[sd["count"] >= 2])
    return dict(trades=int(len(d)), usd=round(float(d.usd.sum()), 0), D1_stacking=st, D2_after_last=ag, D3_D4_per_setup=per,
                D5_tail=tail(d), D5b_tail_per_10k=tail(d.assign(usd=per_10k(d))),
                D6_costs=dict(extra_spread_usd=round(float(spread_x.sum()), 0), swap_usd=round(float(swap_x.sum()), 0),
                              per_setup_r_drop={n: round(float((extra / (risk_px * d.lot * 100.0))[d.name == n].mean()), 3) for n in sorted(d.name.unique())},base_usd=round(float(d.usd.sum()), 0), extra_cost_usd=round(float(extra.sum()), 0),
                                              after_usd=round(float((d.usd - extra).sum()), 0),
                                              mean_r_drop=round(float((extra / (risk_px * d.lot * 100.0)).mean()), 4),
                                              mean_nights=round(float(nt.mean()), 2)),
                D7_concentration=dict(top_setup=str(usd.idxmax()), top_share_of_profit=round(float(usd.max() / pos.sum()), 3),
                                      share_by_setup={k: round(float(v / pos.sum()), 3) for k, v in usd.sort_values(ascending=False).items()},
                                      multi_trade_days=len(multi), same_side_share=round(float(np.mean(multi)), 3) if multi else None),
                flags=flags), d


def main(path, out_dir=None):
    sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
    import all_tf_v16 as A  # noqa: E402
    import live_gates as L  # noqa: E402
    import min_lot_v17 as ML  # noqa: E402
    import new_families as N  # noqa: E402
    import quick_exits_v15 as Q  # noqa: E402
    import stack_hours_v17 as S  # noqa: E402
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    base = Q.v15_entries(m); upper = base[~base.name.isin(Q.LOWER)]
    low = S.lower_list(m, closed, S.lower_signals(m), 2, 23); low = low[low.t_in.dt.year >= Q.FIRST]
    t = pd.concat([upper, low[upper.columns.intersection(low.columns)]], ignore_index=True).sort_values("t_in").reset_index(drop=True)
    A.lots = ML.make_lots(2.0)                                            # v1.7 after A499
    a = A.account(t, None, False, False)
    res, d = diagnose(a, m.close.resample("1D").last().dropna(), list(Q.LOWER))
    res["check_vs_min_lot_v17"] = A.score(a)["usd"]
    #--- D9 (T0071, written before its result): the same v1.7 account with every EMT M5 trade removed (one config, no search)
    b = A.account(t[t.name != "EMT M5"].reset_index(drop=True), None, False, False); sb = A.score(b); sa = A.score(a)
    res["D9_without_emt_m5"] = {k: dict(trades=x["trades"], usd=x["usd"], max_dd=x["max_dd"], worst_day=x["worst_day"],
                                         last_12m=round(float(y[(y.skip == "") & (y.t_in >= y.t_in.max() - pd.Timedelta(days=365))].usd.sum()), 0),
                                         years={int(yy): round(float(g[g.skip == ""].usd.sum()), 0) for yy, g in y.groupby(y.t_in.dt.year)})
                                for k, x, y in (("v1.7", sa, a), ("v1.7 without EMT M5", sb, b))}
    (out / "quant-mistakes-v17-2026-12-19.json").write_text(json.dumps(res, indent=1, default=str))
    keep = d[d.t_in >= "2026-09-01"][["t_in", "t_out", "name", "entry", "stop", "r", "lot", "usd"]].rename(columns={"name": "strategy"})
    keep.to_csv(out / "v17-replay-trades-2026-09-01.csv", index=False, float_format="%.4f")
    print(json.dumps(res, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
