"""A559: what the big players hold, as a filter on v1.9 (23 Dec 2026, Akhil: "best algo traders and big whales institution
everything those need to cover"). Rules fixed before the run (research/quickwin-layer-2026-12-23.md section 3, trials
T0097-T0099).

Data (free, public):
  - CFTC Commitments of Traders, disaggregated futures, COMEX gold (code 088691): managed-money (hedge fund) longs and
    shorts each Tuesday, published the following Friday 15:30 New York. Used only from the Saturday after publication.
  - SPDR Gold Shares (GLD) daily tonnes held, when the sponsor's history file can be downloaded (else skipped and said so).
Central-bank buying is published quarterly by the World Gold Council as reports, not as a free data feed: left out.
  W1 crowding: skip v1.9 buys when hedge funds' net long (share of open interest) is in its top 10% of the last 3 years,
     and sells when it is in the bottom 10%.
  W2 follow the funds: skip trades against a strong 13-week change in hedge funds' net long (top or bottom third).
  W3 ETF flows: skip buys after a 20-day fall in GLD tonnes larger than 1%, sells after a rise larger than 1%.
Same account, costs, out-of-sample window and win rule as A557 (profit, worst drop, 2 of 3 blocks, at most 4 of 20
random skips of the same size reach its profit).
Usage (from 07-trading): python3 research/whale_positioning.py /tmp/oanda_m1.parquet COT.csv [GLD.csv] [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def cot_frame(csv_path) -> pd.DataFrame:
    """Columns needed from the CFTC disaggregated file -> weekly frame indexed by the first time it was public (UTC)."""
    d = pd.read_csv(csv_path, low_memory=False)
    code = d["CFTC_Contract_Market_Code"].astype(str).str.strip().str.zfill(6)
    d = d[code == "088691"].copy()
    d["date"] = pd.to_datetime(d["Report_Date_as_YYYY-MM-DD"])
    d = d.sort_values("date").drop_duplicates("date")
    oi = d["Open_Interest_All"].astype(float)
    net = d["M_Money_Positions_Long_All"].astype(float) - d["M_Money_Positions_Short_All"].astype(float)
    out = pd.DataFrame(dict(mm_net_share=(net / oi).values, mm_net=net.values), index=d["date"].values)
    out["pct3y"] = out.mm_net_share.rolling(156, min_periods=104).apply(lambda x: (x[:-1] < x[-1]).mean() if len(x) > 1 else np.nan, raw=True)
    out["chg13"] = out.mm_net_share - out.mm_net_share.shift(13)
    out.index = pd.DatetimeIndex(out.index) + pd.Timedelta(days=4, hours=23)      # Tuesday data -> usable Saturday 23:00
    return out


def gld_frame(csv_path) -> pd.DataFrame | None:
    if not csv_path or not Path(csv_path).exists():
        return None
    lines = Path(csv_path).read_text(errors="ignore").splitlines()
    start = next((i for i, x in enumerate(lines) if x.strip().lstrip("\ufeff").strip('"').strip().lower().startswith("date")), None)
    if start is None:
        print("GLD: no header line found; first lines:", lines[:3], flush=True)
        return None
    import io
    d = pd.read_csv(io.StringIO("\n".join(lines[start:])))
    d.columns = [str(c).strip().strip('"').strip() for c in d.columns]
    dc = next((c for c in d.columns if "date" in c.lower()), None); tc = next((c for c in d.columns if "tonne" in c.lower()), None)
    if dc is None or tc is None:
        print("GLD: columns not found:", list(d.columns)[:12], flush=True)
        return None
    g = pd.DataFrame({"t": pd.to_numeric(d[tc].astype(str).str.replace(",", ""), errors="coerce").values},
                     index=pd.to_datetime(d[dc], errors="coerce", dayfirst=True)).dropna().sort_index()
    g = g[~g.index.duplicated()]; g["chg20"] = g.t / g.t.shift(20) - 1
    g.index = g.index + pd.Timedelta(days=1, hours=23)                              # usable from the end of the next day
    return g


def at(frame: pd.DataFrame, times: pd.DatetimeIndex, col: str) -> np.ndarray:
    return frame[col].reindex(pd.DatetimeIndex(times), method="ffill").values


def masks(t: pd.DataFrame, cot: pd.DataFrame, gld: pd.DataFrame | None) -> dict:
    """Boolean 'skip' arrays per rule (True = skip the trade)."""
    s = t.side.values; ti = pd.DatetimeIndex(t.t_in)
    pct = at(cot, ti, "pct3y"); chg = at(cot, ti, "chg13")
    w1 = ((s > 0) & (pct >= 0.90)) | ((s < 0) & (pct <= 0.10))
    q = pd.Series(chg).expanding(min_periods=52).quantile(2 / 3).shift(1).values; ql = pd.Series(chg).expanding(min_periods=52).quantile(1 / 3).shift(1).values
    w2 = ((s > 0) & (chg <= ql)) | ((s < 0) & (chg >= q))
    out = {"W1 crowding": np.nan_to_num(w1, nan=0).astype(bool), "W2 follow the funds": np.nan_to_num(w2, nan=0).astype(bool)}
    if gld is not None:
        g = at(gld, ti, "chg20")
        out["W3 ETF flows"] = np.nan_to_num(((s > 0) & (g < -0.01)) | ((s < 0) & (g > 0.01)), nan=0).astype(bool)
    return out


def main(path, cot_csv, gld_csv=None, out_dir=None):
    sys.path.insert(0, str(HERE / "validation"))
    import brain_findings as BF
    import brain_sizing as BS
    import green_days as GD
    import live_gates as L
    import loss_audit_v17 as LA
    import meta_brain as MB
    import new_families as N
    import quant_ml_final as QF
    import stack_hours_v17 as S
    import topdown_brain as TB
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18 = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))[MB.COLS]
    t = BF.features(m, v18); oos = t.t_in.values >= np.datetime64(MB.FIRST_TEST); t16 = t.t_in.values >= np.datetime64("2016-01-01")
    k1 = np.where(oos, QF.q1_wild(t), True)
    cot = cot_frame(cot_csv); gld = gld_frame(gld_csv)
    res = {"periods": BS.PERIODS, "cot_weeks": int(len(cot)), "cot_to": str(cot.index.max()), "gld_used": gld is not None, "variants": {}}
    print("COT", len(cot), cot.index.min(), cot.index.max(), "GLD", gld is not None, flush=True)
    base = t[k1 & t16]; frames = []
    def acc(nm, sel):
        r, d = BS.account(nm, sel)
        for p_, (x, y) in BS.PERIODS.items():
            r[p_].update(GD.daily(d[(d.t_in >= x) & (d.t_in < y)]))
        res["variants"][nm] = r; frames.append(d)
    acc("v1.9", base); sk = masks(t, cot, gld); b0 = None
    rng = np.random.default_rng(55); ob = np.flatnonzero(base.t_in.values >= np.datetime64(MB.FIRST_TEST)); rule = {}
    for nm, skip in sk.items():
        sel = t[k1 & t16 & ~np.where(oos, skip, False)]; acc(nm, sel)
        b0 = res["variants"]["v1.9"][BS.MAIN]; v = res["variants"][nm][BS.MAIN]; real = v["usd_stress"]; n = len(base) - len(sel); rs = []
        for _ in range(20):
            k = np.ones(len(base), bool)
            if n > 0:
                k[rng.choice(ob, n, replace=False)] = False
            rs.append(TB.oos_usd(base[k]))
        blocks = sum(1 for p_ in TB.BLOCKS if res["variants"][nm][p_].get("usd_stress", -1e9) > res["variants"]["v1.9"][p_].get("usd_stress", -1e9))
        skipped_r = float(t.r_stress.values[k1 & t16 & oos & skip].mean()) if (k1 & t16 & oos & skip).any() else None
        rule[nm] = dict(skipped=int(n), skipped_avg_r_double_cost=round(skipped_r, 4) if skipped_r is not None else None, more_profit=bool(real > b0["usd_stress"]),
                        drop_not_bigger=bool(v["max_dd"] <= b0["max_dd"]), blocks_better=blocks, random_at_least_real=int(sum(x >= real for x in rs)))
        rule[nm]["wins"] = bool(rule[nm]["more_profit"] and rule[nm]["drop_not_bigger"] and blocks >= 2 and rule[nm]["random_at_least_real"] <= 4)
        print("RULE", nm, json.dumps(rule[nm]), flush=True)
    res["win_rule"] = rule; res["verdict"] = dict(winners=[n for n in rule if rule[n]["wins"]])
    print("VERDICT", res["verdict"], flush=True)
    (out / "whale-positioning-2026-12-23.json").write_text(json.dumps(res, indent=1, default=str))
    pd.concat(frames, ignore_index=True)[["variant", "t_in", "t_out", "name", "side", "entry", "stop", "r", "w", "lot", "usd"]].to_csv(out / "whale-positioning-account-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(main(a[0], a[1], a[2] if len(a) > 2 and a[2] != "-" else None, a[3] if len(a) > 3 else None))
