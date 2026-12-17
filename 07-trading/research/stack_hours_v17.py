"""A497: more trades a day, swing and intraday together, inside the same risk limits (17 Dec 2026).

Akhil: "bot need to take swing and intraday both not only one, unlimited trades within risk and reward according to
the time zones and according to the limit". v1.6 already runs every time frame on its own. What still holds trades
back on the four lower frames (Donchian H1/M30, pullback M15/M5): (1) one trade per setup at a time (A336), so a new
signal on the same setup waits until the open one closes; (2) the session switch inp_DonchLastEntryHour=15 (server
time), so no lower-frame entries after 15:59 server = New York afternoon.

Replay: the four lower lists are rebuilt on OANDA prices with up to K trades open per setup (K = 1, 2, 3, 5) and the
last entry hour 15 / 18 / 23; the other setups stay as the v1.5 list (research/quick_exits_v15.v15_entries). All go
through the v1.6 account model (research/all_tf_v16.account): 0.30% risk x weight, min-lot skip, $150 day loss stop,
2% open-risk cap. Exits and costs as the research lists (0.20 per oz). Not modelled: the A443 tree gate.
Usage (from 07-trading): python3 research/stack_hours_v17.py /tmp/oanda_m1.parquet [out_dir]
Demo only. Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import all_tf_v16 as A  # noqa: E402
import brain_v7 as B7  # noqa: E402
import live_gates as L  # noqa: E402
import new_families as N  # noqa: E402
import quick_exits_v15 as Q  # noqa: E402
import scalp_trend as S  # noqa: E402

KS, HOURS = (1, 2, 3, 5), (15, 18, 23)


@njit(cache=True)
def _run_k(o, h, l, closed, ei, side, stop_px, stop_dist, xi, spread, min_risk, kmax):
    """new_families._run with up to kmax trades of this setup open at once (kmax = 1 is the same rule as the EA now)."""
    n = len(o); m = len(ei); k_ = np.empty(m, np.int64); a_ = np.empty(m, np.int64); b_ = np.empty(m, np.int64)
    en_ = np.empty(m); st_ = np.empty(m); ex_ = np.empty(m); c = 0; ends = np.full(kmax, -1, np.int64); lastbar = -1
    for k in range(m):
        i = ei[k]; x = xi[k]
        if i >= n or x >= n or x <= i or closed[i] or i == lastbar:
            continue
        busy = 0; slot = -1
        for q in range(kmax):
            if ends[q] >= i:
                busy += 1
            elif slot < 0:
                slot = q
        if busy >= kmax:
            continue
        long = side[k] > 0; en = o[i] + spread if long else o[i]
        if not np.isnan(stop_px[k]):
            st = stop_px[k]
        else:
            st = en - stop_dist[k] if long else en + stop_dist[k]
        risk = en - st if long else st - en
        if not risk >= min_risk:
            continue
        ex = np.nan; j = i
        while j < x:
            if long:
                if l[j] <= st:
                    ex = min(st, o[j]) if j > i else st; break
            else:
                if h[j] + spread >= st:
                    ex = max(st, o[j] + spread) if j > i else st; break
            j += 1
        if np.isnan(ex):
            ex = o[x] if long else o[x] + spread; j = x
        k_[c] = k; a_[c] = i; b_[c] = j; en_[c] = en; st_[c] = st; ex_[c] = ex; c += 1; ends[slot] = j; lastbar = i
    return k_[:c], a_[:c], b_[:c], en_[:c], st_[:c], ex_[:c]


def trades_k(m, closed, sig, kmax) -> pd.DataFrame:
    f = lambda col: sig[col].values.astype(float)
    k, a, b, en, st, ex = _run_k(m.open.values, m.high.values, m.low.values, closed, sig.ei.values.astype(np.int64), sig.side.values.astype(np.int64),
                                 f("stop_px"), f("stop_dist"), sig.xi.values.astype(np.int64), N.SPREAD, N.MIN_RISK, kmax)
    side = sig.side.values[k]; pnl = (ex - en) * side
    return pd.DataFrame(dict(t_in=m.index[a], t_out=m.index[b], side=side, entry=np.round(en, 2), stop=np.round(st, 2), r=pnl / np.abs(en - st)))


def lower_signals(m) -> dict:
    """The four lower-frame signal lists before the session filter (targets: Donchian none, pullbacks exit on the H4 trend end)."""
    times, state = S.h4_state(m)
    return {"Donchian H1": S.with_trend(m, N.donchian(m, "1h"), times, state), "Donchian M30": S.with_trend(m, N.donchian(m, "30min"), times, state),
            "Pullback M15": B7.entry_exit(m, "15min", times, state), "Pullback M5": B7.entry_exit(m, "5min", times, state)}


def lower_list(m, closed, sigs, kmax, last_hour) -> pd.DataFrame:
    hour = m.index.hour.values; out = []
    for name, sig in sigs.items():
        s = sig[(sig.ei.values < len(m))]; s = s[hour[s.ei.values] <= last_hour].reset_index(drop=True)
        if not {"stop_px", "stop_dist"} <= set(s.columns):
            continue
        t = trades_k(m, closed, s, kmax); out.append(t.assign(name=name, w=Q.LOWER[name], setup=-1))
    return pd.concat(out, ignore_index=True)


def events_file(m) -> str:
    """The research event file when present; otherwise US payrolls by rule (first Friday, 08:30 New York) and the
    ISM/ADP dates live_gates adds itself. Same file for every scenario, so the comparison stays fair."""
    if Path(L.EVENTS).exists():
        return L.EVENTS
    out = []
    for p in pd.period_range(m.index[0], m.index[-1], freq="M"):
        fri = next(d for d in pd.date_range(p.start_time, p.end_time) if d.dayofweek == 4)
        out.append(pd.Timestamp(f"{fri.date()} 08:30", tz="America/New_York").tz_convert("UTC"))
    f = "/tmp/nfp_events.csv"; pd.DataFrame(dict(event_utc=out)).to_csv(f, index=False); print("event file missing: payrolls by rule only", flush=True)
    return f


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    base = Q.v15_entries(m); upper = base[~base.name.isin(Q.LOWER)]; sigs = lower_signals(m)
    res = {}
    a = A.account(base, None, False, False); res["v1.6 live (research lists)"] = A.score(a)
    for hr in HOURS:
        for k in KS:
            low = lower_list(m, closed, sigs, k, hr); low = low[low.t_in.dt.year >= Q.FIRST]
            t = pd.concat([upper, low[upper.columns.intersection(low.columns)]], ignore_index=True).sort_values("t_in").reset_index(drop=True)
            name = f"up to {k} per setup, last entry hour {hr}"; a = A.account(t, None, False, False); res[name] = A.score(a)
            for y in range(Q.FIRST, 2027):
                ay = a[a.t_in.dt.year == y]; res[name].setdefault("years", {})[y] = round(float(ay.usd.sum()), 0)
    for name, r in res.items():
        print("ROW", name, [r[k] for k in ("trades", "per_day", "days_with_trade", "win", "usd", "max_dd", "worst_day")], "SKIPS", r["skipped"], flush=True)
        for tf, v in r["per_tf"].items():
            print("TF", name, tf, v)
        if "years" in r:
            print("YEARS", name, r["years"])
    (out / "stack-hours-v17-2026-12-17.json").write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
