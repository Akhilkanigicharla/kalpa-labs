"""A522: add the reel's top-down check (4H direction, 1H liquidity, 15M setup, 5M confirmation) to the gold ML brain
and test it against the bot that runs on the demo today (v1.9). 23 Dec 2026, Akhil: "Use this add as additional to ml
brain". Inputs: research/topdown_features.py. Rules fixed before the run: research/topdown-brain-2026-12-23.md, trials
T0072-T0079.

Versions (all on v1.9's trade list = v1.8 + wild-gold skip, the same list, costs and account as A516-A519):
  a  v1.9 as it runs today.
  b1 v1.9 + skip brain, old inputs (A517 M1: LightGBM predicts R after double costs, skip below -0.10 R; the 21 A514
     inputs + 10 multi-timeframe RSI/Bollinger/EMA-slope inputs).
  c1 same + the 10 top-down inputs.
  b2 v1.9 + sizing brain, old inputs (A516: LightGBM return score -> size 0.5x-1.5x; the 21 A514 inputs).
  c2 same + the 10 top-down inputs.
  d1 v1.9 + 4H direction filter: only trades that go with the 4H break-of-structure direction.
  d2 v1.9 + full four-step check: only trades with all four steps true (td_score = 4).
  d3 v1.9 + top-down score cut: the lowest score kept (0-4) is picked each quarter on earlier trades only.
Every model and cut is refitted each quarter from 2017 on trades closed before the quarter minus a 5-day embargo, so
all of 2017 to Dec 2026 is out of sample (walk-forward). Fixed $10K, 0.30% x weight risk, double costs.
Win rule (fixed before the run): more profit at double costs than v1.9 over 2017 to Dec 2026, worst drop not bigger,
better in at least 2 of the 3 blocks (2017-2020, 2021-2024, 2025 to Dec 2026), and the luck test passes (label
shuffles or random skips of the same size reach its profit in at most 1 of 5 / 4 of 20).
Usage (from 07-trading): python3 research/topdown_brain.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import brain_findings as BF  # noqa: E402
import brain_sizing as BS  # noqa: E402
import green_days as GD  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import meta_brain as MB  # noqa: E402
import meta_brain_v2 as MB2  # noqa: E402
import new_families as N  # noqa: E402
import quant_ml_final as QF  # noqa: E402
import stack_hours_v17 as S  # noqa: E402
import topdown_features as TF  # noqa: E402

MAIN = BS.MAIN
BLOCKS = ("2017-2020", "2021-2024", "2025 to Dec 2026")
TD = TF.TD
OLD_SKIP = MB.NUM + QF.MTF
OLD_SIZE = list(MB.NUM)
FAST = os.environ.get("TD_FAST") == "1"            # smoke run on a slice: fewer luck repeats


def onehot(t):
    return np.stack([(t.name.values == s).astype(float) for s in sorted(t.name.unique())], axis=1)


def skip_brain(t, cols, shuffle_labels=None):
    return QF.m1_ml(t, cols, shuffle_labels=shuffle_labels)


def size_brain(t, cols, shuffle_labels=None):
    """A516 sizing (LightGBM return score -> 0.5x..1.5x by its percentile among the quarter's training scores), any inputs."""
    mult = np.ones(len(t)); X = np.hstack([t[cols].fillna(0.0).values, onehot(t)]); r = t.r_stress.values
    rng = np.random.default_rng(shuffle_labels) if shuffle_labels is not None else None
    for _, tr, te in QF.quarters(t):
        rtr = r[tr] if rng is None else rng.permutation(r[tr])
        both, _ = MB2.score("LightGBM return", X[tr], rtr, np.vstack([X[tr], X[te]]))
        s_tr, s_te = both[:len(tr)], both[len(tr):]
        mult[te] = 0.5 + np.searchsorted(np.sort(s_tr), s_te, "right") / len(s_tr)
    return mult


def score_cut(t, base_keep):
    """d3: lowest td_score kept, picked each quarter on earlier trades (that v1.9 kept) by total R after double costs."""
    keep = np.ones(len(t), bool); sc = t.td_score.values; r = t.r_stress.values * t.w.values; picks = {}
    for qs, tr, te in QF.quarters(t):
        tr = tr[base_keep[tr]]; best, bv = 0, -1e18
        for c in (0, 1, 2, 3, 4):
            v = float(r[tr][sc[tr] >= c].sum())
            if v > bv + 1e-9:
                best, bv = c, v
        picks[str(qs.date())] = best; keep[te] = sc[te] >= best
    return keep, picks


def buckets(t, oos_keep):
    d = t[oos_keep]; out = {}
    def tab(key, g):
        x = d.groupby(g).r_stress.agg(["count", "mean"])
        out[key] = {str(k): dict(trades=int(v["count"]), avg_r_double_cost=round(float(v["mean"]), 4)) for k, v in x.iterrows()}
    tab("td_score", d.td_score); tab("4H direction with trade", d.td_h4_bos > 0); tab("4H EMA50 with trade", d.td_h4_ema > 0)
    tab("liquidity room >= 1 H1 ATR", d.td_liq_room >= 1); tab("opposite sweep last 4 H1 bars", d.td_sweep > 0)
    tab("in 15M fair value gap", d.td_m15_fvg > 0); tab("15M discount side (pos <= 0.5)", d.td_m15_pos <= 0.5)
    tab("5M break of structure", d.td_m5_bos > 0); tab("5M engulfing", d.td_m5_engulf > 0)
    return out


def wins(res, name, base="a  v1.9 (on the demo now)"):
    v, b = res["variants"][name], res["variants"][base]
    blocks = sum(1 for p in BLOCKS if v[p].get("usd_stress", -1e9) > b[p].get("usd_stress", -1e9))
    return dict(more_profit=bool(v[MAIN]["usd_stress"] > b[MAIN]["usd_stress"]), drop_not_bigger=bool(v[MAIN]["max_dd"] <= b[MAIN]["max_dd"]),
                blocks_better=blocks, rule_without_luck_test=bool(v[MAIN]["usd_stress"] > b[MAIN]["usd_stress"] and v[MAIN]["max_dd"] <= b[MAIN]["max_dd"] and blocks >= 2))


def oos_usd(sel):
    a = LA.account_fixed(sel.sort_values("t_in").reset_index(drop=True))
    return round(float(LA.block(a[(a.skip == "") & (a.t_in >= "2017-01-01")]).get("usd_stress", 0)), 0)


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    ngs, nge = L.gates(m, events_csv=S.events_file(m), extended=True, spike=False)
    print("DATA", m.index.min(), m.index.max(), flush=True)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18 = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))[MB.COLS]
    t = QF.mtf_features(m, MB.extra_features(BF.features(m, v18), ngs, nge))
    t = TF.topdown_features(m, t); print("TD features done", len(t), flush=True)
    oos = t.t_in.values >= np.datetime64(MB.FIRST_TEST); t16 = t.t_in.values >= np.datetime64("2016-01-01")
    k1 = np.where(oos, QF.q1_wild(t), True)
    kb1 = np.where(oos, skip_brain(t, OLD_SKIP), True); kc1 = np.where(oos, skip_brain(t, OLD_SKIP + TD), True)
    mb2 = np.where(oos, size_brain(t, OLD_SIZE), 1.0); mc2 = np.where(oos, size_brain(t, OLD_SIZE + TD), 1.0)
    kd1 = np.where(oos, t.td_h4_bos.values > 0, True); kd2 = np.where(oos, t.td_score.values >= 4, True)
    kd3, d3_picks = score_cut(t, k1); kd3 = np.where(oos, kd3, True)
    lists = {"a  v1.9 (on the demo now)": t[k1 & t16],
             "b1 v1.9 + skip brain, old inputs": t[k1 & kb1 & t16],
             "c1 v1.9 + skip brain + top-down inputs": t[k1 & kc1 & t16],
             "b2 v1.9 + sizing brain, old inputs": t.assign(w=t.w * mb2)[k1 & t16],
             "c2 v1.9 + sizing brain + top-down inputs": t.assign(w=t.w * mc2)[k1 & t16],
             "d1 v1.9 + 4H direction filter": t[k1 & kd1 & t16],
             "d2 v1.9 + full four-step check": t[k1 & kd2 & t16],
             "d3 v1.9 + top-down score cut (walk-forward)": t[k1 & kd3 & t16]}
    res = {"periods": BS.PERIODS, "inputs_old_skip": OLD_SKIP, "inputs_old_size": OLD_SIZE, "inputs_topdown": TD, "d3_picks": d3_picks,
           "buckets_v19_oos": buckets(t, k1 & oos), "variants": {}}
    print("BUCKETS", json.dumps(res["buckets_v19_oos"]), flush=True); print("D3PICKS", d3_picks, flush=True)
    frames = []
    for nm, sel in lists.items():
        r, d = BS.account(nm, sel)
        for p, (x, y) in BS.PERIODS.items():
            r[p].update(GD.daily(d[(d.t_in >= x) & (d.t_in < y)]))
        res["variants"][nm] = r; frames.append(d)
    names = [n for n in lists if not n.startswith("a ")]
    res["win_rule"] = {n: wins(res, n) for n in names}
    # luck tests
    luck = {}
    for nm, (fn, cols) in {"c1 v1.9 + skip brain + top-down inputs": (skip_brain, OLD_SKIP + TD),
                           "c2 v1.9 + sizing brain + top-down inputs": (size_brain, OLD_SIZE + TD)}.items():
        real = res["variants"][nm][MAIN]["usd_stress"]; sh = []
        for sd in range(1 if FAST else 5):
            z = np.where(oos, fn(t, cols, shuffle_labels=sd), True if fn is skip_brain else 1.0)
            sel = t[k1 & z & t16] if fn is skip_brain else t.assign(w=t.w * z)[k1 & t16]
            sh.append(oos_usd(sel))
        luck[nm] = dict(real=real, label_shuffles=sh, shuffles_at_least_real=int(sum(x >= real for x in sh)), passes=bool(sum(x >= real for x in sh) <= 1))
        print("SHUFFLE", nm, luck[nm], flush=True)
    base = lists["a  v1.9 (on the demo now)"]; ob = np.flatnonzero(base.t_in.values >= np.datetime64(MB.FIRST_TEST)); rng = np.random.default_rng(22)
    for nm in ("d1 v1.9 + 4H direction filter", "d2 v1.9 + full four-step check", "d3 v1.9 + top-down score cut (walk-forward)",
               "b1 v1.9 + skip brain, old inputs"):
        nskip = len(base) - len(lists[nm]); real = res["variants"][nm][MAIN]["usd_stress"]; rs = []
        for _ in range(2 if FAST else 20):
            k = np.ones(len(base), bool)
            if nskip > 0:
                k[rng.choice(ob, nskip, replace=False)] = False
            rs.append(oos_usd(base[k]))
        luck[nm] = dict(real=real, skipped=int(nskip), random_skips=rs, random_at_least_real=int(sum(x >= real for x in rs)),
                        passes=bool(sum(x >= real for x in rs) <= 4))
        print("RANDOMSKIP", nm, luck[nm], flush=True)
    res["luck"] = luck
    for n in names:
        res["win_rule"][n]["luck_test_passes"] = luck.get(n, {}).get("passes")
        res["win_rule"][n]["wins"] = bool(res["win_rule"][n]["rule_without_luck_test"] and luck.get(n, {}).get("passes", False))
    winners = [n for n in names if res["win_rule"][n]["wins"]]
    res["verdict"] = dict(winners=winners, best_by_profit=max(names, key=lambda n: res["variants"][n][MAIN]["usd_stress"]),
                          keep_v19=not winners)
    print("WINRULE", json.dumps(res["win_rule"]), flush=True); print("VERDICT", res["verdict"], flush=True)
    (out / "topdown-brain-2026-12-23.json").write_text(json.dumps(res, indent=1, default=str))
    pd.concat(frames, ignore_index=True)[["variant", "t_in", "t_out", "name", "side", "entry", "stop", "r", "w", "lot", "usd"]].round(5).to_csv(
        out / "topdown-brain-account-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
