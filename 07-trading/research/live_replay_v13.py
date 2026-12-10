"""Akhil 10 Dec 19:24: the v1.3 bot (v1.2 + volume profile + the friend's enhanced M15 entry, FTMO 2-Step setting) replayed on
30 Nov - today. Prices: the stitched spot history plus Yahoo GC=F 1-minute bars (gold-today workflow),
shifted by the measured futures-spot gap. Open trades are marked at the last price.
Usage (from 07-trading): python3 research/live_replay_v13.py /tmp/gold_m1_to_now.parquet /tmp/rp/5m
Research only, not investment advice."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import all_tf_firms as A  # noqa: E402
import exhaustion_mean as EM  # noqa: E402
import last_week as LW  # noqa: E402
import live_gates as L  # noqa: E402
import ml_export as X  # noqa: E402
import ml_meta as M  # noqa: E402
import ml_brain_v2 as V2  # noqa: E402
import new_families as N  # noqa: E402
import ob_strength as OB  # noqa: E402
import world_cup as W  # noqa: E402
import friend_smc as FS  # noqa: E402
import volume_profile as VP  # noqa: E402

FROM = pd.Timestamp("2026-11-30"); SPREAD = 0.20
COLS = ["strategy", "w", "t_in", "t_out", "side", "entry", "stop", "usd_001", "r"]


def keep_open(m, closed, sig):
    N._run = LW._keep_open
    try:
        return N.trades(m, closed, sig, N.SPREAD)
    finally:
        N._run = LW._orig


def side_str(x):
    return x if x.dtype == object or str(x.dtype).startswith("str") else pd.Series(np.where(x > 0, "buy", "sell"), index=x.index)


def lots(bal, dist, risk_pct, cap):
    budget = bal * risk_pct / 100.0; eff = dist + SPREAD; n = int(math.floor(budget / eff + 1e-9))
    return min(n, cap) if n > 0 else (1 if eff <= 1.5 * budget else 0)


def main(p1, p5):
    t, last = LW.members(p1, p5)
    sess = t.strategy.isin(["12h buy", "Donchian H4", "News drift"])
    t = t[~sess | t.in_session_brain].assign(side=lambda d: side_str(d.side))
    m = L.load(p1); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge)
    k0 = m.index.searchsorted(pd.Timestamp("2026-09-01")); mm = m.iloc[k0:]; cl = closed[k0:]
    extra = []
    fs = FS.signals(mm); ix = mm.index.values; e_ = fs.ei.values.astype(np.int64)
    fs = fs.assign(xi=np.minimum(np.searchsorted(ix, ix[e_] + np.timedelta64(24, "h")) - 1, len(ix) - 1))
    for name, sig in (("Williams breakout", W.williams(mm)), ("EMT M5", EM.signals(mm)), ("Order block strong", OB.signals(mm)["strong"]),
                      ("Volume profile H1", VP.signals(mm, np.ones(len(mm)))), ("Friend SMC M15", fs)):
        N.MIN_RISK = 0.05 if name.startswith("Friend") else 1.5
        x = keep_open(mm, cl, sig)
        if name.startswith("Friend"):
            x = FS.cap_per_day(x)
        extra.append(x.assign(strategy=name, w=1.0, side=side_str(x.side))[COLS])
    N.MIN_RISK = 1.5
    allt = pd.concat([t[COLS]] + extra).sort_values("t_in").reset_index(drop=True)
    allt = allt[allt.t_in >= "2026-11-01"].reset_index(drop=True)
    # ML gate on the four lower-timeframe members: the exported model, inputs from research history + these trades
    lg, xg, et, base, _, _ = X.train("/tmp/gold_m1_stitched_srv.parquet")
    hist = pd.read_csv(M.ALL, parse_dates=["t_in", "t_out"])
    rows = pd.concat([hist[["strategy", "t_in", "t_out", "side", "entry", "stop", "r"]], allt[["strategy", "t_in", "t_out", "side", "entry", "stop", "r"]]]).reset_index(drop=True)
    rows = rows[rows.strategy.isin(M.MEMBERS) | ~rows.strategy.isin(M.MEMBERS)]
    F = M.features(m, rows.assign(strategy=rows.strategy.where(rows.strategy.isin(M.MEMBERS), "12h buy")), M.news_server())[M.FEATS_A].iloc[len(hist):]
    Xc = F.copy()
    for c in M.CATS:
        Xc[c] = pd.Categorical(Xc[c].astype(int), categories=sorted(lg.booster_.pandas_categorical[M.CATS.index(c)]))
    a = V2.numeric(F)
    p = (lg.predict_proba(Xc)[:, 1] + xg.predict_proba(a)[:, 1] + et.predict_proba(a.fillna(-999))[:, 1]) / 3
    allt["p"] = p; allt["base"] = allt.strategy.map({M.MEMBERS[k]: v for k, v in base.items()})
    gated = allt.strategy.isin(A.LOWER) & (allt.p < allt.base)
    A.LOWER = list(set(A.LOWER) | {"EMT M5", "Friend SMC M15"})
    kept = A.one_at_a_time(allt[~gated].reset_index(drop=True))
    wk = kept[(kept.t_in >= FROM)].copy(); wk["status"] = np.where(wk.t_out >= last - pd.Timedelta(minutes=1), "open", "closed")
    for size, risk, cap in ((10000, 0.30, 10), (100000, 0.30, 100)):
        n = [lots(size, abs(e - s), risk * w, cap) for e, s, w in zip(wk.entry, wk.stop, wk.w)]
        wk[f"lots_{size // 1000}k"] = np.array(n) / 100; wk[f"usd_{size // 1000}k"] = (np.array(n) * wk.usd_001).round(2)
    skipped = allt[gated & (allt.t_in >= FROM)]
    out = wk[["strategy", "t_in", "t_out", "side", "entry", "stop", "r", "status", "lots_10k", "usd_10k", "lots_100k", "usd_100k"]]
    out.to_csv(HERE / "validation" / "live-replay-v13-2026-12-10.csv", index=False)
    skipped[["strategy", "t_in", "side", "r", "p", "base"]].to_csv(HERE / "validation" / "live-replay-v13-skipped-2026-12-10.csv", index=False)
    print("data ends", last); pd.set_option("display.width", 250)
    print(out.round(3).to_string(index=False)); print("ML skipped:"); print(skipped[["strategy", "t_in", "side", "r", "p", "base"]].round(3).to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
