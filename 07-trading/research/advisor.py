"""A556: R&D advisory desk in SHADOW mode (23 Dec 2026, Akhil: "the r&d agent team work always enhancing and analyzing how
brain taking trades and help them to take best decision as advisory").

For every trade the demo bot (v1.9) opened since 22 Dec 11:52 server time, four advisers give advice from what was known
at the moment of entry (closed hours only), and the desk scores whether that advice would have helped. Nothing is sent to
the bot: until an adviser passes the backtest and forward-test gate it only watches.
  forecast   the A553 LightGBM P(gold higher in 24 h), refitted each day on earlier hours only: skip under 40% for the
             trade's direction (the rule that passed the A553 walk-forward), size down under 45%, else take
  top-down   4-hour EMA50 side (the reel's "4H: what's the direction?"): with the trade take, against it size down
  regime     daily ATR14 / its 100-day median: above 1.5 size down, above 1.2 take quick profit at 1R, else take
  quick      no clear forecast (45-55%): take quick profit at 1R, else let it run
Scoring, in R against what the bot did: take 0, skip -R, size down -R/2, quick profit (1 - R) if price reached +1R before
the trade closed, else 0. Adviser weights start at 1 and are multiplied by exp(0.5 x score) after each trade (scores
clipped to +-2), so the desk listens more to advisers that helped. The desk's own advice is the weighted vote before the
update. Entry and +1R are read from COMEX futures 5-minute bars (Yahoo GC=F), which move with spot within a trade.
Usage (from 07-trading): python3 research/advisor.py DEMO.log GC_1H.csv GC_5M.csv OUT_DIR
Read-only: never touches the account. Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import demo_vs_replay as DV  # noqa: E402
import forecast_bench as FB  # noqa: E402

START = DV.VERSIONS["v1.9"]["start"]                      # server time (UTC+2)
SERVER_UTC = pd.Timedelta(hours=2)
ADVISERS = ("forecast", "top-down", "regime", "quick")
ETA, CLIP = 0.5, 2.0


def trades_from_log(text: str) -> pd.DataFrame:
    """Opens paired with closes per setup, oldest first. Times in UTC."""
    ev = DV.parse(text, START); opens = {}; rows = []
    allev = sorted([("open", e) for e in ev["open"]] + [("close", e) for e in ev["close"]], key=lambda x: x[1]["t"])
    for kind, e in allev:
        s = e["s"].strip()
        if kind == "open":
            opens.setdefault(s, []).append(e)
        elif opens.get(s):
            o = opens[s].pop(0); r = float(e["r"]); pnl = float(e["pnl"]); lot = float(o["lot"])
            dist = abs(pnl / r) / (lot * 100.0) if r and lot else np.nan
            rows.append(dict(setup=s, side=1 if o["side"] == "BUY" else -1, t_in=o["t"] - SERVER_UTC, t_out=e["t"] - SERVER_UTC,
                             lot=lot, pnl=pnl, r=r, dist=dist))
    still = sum(len(v) for v in opens.values())
    skips = dict(ml_skip=sum(1 for e in ev["ml"] if e["d"] == "skip"), min_lot=len(ev["minlot"]), room=len(ev["room"]), still_open=still)
    return pd.DataFrame(rows), skips


def read_bars(csv) -> pd.DataFrame:
    r = pd.read_csv(csv, index_col=0, parse_dates=True)
    r.columns = [str(c).lower() for c in r.columns]; r.index = pd.to_datetime(r.index, utc=True).tz_localize(None)
    return r[["open", "high", "low", "close"]].apply(pd.to_numeric, errors="coerce").dropna()


def p_up_by_day(h: pd.DataFrame, days) -> dict:
    """Walk-forward: for each trade day, a LightGBM fitted on hours that closed before that day, applied to each hour."""
    try:
        import lightgbm as lgb
    except ImportError:                                   # no model: the forecast and quick advisers stay silent
        return {}
    X = FB.features(h); c = h.close.values; y = (np.r_[c[24:], [np.nan] * 24] > c).astype(float); y[-24:] = np.nan
    known = h.index + pd.Timedelta("1h"); out = {}
    for d in sorted(set(days)):
        tr = np.flatnonzero((known + pd.Timedelta("24h") <= d) & ~np.isnan(y)); tr = tr[tr >= 250]
        if len(tr) < 2000:
            continue
        md = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=300, subsample=0.8, subsample_freq=1,
                                colsample_bytree=0.8, random_state=0, deterministic=True, force_row_wise=True, verbose=-1)
        md.fit(X.values[tr], y[tr].astype(int)); out[d] = (md, X)
    return out


def advise(t: pd.Series, h: pd.DataFrame, models: dict) -> dict:
    known = h.index + pd.Timedelta("1h"); i = int(np.searchsorted(known.values, np.datetime64(t.t_in), "right")) - 1
    adv = {}
    fit = models.get(t.t_in.normalize())
    if fit is not None and i >= 0:
        md, X = fit; p = float(md.predict_proba(X.values[i:i + 1])[:, 1][0]); pd_ = p if t.side > 0 else 1 - p
        adv["forecast"] = ("skip" if pd_ < 0.40 else "size down" if pd_ < 0.45 else "take", round(abs(pd_ - 0.5) * 2, 2),
                           f"forecast gives this direction {pd_:.0%}")
        adv["quick"] = ("quick profit", 0.5, "no clear forecast (45-55%)") if 0.45 <= pd_ <= 0.55 else ("take", 0.5, "forecast clear")
    hh = h.iloc[: i + 1]
    if len(hh) > 400:
        h4 = hh.resample("4h").agg(close=("close", "last")).dropna(); ema = h4.close.ewm(span=50, adjust=False).mean()
        up = bool(h4.close.iloc[-1] > ema.iloc[-1]); agree = up == (t.side > 0)
        adv["top-down"] = ("take" if agree else "size down", 0.6, "4H EMA50 " + ("with" if agree else "against") + " the trade")
        d1 = hh.resample("1D").agg(high=("high", "max"), low=("low", "min"), close=("close", "last")).dropna()
        tr_ = pd.concat([d1.high - d1.low, (d1.high - d1.close.shift()).abs(), (d1.low - d1.close.shift()).abs()], axis=1).max(axis=1)
        a = tr_.rolling(14).mean(); ratio = float(a.iloc[-1] / a.rolling(100).median().iloc[-1]) if len(d1) > 120 else np.nan
        adv["regime"] = (("size down" if ratio > 1.5 else "quick profit" if ratio > 1.2 else "take"), 0.5, f"daily range {ratio:.2f}x usual")
    return adv


def reached_1r(t: pd.Series, m5: pd.DataFrame) -> bool | None:
    w = m5[(m5.index >= t.t_in.floor("5min")) & (m5.index < t.t_out)]
    if not len(w) or not np.isfinite(t.dist):
        return None
    e = float(w.open.iloc[0])
    return bool((w.high.max() >= e + t.dist) if t.side > 0 else (w.low.min() <= e - t.dist))


def score(action: str, r: float, hit: bool | None) -> float:
    return {"take": 0.0, "skip": -r, "size down": -r / 2}.get(action, (1.0 - r) if hit else 0.0)


def run(log_text: str, h: pd.DataFrame, m5: pd.DataFrame) -> dict:
    tr, skips = trades_from_log(log_text)
    res = dict(trades=int(len(tr)), bot_skips=skips, advisers={a: dict(n=0, helped=0, hurt=0, score_r=0.0, weight=1.0) for a in ADVISERS},
               desk=dict(n=0, helped=0, hurt=0, score_r=0.0), rows=[])
    if not len(tr):
        return res
    models = p_up_by_day(h, tr.t_in.dt.normalize())
    w = {a: 1.0 for a in ADVISERS}
    for _, t in tr.sort_values("t_in").iterrows():
        adv = advise(t, h, models); hit = reached_1r(t, m5); votes = {}
        for a, (act, conf, why) in adv.items():
            votes[act] = votes.get(act, 0.0) + w[a] * conf
        desk = max(votes, key=votes.get) if votes else "take"
        row = dict(t_in=str(t.t_in), setup=t.setup, side="buy" if t.side > 0 else "sell", r=t.r, reached_1r=hit, desk=desk,
                   advice={a: dict(action=v[0], confidence=v[1], reason=v[2], score_r=round(score(v[0], t.r, hit), 3)) for a, v in adv.items()})
        for a, v in row["advice"].items():
            s = v["score_r"]; st = res["advisers"][a]; st["n"] += 1; st["score_r"] = round(st["score_r"] + s, 3)
            st["helped"] += s > 0; st["hurt"] += s < 0; w[a] *= float(np.exp(ETA * np.clip(s, -CLIP, CLIP)))
        ds = score(desk, t.r, hit); d = res["desk"]; d["n"] += 1; d["score_r"] = round(d["score_r"] + ds, 3); d["helped"] += ds > 0; d["hurt"] += ds < 0
        row["desk_score_r"] = round(ds, 3); res["rows"].append(row)
    tot = sum(w.values())
    for a in ADVISERS:
        res["advisers"][a]["weight"] = round(w[a] / tot * len(ADVISERS), 3)
    return res


def markdown(res: dict) -> str:
    out = ["## R&D advisory desk (shadow: advice is scored, never sent to the bot)", "",
           f"Trades closed since v1.9 started: {res['trades']}. Bot's own skips: {res['bot_skips']}.", ""]
    d = res["desk"]; out.append(f"Desk: helped on {d['helped']}, hurt on {d['hurt']} of {d['n']} trades; net {d['score_r']:+.2f} R vs the bot.")
    for a, s in res["advisers"].items():
        out.append(f"- {a}: helped {s['helped']}, hurt {s['hurt']} of {s['n']}; net {s['score_r']:+.2f} R; weight {s['weight']}")
    out += ["", "Last trades:"]
    for r in res["rows"][-8:]:
        out.append(f"- {r['t_in'][:16]} UTC {r['setup']} {r['side']}: bot {r['r']:+.2f} R; desk said {r['desk']} ({r['desk_score_r']:+.2f} R)")
    return "\n".join(out) + "\n"


def main(argv):
    log, h1, m5c, out = argv[:4]
    h = read_bars(h1); m5 = read_bars(m5c)
    res = run(Path(log).read_text(errors="ignore"), h, m5)
    o = Path(out); o.mkdir(parents=True, exist_ok=True)
    (o / "advisor.json").write_text(json.dumps(res, indent=1, default=str)); (o / "advisor.md").write_text(markdown(res))
    print("DESK", json.dumps(res["desk"]), "ADVISERS", json.dumps(res["advisers"]), "SKIPS", json.dumps(res["bot_skips"]), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
