"""A421: three enhancements to the all-timeframes brain (A420): earned size (walk-forward Kelly weights), a daily ADX
trend gate on the lower timeframes, cushion sizing in the account. All seven combinations on the E8 replay.

Rules: research/validation/brain-enhance-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/brain_enhance.py /tmp/gold_m1_stitched_srv.parquet
Research only, not investment advice."""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import brain_v3 as V  # noqa: E402
import brain_v7 as B7  # noqa: E402
import e8_account as E  # noqa: E402
import live_gates as L  # noqa: E402
import new_families as N  # noqa: E402

OUT = HERE.parent / "reports" / "brain-enhance-2026-12-05.json"
ALL = HERE / "validation" / "all-timeframes-brain-trades-2009-2026.csv"
CSV = HERE / "validation" / "brain-enhance-trades-2009-2026.csv"
SESSION = ("12h buy", "Donchian H4", "News drift"); REF = "12h buy"
MIN_N, ADX_N, ADX_MIN = 100, 14, 25.0
NAMES = {"k": "earned size", "g": "ADX gate", "c": "cushion sizing"}


def adx(high, low, close, n: int = ADX_N) -> np.ndarray:
    """Wilder's ADX; NaN until 2n - 1 bars exist."""
    high, low, close = (np.asarray(x, float) for x in (high, low, close)); out = np.full(len(high), np.nan)
    if len(high) < 2 * n:
        return out
    up = high[1:] - high[:-1]; dn = low[:-1] - low[1:]
    pdm = np.where((up > dn) & (up > 0), up, 0.0); mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = np.maximum(high[1:] - low[1:], np.maximum(np.abs(high[1:] - close[:-1]), np.abs(low[1:] - close[:-1])))

    def wilder(x):
        o = np.full(len(x), np.nan); s = x[:n].sum(); o[n - 1] = s
        for i in range(n, len(x)):
            s = s - s / n + x[i]; o[i] = s
        return o

    t, p, q = wilder(tr), wilder(pdm), wilder(mdm)
    with np.errstate(divide="ignore", invalid="ignore"):
        pdi = 100 * p / t; mdi = 100 * q / t; dx = np.where(pdi + mdi > 0, 100 * np.abs(pdi - mdi) / (pdi + mdi), 0.0)
    j = 2 * n - 2; a = dx[n - 1:j + 1].mean(); out[j + 1] = a          # dx[j] belongs to bar j + 1
    for j in range(2 * n - 1, len(dx)):
        a = (a * (n - 1) + dx[j]) / n; out[j + 1] = a
    return out


def adx_d1(m: pd.DataFrame) -> pd.Series:
    """ADX(14) of each completed server-time day, stamped with the moment it is known (the next midnight)."""
    d = m.resample("1D").agg(N.AGG).dropna()
    return pd.Series(adx(d.high.values, d.low.values, d.close.values), index=d.index + pd.Timedelta(days=1))


def gate(t: pd.DataFrame, a: pd.Series) -> np.ndarray:
    """Keep mask: session-brain members always; lower timeframes only when the last completed day's ADX is above 25."""
    i = np.searchsorted(a.index.values, t.t_in.values, side="right") - 1
    v = np.where(i >= 0, a.values[np.clip(i, 0, None)], np.nan)
    return t.strategy.isin(SESSION).values | (v > ADX_MIN)


def kelly(r: pd.Series) -> float:
    return float(r.mean() / r.var())


def earned_at(t: pd.DataFrame, cut: pd.Timestamp) -> dict:
    """Weight of every lower-timeframe member from trades closed before `cut` only."""
    b = t.r[(t.strategy == REF) & (t.t_out < cut)]; out = {}
    for k in sorted(set(t.strategy) - set(SESSION)):
        a = t.r[(t.strategy == k) & (t.t_out < cut)]
        ok = len(a) >= MIN_N and len(b) >= MIN_N and a.mean() > 0 and b.mean() > 0
        out[k] = round(min(1.0, kelly(a) / kelly(b)), 4) if ok else 0.0
    return out


