"""A430: better exits for release v1.0 (session brain). Every trade walked again minute by minute with the same costs.

Rules: research/validation/exits-2026-12-06.md section 0 (committed before results, 47af8ae).
Usage (from 07-trading): python3 research/exits.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))

ALL = HERE / "validation" / "all-timeframes-brain-trades-2009-2026.csv"
OUT = HERE.parent / "reports" / "exits-2026-12-06.json"
SESSION = ("12h buy", "Donchian H4", "News drift")
TF = {"12h buy": "12h", "Donchian H4": "4h", "News drift": "1h"}
SPREAD, ATR_N, K_ATR, HOLD_DAYS, OPEN_CAP = 0.20, 22, 3.0, 30, 2.0
FIRST, SPLIT, RECENT = "2010-01-01", "2018-01-01", "2024-12-05"
RULES = ("half off at +1R", "breakeven at +1R", "chandelier trail", "let the 12h buy run")


def trail_table(m: pd.DataFrame, tf: str) -> tuple[np.ndarray, np.ndarray]:
    """For every completed bar of `tf`: the M1 index from which it is known (its close) and its ATR(22)."""
    b = m.resample(tf).agg({"high": "max", "low": "min", "close": "last"}).dropna()
    pc = b.close.shift(); tr = np.maximum(b.high - b.low, np.maximum((b.high - pc).abs(), (b.low - pc).abs()))
    atr = tr.rolling(ATR_N).mean().values; ends = b.index + pd.Timedelta(tf)
    return np.searchsorted(m.index.values, ends.values, side="left"), atr


def walk(o, h, l, i, x, long, en, st, exit_px, rule, tidx=None, tatr=None, time_exit=False):
    """Returns (r, exit index). Minutes i..x-1 are walked; at x the trade ends at exit_px (or at the open of x if time_exit)."""
    risk = en - st if long else st - en; stop = st; done = 0.0; got = 0.0; trig = False
    k = 0 if tidx is None else int(np.searchsorted(tidx, i, side="right")); hh, ll = -np.inf, np.inf
    for j in range(i, x):
        if tidx is not None:
            while k < len(tidx) and tidx[k] <= j:                           # a chart bar has closed: tighten the trail
                if tidx[k] > i and np.isfinite(tatr[k]):
                    stop = max(stop, hh - K_ATR * tatr[k]) if long else min(stop, ll + K_ATR * tatr[k])
                k += 1
        hit = (l[j] <= stop) if long else (h[j] + SPREAD >= stop)
        if hit:
            px = (min(stop, o[j]) if long else max(stop, o[j] + SPREAD)) if j > i else stop
            return got + (1 - done) * ((px - en) if long else (en - px)) / risk, j
        hh, ll = max(hh, h[j]), min(ll, l[j])
        if rule in ("half off at +1R", "breakeven at +1R") and not trig and ((h[j] >= en + risk) if long else (l[j] + SPREAD <= en - risk)):
            trig = True; stop = en
            if rule == "half off at +1R":
                done, got = 0.5, 0.5
    px = (o[x] if long else o[x] + SPREAD) if time_exit else exit_px
    return got + (1 - done) * ((px - en) if long else (en - px)) / risk, x


def rewalk(m: pd.DataFrame, t: pd.DataFrame, rule: str | None, m5: pd.DataFrame | None = None) -> pd.DataFrame:
    """News drift trades were simulated on the broker's 5-minute feed (A407), the others on M1: each is walked on its own data."""
    feeds = {k: (m5 if (k == "News drift" and m5 is not None) else m) for k in TF}
    arr = {k: (f.open.values, f.high.values, f.low.values, f.index.values) for k, f in feeds.items()}; tables = {k: trail_table(feeds[k], v) for k, v in TF.items()}
    out = []; busy = np.datetime64("1900-01-01")
    for r in t.itertuples():
        o, h, l, idx = arr[r.strategy]
        long = r.side == "buy"; i = int(np.searchsorted(idx, np.datetime64(r.t_in))); x = int(np.searchsorted(idx, np.datetime64(r.t_out)))
        ex = r.entry + r.usd_001 if long else r.entry - r.usd_001; ti, ta = tables[r.strategy] if rule in ("chandelier trail", "let the 12h buy run") else (None, None)
        if rule == "let the 12h buy run" and r.strategy != "12h buy":
            ti, ta = None, None
        if rule == "let the 12h buy run" and r.strategy == "12h buy":
            if np.datetime64(r.t_in) < busy:
                continue
            x = min(int(np.searchsorted(idx, np.datetime64(r.t_in) + np.timedelta64(HOLD_DAYS, "D"))), len(o) - 1)
            rr, j = walk(o, h, l, i, x, long, r.entry, r.stop, np.nan, None, ti, ta, time_exit=True); busy = idx[j]
        else:
            rr, j = walk(o, h, l, i, x, long, r.entry, r.stop, ex, rule, ti, ta)
        risk = abs(r.entry - r.stop); rr1 = rr
        if rule == "half off at +1R":                                       # one 0.01 lot cannot be halved: breakeven only
            rr1, _ = walk(o, h, l, i, x, long, r.entry, r.stop, ex, "breakeven at +1R")
        out.append(dict(strategy=r.strategy, w=1.0, t_in=r.t_in, t_out=pd.Timestamp(idx[j]), side=r.side, entry=r.entry, stop=r.stop,
                        usd_001=rr * risk, usd_001_one=rr1 * risk, r=rr))
    return pd.DataFrame(out)


