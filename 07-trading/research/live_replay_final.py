"""A472 (Akhil 11 Dec 00:50): the four demo bots (v1.2, v1.3, v1.4 news, all-on) replayed from 1 Nov 2026 to the end of the data.
Rules: research/validation/final-bot-replay-2026-12-11.md section 1 (pushed before the run). Trade building is the
v1.3 replay's (live_replay_v13.py); the ML gates use the EA's own exported trees (CMlGate_model.mqh, CMlNews_model.mqh).
Usage (from 07-trading): python3 research/live_replay_final.py /tmp/gold_m1_final.parquet /tmp/rp5 research/validation/gold-news-tone-gdelt-2017-2026.csv
Research only, not investment advice."""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import live_replay_v13 as R  # noqa: E402
from live_replay_v13 import A, EM, FS, L, LW, M, N, OB, V2, VP, W, X  # noqa: E402
import news_tone_gate as G  # noqa: E402

FROM = pd.Timestamp("2026-11-01"); EX = HERE.parent / "ea" / "phase5" / "EA_XAUUSD" / "Execution"
FRIEND = "Friend SMC M15"


def ea_model(fname, pre):
    """Read an exported model file back: (trees for ml_export.prob, XGBoost margin)."""
    src = (EX / fname).read_text()
    arr = lambda n, t: [t(v) for v in re.search(r"const \w+ " + n + r"\[\] = \{([^}]*)\};", src).group(1).split(",")]
    model = []
    for tag in ("LG", "XG", "ET"):
        F, T, Lf, Rt, V, Mo, C = (arr(f"{pre}_{tag}_{k}", t) for k, t in (("F", int), ("T", float), ("L", int), ("R", int), ("V", float), ("M", int), ("C", int)))
        model.append(([dict(f=F[i], t=T[i], l=Lf[i], r=Rt[i], v=V[i], mode=Mo[i] // 100, dl=(Mo[i] // 10) % 10, nz=Mo[i] % 10, cat=C[i]) for i in range(len(F))],
                      arr(f"{pre}_{tag}_ROOT", int)))
    base = arr("MLG_BASE", float) if pre == "MLG" else None
    return tuple(model), float(re.search(r"#define " + pre + r"_XGB_MARGIN (\S+)", src).group(1)), base


def build(p1, p5):
    t, last = LW.members(p1, p5)
    sess = t.strategy.isin(["12h buy", "Donchian H4", "News drift"])
    t = t[~sess | t.in_session_brain].assign(side=lambda d: R.side_str(d.side))
    m = L.load(p1); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge)
    k0 = m.index.searchsorted(pd.Timestamp("2026-09-01")); mm = m.iloc[k0:]; cl = closed[k0:]; extra = []
    fs = FS.signals(mm); ix = mm.index.values; e_ = fs.ei.values.astype(np.int64)
    fs = fs.assign(xi=np.minimum(np.searchsorted(ix, ix[e_] + np.timedelta64(24, "h")) - 1, len(ix) - 1))
    for name, sig in (("Williams breakout", W.williams(mm)), ("EMT M5", EM.signals(mm)), ("Order block strong", OB.signals(mm)["strong"]),
                      ("Volume profile H1", VP.signals(mm, np.ones(len(mm)))), (FRIEND, fs)):
        N.MIN_RISK = 0.05 if name == FRIEND else 1.5
        x = R.keep_open(mm, cl, sig)
        if name == FRIEND:
            x = FS.cap_per_day(x)
        extra.append(x.assign(strategy=name, w=1.0, side=R.side_str(x.side))[R.COLS])
    N.MIN_RISK = 1.5
    allt = pd.concat([t[R.COLS]] + extra).sort_values("t_in").reset_index(drop=True)
    return m, allt[allt.t_in >= FROM].reset_index(drop=True), last


def probs(m, allt, tone_csv):
    hist = pd.read_csv(M.ALL, parse_dates=["t_in", "t_out"]); c = ["strategy", "t_in", "t_out", "side", "entry", "stop", "r"]
    rows = pd.concat([hist[c], allt[c]]).reset_index(drop=True)
    F = M.features(m, rows.assign(strategy=rows.strategy.where(rows.strategy.isin(M.MEMBERS), "12h buy")), M.news_server()).iloc[len(hist):].reset_index(drop=True)
    a = V2.numeric(F[M.FEATS_A]); nw = G.tone_inputs(G.load_tone(tone_csv), G.utc_day(allt.t_in.values), F.side.values)
    m23, mg23, base = ea_model("CMlGate_model.mqh", "MLG"); m26, mg26, _ = ea_model("CMlNews_model.mqh", "MLN")
    low = allt.strategy.isin(A.LOWER).values; p23 = np.full(len(allt), np.nan); p26 = p23.copy()
    for i in np.flatnonzero(low):
        x = list(a.iloc[i].values.astype(float)); p23[i] = X.prob(m23, x, mg23)
        p26[i] = X.prob(m26, x + list(nw.iloc[i].values), mg26) if not np.isnan(nw.news_tone_1d[i]) else p23[i]   # no news inputs = the 23-input model, as in the EA
    b = allt.strategy.map({M.MEMBERS[k]: v for k, v in enumerate(base)}).values
    return low & (p23 < b), low & (p26 < b), int(nw.news_tone_1d.notna()[low].sum()), int(low.sum())


def summary(k, last, size, risk, cap):
    n = np.array([R.lots(size, abs(e - s), risk * w, cap) for e, s, w in zip(k.entry, k.stop, k.w)]); usd = n * k.usd_001.values
    opn = (k.t_out >= last - pd.Timedelta(minutes=1)).values; cl = ~opn & (n > 0)
    day = pd.Series(usd, index=pd.DatetimeIndex(k.t_out).normalize()).groupby(level=0).sum()
    eq = pd.Series(usd, index=k.t_out.values).sort_index().cumsum(); dd = float((eq - eq.cummax().clip(lower=0)).min()) if len(eq) else 0.0
    return dict(trades=int((n > 0).sum()), wins=int((cl & (usd > 0)).sum()), losses=int((cl & (usd <= 0)).sum()), open=int((opn & (n > 0)).sum()),
                usd=round(float(usd.sum()), 0), pct=round(float(usd.sum()) / size * 100, 2), worst_day=round(float(day.min()), 0) if len(day) else 0.0,
                best_day=round(float(day.max()), 0) if len(day) else 0.0, max_drawdown=round(dd, 0), r=round(float(k.r[n > 0].sum()), 2)), usd


def main(p1, p5, tone_csv):
    m, allt, last = build(p1, p5); g23, g26, n_news, n_low = probs(m, allt, tone_csv)
    A.LOWER = list(set(A.LOWER) | {"EMT M5", FRIEND}); fr = (allt.strategy == FRIEND).values; res = dict(data_ends=str(last), lower_signals=n_low, with_news_inputs=n_news, bots={})
    for name, drop in (("v1.2", g23 | fr), ("v1.3", g23), ("v1.4", g26 | fr), ("All", g26)):
        k = A.one_at_a_time(allt[~drop].reset_index(drop=True)).sort_values("t_in").reset_index(drop=True)
        s100, usd = summary(k, last, 100000, 0.30, 100); s10, _ = summary(k, last, 10000, 0.30, 10)
        late = k.t_in >= "2026-11-30"; res["bots"][name] = dict(k100=s100, k10=s10, ml_skipped=int((drop & ~fr).sum()),
                                                               nov_1_29_usd=round(float(usd[~late.values].sum()), 0), nov30_on_usd=round(float(usd[late.values].sum()), 0),
                                                               by_strategy={a_: [int(len(b_)), round(float(usd[b_.index].sum()), 0)] for a_, b_ in k.groupby("strategy")})
        k.assign(usd_100k=usd.round(2))[["strategy", "t_in", "t_out", "side", "entry", "stop", "r", "usd_100k"]].to_csv(HERE / "validation" / f"final-bot-replay-{name.replace('.', '')}-2026-12-11.csv", index=False)
        print(name, s100, "10K:", s10["usd"], s10["trades"], flush=True)
    (HERE.parent / "reports" / "final-bot-replay-2026-12-11.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res["bots"]["v1.2"]["by_strategy"])); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3]))
