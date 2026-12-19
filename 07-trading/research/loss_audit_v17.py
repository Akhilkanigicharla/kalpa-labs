"""A500: where does the v1.7 gold bot lose? (19 Dec 2026, Akhil: "1 win, 4 losses, -250").

Read-only research on public OANDA gold 1-minute prices (2009 to the latest month on Hugging Face). Four parts:
  1. v1.7 as on the demo (2x min-lot rule, lower trend setups 2 per setup, any hour): per setup, per hour, per year;
     expectancy (R and $), profit factor, win rate, max drawdown, with 0.20 spread and a 0.40 stress.
  2. Time split as an out-of-sample check: 2016-2020, 2021-2024, 2025 on, last 12 months.
  3. The replay's own trades from 10 Dec 2026 on, to set beside the demo's six closed trades.
  4. Volume profile H1 exits (the setup behind the demo's three losses): 24 h timer (now) vs 48 h, 72 h,
     stop/target only (10 days), and stop to breakeven once price is 1R in profit (24 h and 72 h).
Usage (from 07-trading): python3 research/loss_audit_v17.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import all_tf_v16 as A  # noqa: E402
import live_gates as L  # noqa: E402
import min_lot_v17 as ML  # noqa: E402
import new_families as N  # noqa: E402
import quick_exits_v15 as Q  # noqa: E402
import stack_hours_v17 as S  # noqa: E402
import volume_profile as VP  # noqa: E402

STRESS_EXTRA = 0.20          # second 0.20 of spread/slippage on top of the replay's 0.20


def pf(x: pd.Series) -> float | None:
    w, l = x[x > 0].sum(), -x[x <= 0].sum()
    return round(float(w / l), 2) if l > 0 else None


def block(d: pd.DataFrame) -> dict:
    if not len(d):
        return dict(trades=0)
    risk_usd = (abs(d.entry - d.stop) + Q.SPREAD) * d.lot * 100.0
    stress = d.usd - STRESS_EXTRA * d.lot * 100.0
    eq = d.sort_values("t_out").usd.cumsum()
    return dict(trades=int(len(d)), win=round(float((d.usd > 0).mean()), 3), avg_r=round(float(d.r.mean()), 3),
                usd=round(float(d.usd.sum()), 0), usd_per_trade=round(float(d.usd.mean()), 2), pf=pf(d.usd),
                usd_stress=round(float(stress.sum()), 0), pf_stress=pf(stress),
                avg_win=round(float(d.usd[d.usd > 0].mean()), 2) if (d.usd > 0).any() else None,
                avg_loss=round(float(d.usd[d.usd <= 0].mean()), 2) if (d.usd <= 0).any() else None,
                max_dd=round(float((eq.cummax() - eq).max()), 0), avg_risk_usd=round(float(risk_usd.mean()), 2))


def v17_account(m, closed):
    base = Q.v15_entries(m); upper = base[~base.name.isin(Q.LOWER)]
    low = S.lower_list(m, closed, S.lower_signals(m), 2, 23); low = low[low.t_in.dt.year >= Q.FIRST]
    t = pd.concat([upper, low[upper.columns.intersection(low.columns)]], ignore_index=True).sort_values("t_in").reset_index(drop=True)
    A.lots = ML.make_lots(2.0)
    return A.account(t, None, False, False)


def vp_exit(m, closed, sig: pd.DataFrame, hold_h: float, be_at: float | None) -> pd.DataFrame:
    """One trade at a time, market entry at bar ei; stop at the POC, target at the box height; stop first inside a bar.
    be_at: once the bar's best price is be_at x R in profit, the stop moves to entry + spread (checked from the next bar)."""
    o, h, l, c = m.open.values, m.high.values, m.low.values, m.close.values; idx = m.index.values; sp = Q.SPREAD
    rows = []; last = -1
    for k in range(len(sig)):
        i = int(sig.ei.iat[k]); s = int(sig.side.iat[k])
        if i <= last or i >= len(o) - 1 or closed[i]:
            continue
        x = min(int(np.searchsorted(idx, idx[i] + np.timedelta64(int(hold_h * 60), "m"))), len(o) - 1)
        en = o[i] + sp if s > 0 else o[i]; st = float(sig.stop_px.iat[k]); tg = float(sig.tgt_px.iat[k])
        risk = (en - st) * s
        if not risk >= N.MIN_RISK:
            continue
        stop = st; moved = False; ex = np.nan; j = i
        while j < x:
            if s > 0:
                if l[j] <= stop: ex = min(stop, o[j]) if j > i else stop; break
                if h[j] >= tg: ex = tg; break
                if be_at is not None and not moved and h[j] - en >= be_at * risk: stop = en + sp; moved = True
            else:
                if h[j] + sp >= stop: ex = max(stop, o[j] + sp) if j > i else stop; break
                if l[j] + sp <= tg: ex = tg; break
                if be_at is not None and not moved and en - (l[j] + sp) >= be_at * risk: stop = en - sp; moved = True
            j += 1
        if np.isnan(ex):
            ex = o[x] if s > 0 else o[x] + sp; j = x
        r = (ex - en) * s / risk; rows.append((m.index[i], m.index[j], r, risk, s, en, st)); last = j
    return pd.DataFrame(rows, columns=["t_in", "t_out", "r", "risk", "side", "entry", "stop"])


