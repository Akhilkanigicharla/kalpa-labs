"""A561: rework round (23 Dec 2026, Akhil: "not enough need more rework"). Round 1 (A558) found that small M5 quick wins
lose because the $0.40 of costs is a big share of a small stop. This round puts quick wins INSIDE v1.9's own trades
(same entries, same stops), uses bigger targets on M15/H1 in the low-spread London-New York overlap, and turns the
forecast and the advisory desk's finding into sizing rules. Rules fixed before the run (research/rework-round-2026-12-23.md,
trials T0100-T0110).
  P1  close half at +1R, the rest keeps v1.9's exit          P2  close half at +0.5R, the rest keeps v1.9's exit
  P3  move the stop to entry once +1R is reached              P4  P1 + P3 (half at +1R, rest to break-even)
  P5  add 0.5x on strength: a second entry when the trade reaches +1R, its stop at the first entry
      (half closes only use whole 0.01 lots: a 0.01-lot trade cannot be split, so it keeps v1.9's exit)
  G2  forecast gate (skip under 40% for the trade's direction, A557 g) + 1.25x size at 55% or more
  G3  advisory desk rule: skip under 40%, half size from 40% to 45%       G4  G3 + 1.25x at 55% or more
  Q15 M15 pull-back to EMA20 with the 4H EMA50 side and forecast >= 55%, London-New York overlap only (server 15-19),
      stop 1 M15 ATR, target 1.5R, out after 4 hours, at most 2 a day: a layer beside v1.9 at 0.5x size
  QH1 previous day's high/low swept and the H1 bar closes back inside during the overlap, forecast agrees >= 50%: fade it,
      stop beyond the bar + $0.10, target 1.5R, out after 6 hours: a layer beside v1.9 at 0.5x size
Same data, $10K fixed account, double costs, 2017 to Dec 2026 out of sample. A change wins only with more profit than v1.9,
no bigger worst drop, better in 2 of 3 blocks, and (for skip/size rules) at most 4 of 20 random twins as good; layers
must also pass A401. Usage (from 07-trading): python3 research/rework_round.py /tmp/oanda_m1.parquet [out_dir]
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
import green_days as GD  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import meta_brain as MB  # noqa: E402
import new_families as N  # noqa: E402
import quant_brain_v2 as QB  # noqa: E402
import quant_ml_final as QF  # noqa: E402
import quickwin_layer as QW  # noqa: E402
import stack_hours_v17 as S  # noqa: E402
import topdown_brain as TB  # noqa: E402
import rework_parts as RP  # noqa: E402

BASE = "v1.9 (on the demo now)"
OVERLAP = (15, 19)                                        # server hours = 08:00-12:00 New York, London afternoon


def bars(m, rule):
    b = m.resample(rule, label="left", closed="left").agg(N.AGG).dropna(); b["end"] = b.index + pd.Timedelta(rule)
    pc = b.close.shift(); b["atr"] = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1).rolling(14).mean()
    b["ema20"] = b.close.ewm(span=20, adjust=False).mean()
    return b


def in_overlap(b):
    h = b.index.hour; return (h >= OVERLAP[0]) & (h < OVERLAP[1])


def sig_q15(m, b, p):
    b4 = m.resample("4h", label="left", closed="left").agg(N.AGG).dropna(); e50 = b4.close.ewm(span=50, adjust=False).mean()
    s4 = np.sign(b4.close - e50); s4.index = s4.index + pd.Timedelta("4h"); s4 = s4.reindex(pd.DatetimeIndex(b.end), method="ffill").values
    ov = in_overlap(b)
    lng = ov & (s4 > 0) & (p >= 0.55) & (b.low.values <= b.ema20.values) & (b.close.values > b.ema20.values)
    sht = ov & (s4 < 0) & (p <= 0.45) & (b.high.values >= b.ema20.values) & (b.close.values < b.ema20.values)
    k = np.flatnonzero((lng | sht) & ~np.isnan(b.atr.values)); k = pd.Series(k).groupby(b.index.normalize()[k]).head(2).values
    ei = N._at(m, b.end.values[k])
    return N._sig(ei, np.where(lng[k], 1, -1), ei + 240, stop_dist=b.atr.values[k], tgt_r=1.5)


def sig_qh1(m, b, p):
    d1 = m.resample("1D").agg(N.AGG).dropna(); day = b.index.normalize(); ov = in_overlap(b)
    H = d1.high.shift().reindex(day).values; Lo = d1.low.shift().reindex(day).values
    sh = ov & (b.high.values >= H) & (b.close.values < H) & (p <= 0.5); lg = ov & (b.low.values <= Lo) & (b.close.values > Lo) & (p >= 0.5)
    k = np.flatnonzero(sh | lg); k = pd.Series(k).groupby(day[k]).first().values
    side = np.where(lg[k], 1, -1); stop = np.where(side > 0, b.low.values[k] - 0.10, b.high.values[k] + 0.10); ei = N._at(m, b.end.values[k])
    return N._sig(ei, side, ei + 360, stop_px=stop, tgt_r=1.5)


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); ev = S.events_file(m); gs, ge = L.gates(m, events_csv=ev, extended=True); closed = N.closed_mask(m, gs, ge)
    print("DATA", m.index.min(), m.index.max(), flush=True)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18 = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))[MB.COLS]
    t = BF.features(m, v18); oos = t.t_in.values >= np.datetime64(MB.FIRST_TEST)
    keep = np.where(oos, QF.q1_wild(t), True) & (t.t_in.values >= np.datetime64("2016-01-01"))
    base = t[keep].sort_values("t_in", kind="mergesort").reset_index(drop=True); boos = base.t_in.values >= np.datetime64(MB.FIRST_TEST)
    lot = LA.account_fixed(base[MB.COLS].assign(_k=np.arange(len(base)))).sort_values("_k").lot.values; risk = (base.entry - base.stop).abs().values
    h1 = RP.path_after(m, base, 1.0); h5 = RP.path_after(m, base, 0.5)
    p_up = QB.forecast_prob(m, base); pdir = np.where(base.side.values > 0, p_up, 1 - p_up)
    print("PATHS hit1", round(float(h1[0][boos].mean()), 3), "back1", round(float(h1[2][h1[0] & boos].mean()), 3), "hit05", round(float(h5[0][boos].mean()), 3), flush=True)
    half = RP.part_share(lot, 0.5); v = {BASE: base}

    def with_r(r):
        return base.assign(r=np.where(boos, r, base.r))
    v["P1 half at +1R, rest runs"] = with_r(RP.new_r(base.r, h1[0], h1[2], risk, 1.0, half))
    v["P2 half at +0.5R, rest runs"] = with_r(RP.new_r(base.r, h5[0], h5[2], risk, 0.5, half))
    v["P3 break-even after +1R"] = with_r(RP.new_r(base.r, h1[0], h1[2], risk, 1.0, 0.0, be=True))
    v["P4 half at +1R, rest to break-even"] = with_r(RP.new_r(base.r, h1[0], h1[2], risk, 1.0, half, be=True))
    add = RP.add_rows(base[boos].reset_index(drop=True), *(x[boos] for x in h1))
    v["P5 add 0.5x at +1R"] = pd.concat([base, add], ignore_index=True)
    nan = np.isnan(pdir); big = (pdir >= 0.55) & ~nan; skip = (pdir < 0.40) & ~nan; mid = (pdir >= 0.40) & (pdir < 0.45)
    mult = {"G2 forecast gate + 1.25x when sure": np.where(skip, 0, np.where(big, 1.25, 1.0)),
            "G3 desk rule: skip <40%, half 40-45%": np.where(skip, 0, np.where(mid, 0.5, 1.0)),
            "G4 desk rule + 1.25x when sure": np.where(skip, 0, np.where(mid, 0.5, np.where(big, 1.25, 1.0)))}
    for nm, mu in mult.items():
        mu = np.where(boos, mu, 1.0); mult[nm] = mu; v[nm] = base[mu > 0].assign(w=(base.w * mu)[mu > 0])
    b15 = bars(m, "15min"); bh = bars(m, "1h")
    p15 = QW.p_up_at(m, pd.DatetimeIndex(b15.end.values)); ph = QW.p_up_at(m, pd.DatetimeIndex(bh.end.values))
    layers = {"Q15 M15 overlap pull-back 1.5R": QW.to_trades(m, closed, sig_q15(m, b15, p15), "Q15"),
              "QH1 H1 overlap level fade 1.5R": QW.to_trades(m, closed, sig_qh1(m, bh, ph), "QH1")}
    res = {"periods": BS.PERIODS, "paths": dict(hit_1r=round(float(h1[0][boos].mean()), 3), back_after_1r=round(float(h1[2][h1[0] & boos].mean()), 3),
           hit_05r=round(float(h5[0][boos].mean()), 3), split_possible=round(float((half > 0)[boos].mean()), 3)),
           "standalone": {}, "variants": {}, "win_rule": {}}
    for nm, lt in layers.items():
        lt = lt[lt.t_in >= "2016-01-01"]; res["standalone"][nm] = QW.ab_stats(lt); print("STANDALONE", nm, json.dumps(res["standalone"][nm]), flush=True)
        v["v1.9 + " + nm] = pd.concat([base, lt], ignore_index=True)
    frames = []
    for nm, sel in v.items():
        r, d = BS.account(nm, sel[MB.COLS])
        for p_, (x, y) in BS.PERIODS.items():
            r[p_].update(GD.daily(d[(d.t_in >= x) & (d.t_in < y)]))
        res["variants"][nm] = r; frames.append(d)
    b0 = res["variants"][BASE]; rng = np.random.default_rng(61); oi = np.flatnonzero(boos)
    for nm in [n for n in v if n != BASE]:
        x = res["variants"][nm]; real = x[BS.MAIN]["usd_stress"]
        w = dict(more_profit=bool(real > b0[BS.MAIN]["usd_stress"]), drop_not_bigger=bool(x[BS.MAIN]["max_dd"] <= b0[BS.MAIN]["max_dd"]),
                 blocks_better=sum(1 for p_ in TB.BLOCKS if x[p_].get("usd_stress", -1e9) > b0[p_].get("usd_stress", -1e9)),
                 last12_better=bool(x["last 12 months"].get("usd_stress", -1e9) > b0["last 12 months"].get("usd_stress", -1e9)))
        if nm in mult:
            rs = []
            for _ in range(20):
                mu = mult[nm].copy(); mu[oi] = rng.permutation(mu[oi]); rs.append(TB.oos_usd(base[mu > 0].assign(w=(base.w * mu)[mu > 0])[MB.COLS]))
            w["random_at_least_real"] = int(sum(z >= real for z in rs))
        nm2 = nm.replace("v1.9 + ", "")
        if nm2 in layers:
            w["passes_A401"] = res["standalone"][nm2]["passes"]
        w["wins"] = bool(w["more_profit"] and w["drop_not_bigger"] and w["blocks_better"] >= 2 and w.get("random_at_least_real", 0) <= 4 and w.get("passes_A401", True))
        res["win_rule"][nm] = w; print("RULE", nm, json.dumps(w), flush=True)
    res["verdict"] = dict(winners=[n for n, w in res["win_rule"].items() if w["wins"]]); print("VERDICT", res["verdict"], flush=True)
    (out / "rework-round-2026-12-23.json").write_text(json.dumps(res, indent=1, default=str))
    pd.concat(frames, ignore_index=True)[["variant", "t_in", "t_out", "name", "side", "entry", "stop", "r", "w", "lot", "usd"]].to_csv(out / "rework-round-account-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
