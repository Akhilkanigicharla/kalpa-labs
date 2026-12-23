"""A514: one ML brain over every strategy and time frame (19 Dec 2026, Akhil: "Mix kalpaGRstyle and ml brain ... take more
trades in all time frames using all the bot strategies ... the end goal is ml brains is good enough to check all the
aspects ... to take trades make successful profit").

Candidates (each one a trade the strategy would take; the brain decides take, skip and size):
  - v1.8's own setups (M5, M15, M30, H1, H4, H12; EMT off, PR 132), at their live weights;
  - KalpaGRStyle (the Gold Reaper rebuild, H1/H4/D1 levels, research/gr_rebuild2.py), half size, its own Gold
    Reaper-fitted filter NOT used, so 2017-2024 stays unseen for it;
  - the distinct entry rules from the other top bots, repos and papers (A507, best_bots_ideas.py), one source variant
    each, fixed before this run, half size: Asian range breakout, London range + daily trend, prior-day high/low stop
    orders, COMEX intraday momentum, Asia long drift. The other A507 lines (false-break exit, breakeven/trail) are exit
    tweaks of the Asian range entry, so they would only duplicate its trades. Four of the "top 5" accounts copy Gold
    Reaper (A509), so KalpaGRStyle stands for them.

What the brain checks for each candidate (all known at the entry minute):
  - market regime: H1 and D1 volatility, volatility vs its own 100-day median (wild gold days), 20-day trend and
    distance to the 20-day high/low in the trade's direction, 4 h and 24 h momentum, today's range, D1 EMA50 side;
  - session: hour (sin/cos) and weekday; stop size in H1 ATR; which strategy and time frame (one flag each);
  - news and calendar: minutes to the next scheduled gate (news, rollover, weekend) and since the last one;
  - agreement between strategies: other candidates in the last 4 h on the same side and on the other side, and
    candidates still open on the same side right now (crowding);
  - recent performance: average result (after double costs) of the strategy's last 20 closed trades and of the last
    50 closed trades of all strategies.
  Spread is not an input: the price data has none, every trade pays a fixed 0.20 (0.40 in the double-cost test).

Training: label = made money after double costs. Every quarter from 2017 the brain is refitted on all trades closed
before the quarter minus a 5-day embargo (purged walk-forward); the skip share (0-50%) is chosen on training trades
only. Size (pre-declared): kept trades in the top third of the training scores get 1.5x, the bottom third 0.5x.
Portfolio caps for every new version: at most 4 new trades an hour, at most 3 open on the same side, plus the
account's 2% open-risk cap and $150 day-loss stop (fixed $10K, as the demo is sized).

Pre-declared versions (no others were run): v1.8; all strategies, no brain; + logistic brain; + LightGBM brain; each
brain also with size. Out of sample: 2017 to 21 Oct 2024 (Gold Reaper's live weeks start after). Checks: 5 label
shuffles on the best brain, a reproducibility re-run, and research/verify_ml.py recomputing the headline numbers.
Usage (from 07-trading): python3 research/meta_brain.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import best_bots_ideas as BB  # noqa: E402
import brain_findings as BF  # noqa: E402
import gr_infer as GI  # noqa: E402
import gr_learn as GL  # noqa: E402
import gr_rebuild2 as R  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import new_families as N  # noqa: E402
import stack_hours_v17 as S  # noqa: E402

FIRST_TEST = BF.FIRST_TEST
EMBARGO = BF.EMBARGO
CUTS = BF.CUTS
NEW_W = 0.5
MAX_PER_HOUR = 4
MAX_SAME_SIDE = 3
OOS = "2017 to 21 Oct 2024 (out of sample)"
PERIODS = BF.PERIODS
COLS = ["t_in", "t_out", "side", "entry", "stop", "r", "name", "w", "setup"]
EXTRA = ["min_to_gate", "min_since_gate", "agree4h", "against4h", "open_same", "recent_setup", "recent_all"]
NUM = BF.NUM + EXTRA


def idea_lists(k) -> dict:
    H = 60
    A = dict(r0=1 * H, r1=10 * H, w0=10 * H, w1=13 * H, exit_hhmm=22 * H)
    Lr = dict(r0=10 * H, r1=13 * H, w0=13 * H, w1=16 * H, exit_hhmm=22 * H)
    return {"Asian range": BB.range_breakout(k, "Asian range", **A),
            "London range": BB.range_breakout(k, "London range", **Lr, width=(0.15, 0.8), trend=True),
            "Prior-day break": BB.prior_day_levels(k, "Prior-day break", 0.0, 0.5, 2.0),
            "Intraday momentum": BB.intraday_momentum(k, "Intraday momentum"),
            "Asia drift": BB.asia_drift(k, "Asia drift")}


def extra_features(t: pd.DataFrame, gs: np.ndarray, ge: np.ndarray) -> pd.DataFrame:
    t = t.sort_values("t_in").reset_index(drop=True).copy()
    sec = L._sec(pd.DatetimeIndex(t.t_in)); g = np.searchsorted(gs, sec, "right")
    nxt = np.where(g < len(gs), gs[np.minimum(g, len(gs) - 1)] - sec, 10**7); last = np.where(g > 0, sec - ge[np.maximum(g - 1, 0)], 10**7)
    t["min_to_gate"] = np.clip(nxt / 60.0, 0, 1440); t["min_since_gate"] = np.clip(last / 60.0, 0, 1440)
    tin = t.t_in.values; tout = t.t_out.values; side = t.side.values; nm = t.name.values
    agree = np.zeros(len(t)); against = np.zeros(len(t)); opn = np.zeros(len(t))
    for s in (1, -1):
        idx = np.flatnonzero(side == s); ti = tin[idx]
        for j in range(len(t)):
            lo = np.searchsorted(ti, tin[j] - np.timedelta64(4, "h"), "left"); hi = np.searchsorted(ti, tin[j], "left")
            win = idx[lo:hi]; win = win[nm[win] != nm[j]]
            if s == side[j]:
                agree[j] = len(win)
                prev = idx[:hi]; opn[j] = int((tout[prev] > tin[j]).sum()) if len(prev) < 400 else int((tout[prev[-400:]] > tin[j]).sum())
            else:
                against[j] = len(win)
    t["agree4h"] = agree; t["against4h"] = against; t["open_same"] = opn
    # recent results, only trades already closed at the entry minute
    t["recent_setup"] = np.nan
    for n_, gidx in t.groupby("name").groups.items():
        gg = t.loc[gidx].sort_values("t_out"); roll = gg.r_stress.rolling(20, min_periods=5).mean()
        ref = pd.DataFrame({"t_out": gg.t_out.values, "v": roll.values})
        q = t.loc[gidx, ["t_in"]].reset_index().sort_values("t_in")
        mm = pd.merge_asof(q, ref, left_on="t_in", right_on="t_out", allow_exact_matches=False)
        t.loc[mm["index"].values, "recent_setup"] = mm.v.values
    ref = t.sort_values("t_out"); ra = pd.DataFrame({"t_out": ref.t_out.values, "v": ref.r_stress.rolling(50, min_periods=10).mean().values})
    q = t[["t_in"]].reset_index().sort_values("t_in")
    mm = pd.merge_asof(q, ra, left_on="t_in", right_on="t_out", allow_exact_matches=False)
    t.loc[mm["index"].values, "recent_all"] = mm.v.values
    return t


def design(t: pd.DataFrame, setups: list) -> np.ndarray:
    oh = np.stack([(t.name.values == s).astype(float) for s in setups], axis=1)
    return np.hstack([t[NUM].fillna(0.0).values, oh])


def walk_forward(t, kind, setups, size=False, shuffle_labels=None, row_seed=None):
    keep = np.zeros(len(t), bool); mult = np.ones(len(t)); log = []; X = design(t, setups); y = t.y.values.copy()
    rng = np.random.default_rng(shuffle_labels) if shuffle_labels is not None else None
    for qs in pd.date_range(FIRST_TEST, t.t_in.max(), freq="QS-JAN"):
        qe = qs + pd.DateOffset(months=3)
        tr = np.flatnonzero(t.t_out.values < np.datetime64(qs - EMBARGO))
        te = np.flatnonzero((t.t_in.values >= np.datetime64(qs)) & (t.t_in.values < np.datetime64(qe)))
        if not len(te) or len(tr) < 500:
            continue
        if row_seed is not None:
            tr = np.sort(np.random.default_rng(row_seed).permutation(tr))[::-1]
        ytr = y[tr] if rng is None else rng.permutation(y[tr])
        ptr, pte = BF.fit_predict(kind, X[tr], ytr, X[te])
        best, bsum = 0.0, -1e18
        for c in CUTS:
            thr = np.quantile(ptr, c) if c > 0 else -1.0
            val = float((t.r_stress.values[tr] * t.w.values[tr])[ptr >= thr].sum())
            if val > bsum + 1e-9:
                best, bsum = c, val
        thr = np.quantile(ptr, best) if best > 0 else -1.0
        k_ = pte >= thr; keep[te] = k_
        if size:
            kept_tr = ptr[ptr >= thr]; t1, t2 = np.quantile(kept_tr, [1 / 3, 2 / 3])
            mult[te] = np.where(pte >= t2, 1.5, np.where(pte < t1, 0.5, 1.0))
        log.append(dict(quarter=str(qs.date()), train=int(len(tr)), test=int(len(te)), skip_share=best, kept=int(k_.sum())))
    return keep, mult, log


def caps(t: pd.DataFrame) -> pd.DataFrame:
    """At most MAX_PER_HOUR new trades in any clock hour and MAX_SAME_SIDE open on one side."""
    t = t.sort_values("t_in").reset_index(drop=True); ok = np.zeros(len(t), bool); opened = []; per_hour = {}
    tin = t.t_in.values; tout = t.t_out.values; side = t.side.values
    for j in range(len(t)):
        opened = [(o, s) for o, s in opened if o > tin[j]]
        hr = tin[j].astype("datetime64[h]")
        if per_hour.get(hr, 0) >= MAX_PER_HOUR or sum(1 for _, s in opened if s == side[j]) >= MAX_SAME_SIDE:
            continue
        ok[j] = True; per_hour[hr] = per_hour.get(hr, 0) + 1; opened.append((tout[j], side[j]))
    return t[ok]


def account(name, t):
    out, d = BF.account(name, t)
    for p, (x, y) in PERIODS.items():
        dd = d[(d.t_in >= x) & (d.t_in < y)]
        if len(dd):
            days = len(pd.bdate_range(max(pd.Timestamp(x), dd.t_in.min()).normalize(), min(pd.Timestamp(y), dd.t_in.max())))
            out[p]["trades_per_day"] = round(len(dd) / max(days, 1), 2)
            out[p]["usd_stress_per_trade"] = round(out[p]["usd_stress"] / len(dd), 2)
    print("PERDAY", name, {p: out[p].get("trades_per_day") for p in PERIODS}, flush=True)
    return out, d


def selected(t, kp, mult):
    t = t.assign(w=t.w * mult)
    sel = pd.concat([t[t.t_in < FIRST_TEST], t[(t.t_in >= FIRST_TEST) & kp]])
    return sel[sel.t_in >= "2016-01-01"]


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    ngs, nge = L.gates(m, events_csv=S.events_file(m), extended=True, spike=False)          # scheduled gates only
    end = m.index.max(); print("DATA", m.index.min(), end, flush=True)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18 = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))[COLS]
    k = BB.Mkt(m, closed); bars = {r_: GI.tf_bars(m, r_) for r_ in ("1h", "4h", "1D")}
    gr = R.run(k, bars, GL.CHOSEN, pd.Timestamp("2010-01-01"), end).assign(name="KalpaGRStyle", w=NEW_W, setup=-5)[COLS]
    ideas = [t_.assign(w=NEW_W, setup=-2)[COLS] for t_ in idea_lists(k).values() if len(t_)]
    allc = pd.concat([v18, gr] + ideas, ignore_index=True)
    allc = allc[allc.t_in >= allc.t_in[allc.name.isin(v18.name.unique())].min()]
    base = BF.features(m, v18); full = extra_features(BF.features(m, allc), ngs, nge)
    setups = sorted(full.name.unique())
    res = {"periods": PERIODS, "embargo_days": 5, "new_strategy_weight": NEW_W, "caps": dict(max_per_hour=MAX_PER_HOUR, max_same_side=MAX_SAME_SIDE),
           "features": NUM, "setups": setups, "candidates": {n_: int(c) for n_, c in full.name.value_counts().items()}, "variants": {}}
    print("CANDIDATES", res["candidates"], flush=True)
    st = full[full.t_in >= FIRST_TEST]
    res["candidate_stats_oos_raw"] = {n_: dict(trades=int(len(g)), r_stress=round(float(g.r_stress.mean()), 3)) for n_, g in st.groupby("name")}
    print("RAWOOS", res["candidate_stats_oos_raw"], flush=True)
    runs = {"v1.8": (None, False), "All strategies, no brain": (None, False),
            "All strategies + logistic brain": ("logistic", False), "All strategies + LightGBM brain": ("lgbm", False),
            "All strategies + logistic brain + size": ("logistic", True), "All strategies + LightGBM brain + size": ("lgbm", True)}
    lists = []; keeps = {}
    for nm, (kind, size) in runs.items():
        if nm == "v1.8":
            sel = base[base.t_in >= "2016-01-01"]; logq = []
        elif kind is None:
            sel = caps(full[full.t_in >= "2016-01-01"]); logq = []
        else:
            kp, mu, logq = walk_forward(full, kind, setups, size=size); keeps[nm] = (kp, mu); sel = caps(selected(full, kp, mu))
            tt = full.t_in.values >= np.datetime64(FIRST_TEST); kk = kp[tt]; ft = full[tt]
            res.setdefault("skip_stats", {})[nm] = dict(candidates=int(tt.sum()), kept=int(kk.sum()),
                                                        kept_r_stress=round(float(ft.r_stress[kk].mean()), 4),
                                                        skipped_r_stress=round(float(ft.r_stress[~kk].mean()), 4) if (~kk).any() else None,
                                                        per_setup_kept_share={s_: round(float(kk[ft.name.values == s_].mean()), 3) for s_ in setups})
            print("SKIPSTATS", nm, res["skip_stats"][nm], flush=True)
        r, d = account(nm, sel); r["quarters"] = logq
        dd = d[(d.t_in >= "2017-01-01") & (d.t_in < BF.LIVE)]
        r["per_setup_oos"] = {n_: dict(trades=int(len(g)), usd=round(float(g.usd.sum()), 0)) for n_, g in dd.groupby("name")}
        print("SETUPS", nm, r["per_setup_oos"], flush=True)
        res["variants"][nm] = r; lists.append(d)
    brains = [n for n in runs if runs[n][0] is not None]
    best = max(brains, key=lambda n: res["variants"][n][OOS].get("usd_stress", -1e9)); res["best_brain"] = best
    b0 = res["variants"]["v1.8"][OOS]; b1 = res["variants"][best][OOS]
    res["verdict"] = dict(best=best, beats_v18_oos_usd_stress=bool(b1["usd_stress"] > b0["usd_stress"]),
                          beats_v18_oos_pf_stress=bool((b1["pf_stress"] or 0) > (b0["pf_stress"] or 0)), dd_not_worse=bool(b1["max_dd"] <= b0["max_dd"]),
                          more_trades=bool(b1["trades"] > b0["trades"]))
    print("VERDICT", res["verdict"], flush=True)
    kind, size = runs[best]; null = []
    for sd in range(5):
        kp, mu, _ = walk_forward(full, kind, setups, size=size, shuffle_labels=sd)
        a = LA.account_fixed(caps(selected(full, kp, mu)).sort_values("t_in").reset_index(drop=True))
        dd = a[(a.skip == "") & (a.t_in >= "2017-01-01") & (a.t_in < BF.LIVE)]
        null.append(round(float(LA.block(dd).get("usd_stress", 0)), 0))
    res["label_shuffle_usd_stress_oos"] = dict(real=b1["usd_stress"], shuffled=null, share_shuffled_at_least_real=round(float(np.mean([x >= b1["usd_stress"] for x in null])), 2))
    print("SHUFFLE", res["label_shuffle_usd_stress_oos"], flush=True)
    kp2, mu2, _ = walk_forward(full, kind, setups, size=size, row_seed=123)
    res["reproducible_picks_share"] = round(float(((kp2 == keeps[best][0]) & (mu2 == keeps[best][1])).mean()), 4); print("REPRO", res["reproducible_picks_share"], flush=True)
    (out / "meta-brain-2026-12-19.json").write_text(json.dumps(res, indent=1, default=str))
    pd.concat(lists, ignore_index=True)[["variant", "t_in", "t_out", "name", "side", "entry", "stop", "r", "w", "lot", "usd"]].round(5).to_csv(out / "meta-brain-account-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