def vp_stats(t: pd.DataFrame) -> dict:
    f = lambda x: round(float(x.mean()), 3) if len(x) else None
    st = t.r - STRESS_EXTRA / t.risk
    return dict(trades=int(len(t)), win=round(float((t.r > 0).mean()), 3), r=f(t.r), r_stress=f(st), pf_r=pf(t.r),
                r_2009_2017=f(t.r[t.t_in < "2018-01-01"]), r_2018_2024=f(t.r[(t.t_in >= "2018-01-01") & (t.t_in < "2025-01-01")]),
                r_2025_on=f(t.r[t.t_in >= "2025-01-01"]), r_last12m=f(t.r[t.t_in >= t.t_in.max() - pd.Timedelta(days=365)]),
                trades_2025_on=int((t.t_in >= "2025-01-01").sum()))


def account_fixed(t: pd.DataFrame, factor: float = 2.0) -> pd.DataFrame:
    """A.account, but every trade is sized on the starting $10K (no compounding), as the demo is sized today on ~$9.8K."""
    import heapq
    t = t.sort_values("t_in").reset_index(drop=True).copy(); lots = ML.make_lots(factor)
    open_ = []; day_pnl = {}; rows = []
    for j in range(len(t)):
        tin = t.t_in.iat[j]
        while open_ and open_[0][0] <= tin:
            end, usd, risk_usd = heapq.heappop(open_); d = end.normalize(); day_pnl[d] = day_pnl.get(d, 0.0) + usd
        risk_px = abs(t.entry.iat[j] - t.stop.iat[j]); lot = lots(risk_px, A.START_BAL * A.RISK_PCT / 100.0 * t.w.iat[j])
        risk_usd = (risk_px + Q.SPREAD) * lot * 100.0; why = ""
        if day_pnl.get(tin.normalize(), 0.0) <= -A.DAY_LOSS: why = "day loss stop"
        elif lot <= 0: why = "min lot"
        elif sum(o[2] for o in open_) + risk_usd > A.START_BAL * A.OPEN_CAP_PCT / 100.0: why = "open-risk cap"
        usd = float(t.r.iat[j]) * risk_px * lot * 100.0 if not why else 0.0
        if not why: heapq.heappush(open_, (t.t_out.iat[j], usd, risk_usd))
        rows.append((why, lot, usd))
    t["skip"], t["lot"], t["usd"] = zip(*rows)
    return t


def fixed_report(name, a) -> dict:
    d = a[a.skip == ""]; last12 = d.t_in.max() - pd.Timedelta(days=365); days = len(pd.bdate_range(a.t_in.min(), a.t_in.max()))
    r = dict(all=block(d), per_day=round(len(d) / days, 2), skipped={k: int(v) for k, v in a.skip.value_counts().items() if k},
             p2016_2020=block(d[d.t_in < "2021-01-01"]), p2021_2024=block(d[(d.t_in >= "2021-01-01") & (d.t_in < "2025-01-01")]),
             p2025_on=block(d[d.t_in >= "2025-01-01"]), last12m=block(d[d.t_in >= last12]),
             per_setup_last12m={n: (int(len(g)), round(float(g.usd.sum()), 0)) for n, g in d[d.t_in >= last12].groupby("name")},
             per_setup={n: (int(len(g)), round(float(g.usd.sum()), 0), pf(g.usd)) for n, g in d.groupby("name")},
             years={int(y): round(float(g.usd.sum()), 0) for y, g in d.groupby(d.t_in.dt.year)})
    for k in ("all", "p2016_2020", "p2021_2024", "p2025_on", "last12m"):
        v = r[k]; print("FIXED", name, k, {x: v.get(x) for x in ("trades", "win", "usd", "usd_per_trade", "pf", "pf_stress", "usd_stress", "max_dd")}, flush=True)
    print("FIXED", name, "per_day", r["per_day"], "skipped", r["skipped"], flush=True)
    print("FIXED", name, "setups", r["per_setup"], flush=True)
    print("FIXED", name, "setups12m", r["per_setup_last12m"], flush=True)
    print("FIXED", name, "years", r["years"], flush=True)
    return r


def dd_pct(d: pd.DataFrame) -> float:
    s = d.sort_values("t_out"); bal = A.START_BAL + s.usd.cumsum(); peak = bal.cummax()
    return round(float(((peak - bal) / peak).max() * 100), 1)