def earned(t: pd.DataFrame) -> pd.Series:
    """Per-trade weight: session members 1; lower timeframes re-sized each 1 January from their own past."""
    w = pd.Series(1.0, index=t.index); year = t.t_in.dt.year
    for y in range(int(year.min()), int(year.max()) + 1):
        for k, wk in earned_at(t, pd.Timestamp(year=y, month=1, day=1)).items():
            w[(t.strategy == k) & (year == y)] = wk
    return w


def variant(allb: pd.DataFrame, a: pd.Series, use_kelly: bool, use_gate: bool) -> pd.DataFrame:
    t = allb[gate(allb, a)].reset_index(drop=True) if use_gate else allb.copy()
    if use_kelly:
        t = t.assign(w=earned(t)); t = t[t.w > 0].reset_index(drop=True)
    return t


def e8(t: pd.DataFrame, risk: float, cushion: bool = False) -> dict:
    sec = lambda s: s.values.astype("datetime64[s]").astype("int64"); t = t.sort_values("t_in")
    ti, to, d, u, w = sec(t.t_in), sec(t.t_out), (t.entry - t.stop).abs().values, t.usd_001.values, t.w.values
    rows = pd.DataFrame([E.replay(ti, to, d, u, int(s.timestamp()), risk, V.NO_LIMIT, V.IDLE, w, cushion) for s in E.starts(pd.DatetimeIndex(t.t_in), V.FIRST, V.LAST)])
    x = E.tally(rows); x["idle"] = int((rows.outcome == "idle").sum()); return x


def main(path):
    allb = pd.read_csv(ALL, parse_dates=["t_in", "t_out"]).sort_values("t_in").reset_index(drop=True); a = adx_d1(L.load(path))
    sess = allb[allb.strategy.isin(SESSION)].reset_index(drop=True); res = dict(rows={}, adx_days_above=round(float((a.dropna() > ADX_MIN).mean()), 3)); lists = {}

    def row(name, t, cushion):
        res["rows"][name] = dict(B7.wsummary(t), e8={f"{r_:.2f}%": e8(t, r_, cushion) for r_ in (0.50, 0.30)}); lists[name] = t; print(name, res["rows"][name], flush=True)

    row("session brain", sess, False); row("session brain + cushion sizing", sess, True); row("all-timeframes brain (A420)", allb, False)
    combos = [c for n in (1, 2, 3) for c in itertools.combinations("kgc", n)]
    for c in combos:
        row(" + ".join(NAMES[x] for x in c), variant(allb, a, "k" in c, "g" in c), "c" in c)
    b = res["rows"]["session brain"]; names = [" + ".join(NAMES[x] for x in c) for c in combos]
    win = [n for n in names if res["rows"][n]["r_a_year"] > b["r_a_year"] and res["rows"][n]["e8"]["0.50%"]["passed"] >= b["e8"]["0.50%"]["passed"]]
    res["winners"] = win; res["pick"] = max(win, key=lambda n: res["rows"][n]["r_a_year"]) if win else None
    res["most_passes"] = max(names, key=lambda n: (res["rows"][n]["e8"]["0.50%"]["passed"], res["rows"][n]["r_a_year"]))
    res["weights_by_year"] = {str(y): earned_at(allb, pd.Timestamp(year=y, month=1, day=1)) for y in range(2010, 2028)}
    g = variant(allb, a, False, True); res["weights_by_year_gated"] = {str(y): earned_at(g, pd.Timestamp(year=y, month=1, day=1)) for y in range(2010, 2028)}
    res["kept_by_gate"] = {k: [int((g.strategy == k).sum()), int((allb.strategy == k).sum())] for k in sorted(set(allb.strategy) - set(SESSION))}
    print("winners", win, "pick", res["pick"], "most passes", res["most_passes"])
    out = lists[res["pick"] or res["most_passes"]]; out.assign(r=out.r.round(3)).to_csv(CSV, index=False); OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
