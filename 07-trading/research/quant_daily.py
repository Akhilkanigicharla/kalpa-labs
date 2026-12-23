"""A546 daily quant brain loop: the agent team's daily research and the "setups ahead" plan (23 Dec 2026).

Runs on a free GitHub runner (gold-quant-daily.yml), never on Claude and never on the trading server. Each run is one
pass of the agent team, one job per role:
  data       latest gold hours (OANDA history + COMEX GC=F hours from Yahoo, shifted onto the spot price by the median
             gap where both exist)
  research   gold's macro drivers (US dollar index, 10-year real yield from FRED) and the next CPI / jobs / FOMC times
  regime     trend, range or wild (the same D1 volatility measure v1.9's wild-gold skip uses)
  model      the forecast model the benchmark picked (research/forecast_bench.py); if none passed, the walk-forward
             LightGBM, labelled "no proven edge"
  planner    the next 7 setups: where v1.9's own setups would trigger (Donchian H4/H1/M30 breakouts, prior-day high/low,
             H1 EMA20 pull-backs), each with the chance price gets there within 24 h, the forecast's side, the level that
             cancels it and the confirmations it needs (4H EMA50 side, room to the next liquidity)
  replan     scores yesterday's plan against what price did (reached / cancelled / not reached) and keeps a running
             scorecard: this is the forward test
  judge      reads the latest walk-forward results; a change is proposed for the demo ONLY if it beat v1.9 out of
             sample with no bigger worst drop and passed the luck test. Every proposal and verdict is logged.
The plan changes no order, preset or account. Research only, not investment advice.
Usage (from 07-trading): python3 research/quant_daily.py --hist /tmp/oanda_m1.parquet --recent /tmp/gc_1h.csv \
    --macro /tmp/macro.csv --out reports/quant-daily"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import forecast_bench as FB  # noqa: E402

N_SETUPS = 7
WILD = 1.5                                   # v1.9 inp_WildGoldCut
WILD_SETUPS = ("Donchian H1", "Pullback M15")


# ------------------------------------------------------------------ data agent
def ohlc(df: pd.DataFrame, rule: str) -> pd.DataFrame:
    return df.resample(rule, label="left", closed="left").agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                                                              close=("close", "last")).dropna()


def load_hours(hist: str | None, recent: str | None) -> tuple[pd.DataFrame, dict]:
    parts, info = [], {}
    if hist and Path(hist).exists():
        h = FB.hourly(hist); parts.append(h); info["history_to"] = str(h.index.max())
    if recent and Path(recent).exists():
        r = pd.read_csv(recent, index_col=0, parse_dates=True)
        r.columns = [c.lower() for c in r.columns]; r.index = pd.to_datetime(r.index, utc=True).tz_localize(None)
        r = r[["open", "high", "low", "close"]].dropna()
        gap = 0.0
        if parts:
            both = parts[0].close.reindex(r.index).dropna()
            if len(both) >= 24:
                gap = float((r.close.reindex(both.index) - both).median())
        r = r - gap; info["futures_spot_gap_usd"] = round(gap, 2); info["recent_to"] = str(r.index.max())
        parts.append(r if not parts else r[r.index > parts[0].index.max()])
    if not parts:
        raise SystemExit("no price data")
    h = pd.concat(parts).sort_index(); h = h[~h.index.duplicated()]
    info["hours"] = int(len(h)); info["last_hour"] = str(h.index.max())
    return h, info


# ------------------------------------------------------------------ research agent
def macro_now(macro: str | None) -> dict:
    if not macro or not Path(macro).exists():
        return {"available": False}
    d = pd.read_csv(macro, parse_dates=["date"]).set_index("date").sort_index().ffill().dropna()
    if len(d) < 25:
        return {"available": False}
    last = d.index.max()
    return dict(available=True, as_of=str(last.date()), dollar_index=round(float(d.dxy.iloc[-1]), 2),
                dollar_5d_pct=round(float((d.dxy.iloc[-1] / d.dxy.iloc[-6] - 1) * 100), 2),
                real_yield_10y=round(float(d.ry.iloc[-1]), 2), real_yield_5d_change=round(float(d.ry.iloc[-1] - d.ry.iloc[-6]), 2),
                gold_reading=("headwind" if (d.dxy.iloc[-1] > d.dxy.iloc[-6] and d.ry.iloc[-1] > d.ry.iloc[-6]) else
                              "tailwind" if (d.dxy.iloc[-1] < d.dxy.iloc[-6] and d.ry.iloc[-1] < d.ry.iloc[-6]) else "mixed"))


def events_ahead(now: pd.Timestamp, events_json: str | None, hours: int = 48) -> list:
    """Dated events from research/events.json (two sources each) plus US payrolls by rule (first Friday, 08:30 New York)."""
    out = []
    if events_json and Path(events_json).exists():
        ev = json.loads(Path(events_json).read_text()); items = ev if isinstance(ev, list) else ev.get("events", [])
        for e in items:
            raw = e.get("time_utc") or e.get("time") or e.get("date")
            if not raw:
                continue
            t = pd.Timestamp(raw); t = t.tz_convert("UTC").tz_localize(None) if t.tzinfo else t
            if now.normalize() <= t <= now + pd.Timedelta(hours=hours):
                out.append(dict(time_utc=str(t), name=e.get("name") or "event"))
    for p in pd.period_range(now - pd.Timedelta(days=31), now + pd.Timedelta(days=31), freq="M"):
        fri = next(d for d in pd.date_range(p.start_time, p.end_time) if d.dayofweek == 4)
        t = pd.Timestamp(f"{fri.date()} 08:30", tz="America/New_York").tz_convert("UTC").tz_localize(None)
        if now <= t <= now + pd.Timedelta(hours=hours):
            out.append(dict(time_utc=str(t), name="US jobs report (payrolls)"))
    return sorted(out, key=lambda x: x["time_utc"])


# ------------------------------------------------------------------ regime agent
def atr(b: pd.DataFrame, n=14) -> pd.Series:
    pc = b.close.shift()
    return pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1).rolling(n).mean()


def regime(h: pd.DataFrame) -> dict:
    d = ohlc(h, "1D"); a = atr(d); vr = float(a.iloc[-1] / a.rolling(100, min_periods=60).median().iloc[-1])
    b4 = ohlc(h, "4h"); e20 = b4.close.ewm(span=20, adjust=False).mean(); e50 = b4.close.ewm(span=50, adjust=False).mean(); a4 = atr(b4)
    strength = float((e20.iloc[-1] - e50.iloc[-1]) / a4.iloc[-1])
    kind = "wild" if vr > WILD else ("trend up" if strength > 1 else "trend down" if strength < -1 else "range")
    return dict(kind=kind, d1_volatility_vs_100d=round(vr, 2), h4_trend_strength=round(strength, 2),
                h4_ema50_side=int(np.sign(b4.close.iloc[-1] - e50.iloc[-1])),
                wild_gold_skip_on=bool(vr > WILD))


# ------------------------------------------------------------------ model agent
def p_up_24h(h: pd.DataFrame, bench: dict | None, brain: dict | None = None) -> dict:
    """P(gold higher in 24 h) from the last closed hour."""
    X = FB.features(h); c = h.close.values; y = (np.r_[c[24:], [np.nan] * 24] > c).astype(float); y[-24:] = np.nan
    tr = np.arange(250, len(h) - 24); tr = tr[~np.isnan(y[tr])][-60000:]
    try:
        import lightgbm as lgb
        md = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=300, subsample=0.8, subsample_freq=1,
                                colsample_bytree=0.8, random_state=0, deterministic=True, force_row_wise=True, verbose=-1)
        md.fit(X.values[tr], y[tr].astype(int)); p = float(md.predict_proba(X.values[-1:])[:, 1][0]); used = "LightGBM (walk-forward refit today)"
    except ImportError:
        p = float(np.nanmean(y[tr][-2000:])); used = "base rate (LightGBM not installed)"
    edge = bool(bench and bench.get("any_passes"))
    gate = bool(brain and any(w.startswith("g") for w in brain.get("verdict", {}).get("winners", [])))
    if edge:
        note = "a benchmark model passed: " + str(bench["best"]["model"])
    elif gate:
        note = ("on its own it does not call gold's direction better than a coin flip after costs, but as a filter on v1.9's "
                "trades (skip a trade it gives under 40%) it passed the walk-forward test")
    else:
        note = "no model beat a coin flip after costs in the benchmark: treat this probability as a weak hint"
    return dict(p_up=round(p, 3), model=used, proven_edge=edge, passed_as_trade_filter=gate, note=note)


# ------------------------------------------------------------------ planner agent
def touch_table(h: pd.DataFrame, years: int = 3) -> pd.DataFrame:
    """Share of hours from which price reached +d / -d x H1 ATR within the next 24 hours (last `years` years)."""
    h = h[h.index >= h.index.max() - pd.DateOffset(years=years)]; a = atr(h).values; c = h.close.values
    hi = pd.Series(h.high.values[::-1]).rolling(24, min_periods=24).max().values[::-1]; lo = pd.Series(h.low.values[::-1]).rolling(24, min_periods=24).min().values[::-1]
    up = (np.r_[hi[1:], np.nan] - c) / a; dn = (c - np.r_[lo[1:], np.nan]) / a; rows = []
    for d in (0.25, 0.5, 1, 1.5, 2, 3, 4, 6):
        ok = ~np.isnan(up) & ~np.isnan(a)
        rows.append(dict(d=d, p_up=float((up[ok] >= d).mean()), p_dn=float((dn[ok] >= d).mean())))
    return pd.DataFrame(rows)


def p_touch(tab, d_atr, side):
    col = "p_up" if side > 0 else "p_dn"
    return float(np.interp(d_atr, tab.d.values, tab[col].values, left=tab[col].iloc[0], right=0.0))


def candidates(h: pd.DataFrame) -> list:
    m30, h1, h4, d1 = ohlc(h, "30min"), h, ohlc(h, "4h"), ohlc(h, "1D")
    px = float(h.close.iloc[-1]); a1 = float(atr(h1).iloc[-1]); out = []
    for nm, b, n in (("Donchian H4", h4, 20), ("Donchian H1", h1, 20), ("Donchian M30", m30, 20)):
        hh, ll = float(b.high.iloc[-n:].max()), float(b.low.iloc[-n:].min())
        out.append(dict(setup=nm, side=1, trigger=hh, cancel=ll, kind="breakout above the channel"))
        out.append(dict(setup=nm, side=-1, trigger=ll, cancel=hh, kind="breakout below the channel"))
    pdh, pdl = float(d1.high.iloc[-2]), float(d1.low.iloc[-2])
    out.append(dict(setup="Prior-day high/low", side=1, trigger=pdh, cancel=pdl, kind="break of yesterday's high"))
    out.append(dict(setup="Prior-day high/low", side=-1, trigger=pdl, cancel=pdh, kind="break of yesterday's low"))
    w1 = ohlc(h, "W-FRI")
    if len(w1) >= 2:
        pwh, pwl = float(w1.high.iloc[-2]), float(w1.low.iloc[-2])
        out.append(dict(setup="Prior-week high/low", side=1, trigger=pwh, cancel=pwl, kind="break of last week's high"))
        out.append(dict(setup="Prior-week high/low", side=-1, trigger=pwl, cancel=pwh, kind="break of last week's low"))
    import topdown_features as TF
    hv, lv = h1.high.values, h1.low.values; sh, sl = TF.swings(hv, lv); nxh = TF.next_beyond(hv, True); nxl = TF.next_beyond(lv, False)
    c = len(h1) - 1; ish = np.flatnonzero(sh); isl = np.flatnonzero(sl)
    ups = sorted(hv[i] for i in ish if i >= c - 300 and i + TF.N_SW <= c and nxh[i] > c and hv[i] > px)[:2]
    dns = sorted((lv[i] for i in isl if i >= c - 300 and i + TF.N_SW <= c and nxl[i] > c and lv[i] < px), reverse=True)[:2]
    for lv_ in ups:
        out.append(dict(setup="H1 liquidity (untaken swing high)", side=1, trigger=float(lv_), cancel=float(px - 2 * a1), kind="run through resting buy stops"))
    for lv_ in dns:
        out.append(dict(setup="H1 liquidity (untaken swing low)", side=-1, trigger=float(lv_), cancel=float(px + 2 * a1), kind="run through resting sell stops"))
    e20 = float(h1.close.ewm(span=20, adjust=False).mean().iloc[-1]); e50 = float(h1.close.ewm(span=50, adjust=False).mean().iloc[-1])
    if e20 > e50:
        out.append(dict(setup="Pullback M15", side=1, trigger=e20, cancel=e50 - a1, kind="pull-back to the H1 EMA20 in an up-trend"))
    else:
        out.append(dict(setup="Pullback M15", side=-1, trigger=e20, cancel=e50 + a1, kind="pull-back to the H1 EMA20 in a down-trend"))
    for o in out:
        o["distance_atr"] = round(abs(o["trigger"] - px) / a1, 2)
        o["direction_to_reach"] = 1 if o["trigger"] > px else -1
    return out


def plan(h: pd.DataFrame, reg: dict, fc: dict, macro: dict) -> list:
    tab = touch_table(h); px = float(h.close.iloc[-1]); rows = []
    for o in candidates(h):
        if (o["side"] > 0 and px <= o["cancel"]) or (o["side"] < 0 and px >= o["cancel"]):
            continue                                                            # already cancelled before it starts
        if o["setup"].startswith("Pullback") and (px - o["trigger"]) * o["side"] < 0:
            continue                                                            # price is past the pull-back level: no pull-back to wait for
        pt = p_touch(tab, o["distance_atr"], o["direction_to_reach"])
        p_side = fc["p_up"] if o["side"] > 0 else 1 - fc["p_up"]
        conf = []
        if reg["h4_ema50_side"] == o["side"]:
            conf.append("4H EMA50 agrees")
        if reg["kind"].startswith("trend") and (reg["h4_trend_strength"] > 0) == (o["side"] > 0):
            conf.append("4H trend agrees")
        if macro.get("available") and ((macro["gold_reading"] == "tailwind" and o["side"] > 0) or (macro["gold_reading"] == "headwind" and o["side"] < 0)):
            conf.append("dollar and real yields agree")
        allowed = not (reg["wild_gold_skip_on"] and o["setup"] in WILD_SETUPS)
        rows.append(dict(o, trigger=round(o["trigger"], 2), skip_by_forecast_gate=bool(p_side < 0.40), cancel=round(o["cancel"], 2), p_reach_24h=round(pt, 3),
                         p_side_24h=round(p_side, 3), confirmations=conf, allowed_by_v19=allowed,
                         score=round(pt * p_side * (1 + 0.25 * len(conf)) * (1.0 if allowed else 0.0), 4)))
    merged = {}
    for r in sorted(rows, key=lambda r: -r["score"]):                       # one scenario per side and level
        key = (r["side"], r["trigger"])
        if key in merged:
            merged[key]["setup"] += " + " + r["setup"]; merged[key]["allowed_by_v19"] |= r["allowed_by_v19"]
        else:
            merged[key] = dict(r)
    rows = sorted(merged.values(), key=lambda r: -r["score"])[:N_SETUPS]
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    return rows


# ------------------------------------------------------------------ replan agent (forward test)
def score_plan(plan_: dict, h: pd.DataFrame) -> dict:
    t0 = pd.Timestamp(plan_["made_at_utc"]); later = h[(h.index >= t0) & (h.index < t0 + pd.Timedelta("24h"))]; res = []
    for s in plan_["setups"]:
        up = s["direction_to_reach"] > 0; status = "not reached"
        for _, b in later.iterrows():
            hit = b.high >= s["trigger"] if up else b.low <= s["trigger"]
            cancel = b.low <= s["cancel"] if s["side"] > 0 else b.high >= s["cancel"]
            if cancel and not hit:
                status = "cancelled"; break
            if hit:
                status = "reached"; break
        res.append(dict(rank=s["rank"], setup=s["setup"], side=s["side"], predicted=s["p_reach_24h"], status=status))
    return dict(plan_made=plan_["made_at_utc"], setups=res, reached=sum(r["status"] == "reached" for r in res),
                predicted_reached=round(sum(r["predicted"] for r in res), 2), n=len(res))


def score_due(plans_dir: Path, h: pd.DataFrame, done: set) -> list:
    """Score every saved plan whose 24 hours are fully inside the price data and that was not scored before."""
    out = []; last = h.index.max() + pd.Timedelta("1h")
    for f in sorted(plans_dir.glob("*.json")):
        p_ = json.loads(f.read_text())
        if p_["made_at_utc"] in done or pd.Timestamp(p_["made_at_utc"]) + pd.Timedelta("24h") > last:
            continue
        out.append(score_plan(p_, h))
    return out


# ------------------------------------------------------------------ judge agent
def judge(brain: dict | None, bench: dict | None) -> dict:
    out = dict(rule="a change reaches the demo only if it beats v1.9 out of sample at double costs, with no bigger worst drop, "
                    "better in 2 of 3 blocks and the luck test passed")
    if brain:
        w = brain.get("verdict", {}).get("winners", [])
        out["brain_winners"] = w; out["proposal"] = ("switch the demo to " + w[0]) if w else "keep v1.9 on the demo"
    else:
        out["proposal"] = "keep v1.9 on the demo (no new results)"
    if bench:
        out["forecast_model_passes"] = bool(bench.get("any_passes"))
    return out


def run(args) -> dict:
    h, info = load_hours(args.hist, args.recent)
    bench = json.loads(Path(args.bench).read_text()) if args.bench and Path(args.bench).exists() else None
    brain = json.loads(Path(args.brain).read_text()) if args.brain and Path(args.brain).exists() else None
    now = h.index.max() + pd.Timedelta("1h")
    reg = regime(h); mac = macro_now(args.macro); fc = p_up_24h(h, bench, brain)
    out_dir = Path(args.out); out_dir.mkdir(parents=True, exist_ok=True); plans_dir = out_dir / "plans"; plans_dir.mkdir(exist_ok=True)
    card_path = out_dir / "scorecard.json"; card = json.loads(card_path.read_text()) if card_path.exists() else dict(days=[], reached=0, predicted=0.0, n=0)
    scored = score_due(plans_dir, h, {d["plan_made"] for d in card["days"]})
    for y in scored:
        card["days"].append(dict(plan_made=y["plan_made"], reached=y["reached"], predicted=y["predicted_reached"], n=y["n"]))
        card["reached"] += y["reached"]; card["predicted"] = round(card["predicted"] + y["predicted_reached"], 2); card["n"] += y["n"]
    rep = dict(made_at_utc=str(now), data=info, price=round(float(h.close.iloc[-1]), 2), regime=reg, macro=mac,
               events_next_48h=events_ahead(now, args.events), forecast=fc, setups=plan(h, reg, fc, mac),
               yesterday=scored[-1] if scored else None, judge=judge(brain, bench),
               scorecard=dict(plans_scored=len(card["days"]), setups_scored=card["n"], reached=card["reached"], predicted_reached=card["predicted"]))
    (plans_dir / f"{now.strftime('%Y-%m-%dT%H')}.json").write_text(json.dumps(dict(made_at_utc=rep["made_at_utc"], setups=rep["setups"]), indent=1, default=str))
    day = str(now.date())
    (out_dir / f"{day}.json").write_text(json.dumps(rep, indent=1, default=str)); (out_dir / "latest.json").write_text(json.dumps(rep, indent=1, default=str))
    card_path.write_text(json.dumps(card, indent=1)); (out_dir / f"{day}.md").write_text(markdown(rep))
    with open(out_dir / "proposals.csv", "a") as f:
        f.write(f"{rep['made_at_utc']},{rep['judge']['proposal']}\n")
    return rep


def markdown(r: dict) -> str:
    L_ = [f"# Gold plan for the next 24 hours (made {r['made_at_utc']} UTC, price ${r['price']:,.2f})", "",
          f"Regime: {r['regime']['kind']} (D1 volatility {r['regime']['d1_volatility_vs_100d']}x normal; wild-gold skip "
          f"{'on' if r['regime']['wild_gold_skip_on'] else 'off'}).",
          f"Forecast: {round(r['forecast']['p_up'] * 100)}% chance gold is higher in 24 h ({r['forecast']['model']}); {r['forecast']['note']}."]
    if r["macro"].get("available"):
        m = r["macro"]; L_.append(f"Macro ({m['as_of']}): dollar index {m['dollar_index']} ({m['dollar_5d_pct']:+}% in 5 days), 10-year real yield "
                                 f"{m['real_yield_10y']}% ({m['real_yield_5d_change']:+} in 5 days): {m['gold_reading']} for gold.")
    if r["events_next_48h"]:
        L_.append("News in the next 48 h: " + "; ".join(f"{e['name']} {e['time_utc']}" for e in r["events_next_48h"]) + " (the bot pauses around these).")
    L_ += ["", "| # | Setup | Side | Trigger | Cancel if | Chance to reach in 24 h | Forecast agrees | Confirmations |", "|---|---|---|---|---|---|---|---|"]
    for s in r["setups"]:
        L_.append(f"| {s['rank']} | {s['setup']} ({s['kind']}) | {'buy' if s['side'] > 0 else 'sell'} | {s['trigger']:,.2f} | {s['cancel']:,.2f} | "
                  f"{round(s['p_reach_24h'] * 100)}% | {round(s['p_side_24h'] * 100)}%{' (gate skips)' if s.get('skip_by_forecast_gate') else ''} | {', '.join(s['confirmations']) or 'none'} |")
    y = r.get("yesterday")
    if y and "n" in y:
        L_ += ["", f"The plan made {y['plan_made']} UTC: {y['reached']} of {y['n']} setups reached in its 24 hours (it expected {y['predicted_reached']})."]
    sc = r.get("scorecard") or {}
    if sc.get("plans_scored"):
        L_.append(f"Forward test so far: {sc['plans_scored']} plans, {sc['reached']} of {sc['setups_scored']} setups reached (expected {sc['predicted_reached']}).")
    L_ += ["", f"Judge: {r['judge']['proposal']}.", "", "Plan only: it places no order and changes nothing on the demo. Not investment advice."]
    return "\n".join(L_) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    for a in ("hist", "recent", "macro", "events", "bench", "brain"):
        ap.add_argument(f"--{a}")
    ap.add_argument("--out", default=str(HERE.parent / "reports" / "quant-daily"))
    rep = run(ap.parse_args(argv)); print(json.dumps({k: rep[k] for k in ("made_at_utc", "price", "regime", "forecast", "judge")}, default=str))
    print(markdown(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