def both_ways(name, t) -> dict:
    """The same trade list through the compounding account (A.account, as in A497/A499 and PR 129) and the fixed $10K one."""
    out = {}
    for how, a in (("compounding", A.account(t.sort_values("t_in").reset_index(drop=True), None, False, False)), ("fixed $10K", account_fixed(t))):
        d = a[a.skip == ""]; b = block(d); b["max_dd_pct"] = dd_pct(d); b["last12m_usd"] = round(float(d[d.t_in >= d.t_in.max() - pd.Timedelta(days=365)].usd.sum()), 0)
        b["years"] = {int(y): round(float(g.usd.sum()), 0) for y, g in d.groupby(d.t_in.dt.year)}
        out[how] = b
        print("BOTH", name, how, {k: b.get(k) for k in ("trades", "win", "usd", "pf", "usd_stress", "pf_stress", "max_dd", "max_dd_pct", "last12m_usd")}, flush=True)
        print("BOTHYEARS", name, how, b["years"], flush=True)
    return out


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    print("DATA", m.index.min(), m.index.max(), flush=True)
    a = v17_account(m, closed); d = a[a.skip == ""].copy()
    res = {"data_end": str(m.index.max()), "all": block(d)}
    print("ALL", res["all"], flush=True)
    res["per_setup"] = {n: block(g) for n, g in d.groupby("name")}
    for n, v in sorted(res["per_setup"].items(), key=lambda kv: kv[1].get("usd", 0)):
        print("SETUP", n, v, flush=True)
    last12 = d.t_in.max() - pd.Timedelta(days=365)
    res["per_setup_last12m"] = {n: block(g) for n, g in d[d.t_in >= last12].groupby("name")}
    for n, v in sorted(res["per_setup_last12m"].items(), key=lambda kv: kv[1].get("usd", 0)):
        print("SETUP12M", n, v, flush=True)
    res["periods"] = {"2016-2020": block(d[d.t_in < "2021-01-01"]), "2021-2024": block(d[(d.t_in >= "2021-01-01") & (d.t_in < "2025-01-01")]),
                      "2025 on": block(d[d.t_in >= "2025-01-01"]), "last 12 months": block(d[d.t_in >= last12])}
    for k, v in res["periods"].items():
        print("PERIOD", k, v, flush=True)
    res["per_hour_utc"] = {int(h): block(g) for h, g in d.groupby(d.t_in.dt.hour)}
    for h, v in res["per_hour_utc"].items():
        print("HOUR", h, v["trades"], v.get("usd"), v.get("pf"), flush=True)
    res["years"] = {int(y): block(g) for y, g in d.groupby(d.t_in.dt.year)}
    for y, v in res["years"].items():
        print("YEAR", y, v["trades"], v.get("win"), v.get("usd"), v.get("pf"), v.get("max_dd"), flush=True)
    res["min_lot_trades"] = block(d[d.lot == 0.01])
    res["skipped"] = {k: int(v) for k, v in a.skip.value_counts().items() if k}
    recent = a[a.t_in >= "2026-12-10"][["t_in", "t_out", "name", "side", "entry", "stop", "r", "lot", "usd", "skip"]]
    res["replay_since_10_dec"] = json.loads(recent.to_json(orient="records", date_format="iso"))
    print("RECENT\n" + recent.to_string(), flush=True)
    # 4. Volume profile H1 exits
    sig = VP.signals(m, np.ones(len(m)))
    res["vp_exits"] = {}
    for name, hold, be in (("24h timer (now)", 24, None), ("48h timer", 48, None), ("72h timer", 72, None), ("stop/target only, 10 days", 240, None),
                           ("24h, breakeven at +1R", 24, 1.0), ("72h, breakeven at +1R", 72, 1.0), ("72h, breakeven at +0.5R", 72, 0.5)):
        t = vp_exit(m, closed, sig, hold, be); res["vp_exits"][name] = vp_stats(t); print("VP", name, res["vp_exits"][name], flush=True)
    # 5. The demo's real size: every trade sized on $10K, no compounding; fixes tested the same way
    t = a.drop(columns=["skip", "lot", "usd"])
    vp72 = vp_exit(m, closed, sig, 72, None); vp72 = vp72[vp72.t_in.dt.year >= Q.FIRST]
    vp72 = vp72.assign(name="Volume profile H1", w=float(t[t.name == "Volume profile H1"].w.iloc[0]), setup=-1)[["t_in", "t_out", "side", "entry", "stop", "r", "name", "w", "setup"]]
    variants = {"v1.7 now": t, "no EMT": t[t.name != "EMT M5"],
                "no EMT, VP 72h": pd.concat([t[~t.name.isin(["EMT M5", "Volume profile H1"])], vp72], ignore_index=True),
                "no EMT, no VP": t[~t.name.isin(["EMT M5", "Volume profile H1"])],
                "no EMT, no VP, no News drift": t[~t.name.isin(["EMT M5", "Volume profile H1", "News drift"])]}
    res["fixed_10k"] = {k: fixed_report(k, account_fixed(v)) for k, v in variants.items()}
    # 6. Reconcile with PR 129 (compounding baseline +$26,365): one list, both account models, with and without EMT
    A.lots = ML.make_lots(2.0)
    res["both_ways"] = {k: both_ways(k, variants[k]) for k in ("v1.7 now", "no EMT")}
    (out / "loss-audit-v17-2026-12-19.json").write_text(json.dumps(res, indent=1, default=str))
    d.to_csv(out / "loss-audit-v17-trades.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
