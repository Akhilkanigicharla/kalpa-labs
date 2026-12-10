"""A468: the friend's "A+ SMC/ICT + EMA 9/21" XAUUSD M15 EA (research/friend/APlus_SMC_EMA_M15.mq5), OnTick transcribed
line for line and run through the A408 simulator on gold 2009-2026 (trial 611).
Rules: research/validation/friend-smc-2026-12-10.md section 1 (committed before results, 6fab2e0).
Usage (from 07-trading): python3 research/friend_smc.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import new_families as N  # noqa: E402

OUT = HERE.parent / "reports" / "friend-smc-2026-12-10.json"
PIV, MAXWAIT, RR, BUF, S0, S1, CAP = 2, 12, 5.0, 0.10, 13, 19, 2


def utc_hour(server_times: pd.DatetimeIndex) -> np.ndarray:
    ny = (server_times - pd.Timedelta("7h")).tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
    return ny.tz_convert("UTC").hour.values


def signals(m: pd.DataFrame) -> pd.DataFrame:
    f = m.resample("15min").agg(N.AGG).dropna(); o, h, l, c = (f[x].values for x in ("open", "high", "low", "close"))
    e9 = f.close.ewm(span=9, adjust=False).mean().values; e21 = f.close.ewm(span=21, adjust=False).mean().values
    pc = np.r_[np.nan, c[:-1]]; tr = np.where(np.isnan(pc), h - l, np.maximum.reduce([h - l, np.abs(h - pc), np.abs(l - pc)]))
    atr = pd.Series(tr).rolling(14).mean().values
    h1 = m.resample("1h").agg(N.AGG).dropna(); H9 = h1.close.ewm(span=9, adjust=False).mean(); H21 = h1.close.ewm(span=21, adjust=False).mean()
    t = f.index; uh = utc_hour(t); idx = m.index.values; rows = []
    swH = swL = None; armL = armS = False; sweepLo = sweepHi = tgtH = tgtL = runLo = runHi = 0.0; fvgL = fvgS = False; ageL = ageS = 0
    h1t = h1.index.values
    for i in range(2 * PIV + 4 + 60, len(f) - 1):                      # bar i = shift 1 (just closed); bar i+1 = shift 0
        cc = i - PIV                                                   # centre = shift 1 + PIV
        isH = all(h[j] < h[cc] for j in range(i - 2 * PIV, i + 1) if j != cc)
        isL = all(l[j] > l[cc] for j in range(i - 2 * PIV, i + 1) if j != cc)
        if isH:
            swH = h[cc]
        if isL:
            swL = l[cc]
        h1v, l1v, c1v, h3, l3 = h[i], l[i], c[i], h[i - 2], l[i - 2]
        bullF, bearF = l1v > h3, h1v < l3
        if not armL and swL is not None and l1v < swL and c1v > swL and swH is not None:
            armL, sweepLo, tgtH, runLo, fvgL, ageL = True, l1v, swH, l1v, False, 0
        elif armL:
            ageL += 1; runLo = min(runLo, l1v); fvgL = fvgL or bullF
            if l1v < sweepLo or ageL > MAXWAIT:
                armL = False
        if not armS and swH is not None and h1v > swH and c1v < swH and swL is not None:
            armS, sweepHi, tgtL, runHi, fvgS, ageS = True, h1v, swL, h1v, False, 0
        elif armS:
            ageS += 1; runHi = max(runHi, h1v); fvgS = fvgS or bearF
            if h1v > sweepHi or ageS > MAXWAIT:
                armS = False
        a = atr[i]
        if not np.isfinite(a) or a <= 0:
            continue
        b0 = t.values[i + 1]; k1 = int(np.searchsorted(h1t, b0, "right")) - 2   # last CLOSED H1 bar before bar 0's H1 bar
        if k1 < 0:
            continue
        h1Bull = H9.iat[k1] > H21.iat[k1]; inS = S0 <= uh[i + 1] < S1
        chL = armL and c1v > tgtH; chS = armS and c1v < tgtL
        okL = chL and inS and e9[i] > e21[i] and h1Bull and fvgL
        okS = chS and inS and e9[i] < e21[i] and (not h1Bull) and fvgS
        if chL:
            armL = False
        if chS:
            armS = False
        if not (okL or okS):
            continue
        ei = int(np.searchsorted(idx, b0))
        if ei >= len(idx) - 1:
            continue
        s = 1 if okL else -1; stop = runLo - BUF * a if okL else runHi + BUF * a
        xi = min(int(np.searchsorted(idx, idx[ei] + np.timedelta64(60, "D"))), len(idx) - 1)
        rows.append((ei, s, stop, xi))
    e, s, sp, x = (np.array(v) for v in zip(*rows))
    sig = N._sig(e, s, x, stop_px=sp.astype(float), tgt_r=np.full(len(e), RR))
    return sig


def cap_per_day(t: pd.DataFrame) -> pd.DataFrame:
    """The EA's InpMaxTradesPerDay: keep the first CAP trades of each server day."""
    t = t.sort_values("t_in"); return t[t.groupby(t.t_in.dt.normalize()).cumcount() < CAP]


def stats(t, weeks, split):
    N.SPLIT = pd.Timestamp(split); return N.stats(t, weeks)


def main(path):
    import live_gates as L
    m = L.load(path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge)
    sig = signals(m); N.MIN_RISK = 0.05                 # the EA has no minimum stop (only the broker stop level)
    full = cap_per_day(N.trades(m, closed, sig, N.SPREAD)); stress = cap_per_day(N.trades(m, closed, sig, N.STRESS))
    weeks = (full.t_in.max() - full.t_in.min()).days / 7
    s = stats(full, weeks, "2018-01-01"); s["r_stress"] = round(float(stress.r.mean()), 3); s["passed"] = N.passes(s); s["signals"] = int(len(sig))
    w = full[(full.t_in >= "2021-01-01") & (full.t_in < "2026-11-01")]
    s["friend_window_2021_oct2026"] = dict(trades=int(len(w)), win=round(float((w.r > 0).mean()), 3), r=round(float(w.r.mean()), 3),
                                           pf=round(float(w.r[w.r > 0].sum() / -w.r[w.r <= 0].sum()), 2) if (w.r <= 0).any() else None,
                                           by_year={int(y): round(float(g.r.mean()), 3) for y, g in w.groupby(w.t_in.dt.year)})
    print(s, flush=True)
    full.assign(r=full.r.round(3)).to_csv(HERE / "validation" / "friend-smc-trades-2009-2026.csv", index=False)
    OUT.write_text(json.dumps({"611 friend A+ SMC EMA M15": s}, indent=1, default=float)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