def funded(t: pd.DataFrame, size: float, risk: float) -> dict:
    import e8_account as E
    import e8_funded as F
    ar = F.arrays(t); one = t.sort_values("t_in").usd_001_one.values; st = [int(x.timestamp()) for x in E.starts(pd.DatetimeIndex(t.t_in), FIRST, F.LAST)]
    rows = pd.DataFrame([F.simulate(*ar[:4], s0, size, risk, ar[4], False, 0.04, open_cap_pct=OPEN_CAP, usd_001_one=one) for s0 in st]); return F.tally(rows, size)


def summary(t: pd.DataFrame) -> dict:
    import brain_v7 as B7
    yr = lambda a, b: round(float(t.r[(t.t_in >= a) & (t.t_in < b)].sum()) / ((pd.Timestamp(b) - pd.Timestamp(a)).days / 365.25), 2)
    return dict(B7.wsummary(t), r_year_first_half=yr("2009-01-01", SPLIT), r_year_second_half=yr(SPLIT, "2026-12-05"), r_last_two_years=round(float(t.r[t.t_in >= RECENT].sum()), 2),
                f100k_050=funded(t, 100_000.0, 0.50), f10k_030=funded(t, 10_000.0, 0.30))


def main(path):
    import live_gates as L
    m = L.load(path); t = pd.read_csv(ALL, parse_dates=["t_in", "t_out"]); t = t[t.strategy.isin(SESSION)].sort_values("t_in").reset_index(drop=True)
    import forecast_brain as FB
    m5 = FB.load5(sys.argv[2] if len(sys.argv) > 2 else "/tmp/mq/5m"); globals()["_M5"] = m5
    base = rewalk(m, t, None, m5); res = dict(reproduce_max_diff=round(float((base.r - t.r).abs().max()), 4), rows={})
    res["not_reproduced"] = t.assign(new=base.r)[(base.r - t.r).abs() > 0.01][["strategy", "t_in", "r", "new"]].astype(str).to_dict("records")
    res["rows"]["v1.0"] = summary(base); v = res["rows"]["v1.0"]; print("v1.0", v["f100k_050"]["mean_paid"], res["reproduce_max_diff"], flush=True)
    for rule in RULES:
        u = rewalk(m, t, rule, m5); s = summary(u)
        ok = (s["f100k_050"]["mean_paid"] > v["f100k_050"]["mean_paid"] and s["f100k_050"]["lost_share"] <= 0.10 and s["f10k_030"]["lost"] <= v["f10k_030"]["lost"]
              and s["r_year_first_half"] >= v["r_year_first_half"] and s["r_year_second_half"] >= v["r_year_second_half"] and s["r_last_two_years"] >= v["r_last_two_years"])
        res["rows"][rule] = dict(s, passed=bool(ok)); u.assign(r=u.r.round(3)).to_csv(HERE / "validation" / f"exits-{rule.replace(' ', '-').replace('+', '')}-trades.csv", index=False)
        print(rule, s["f100k_050"]["mean_paid"], s["f100k_050"]["lost"], ok, flush=True)
    win = [k for k in RULES if res["rows"][k]["passed"]]; res["pick"] = max(win, key=lambda k: res["rows"][k]["f100k_050"]["mean_paid"]) if win else None
    OUT.write_text(json.dumps(res, indent=1, default=float)); print("pick", res["pick"]); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
