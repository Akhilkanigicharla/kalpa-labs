"""A383: latest-week trade list and a 2026 forward check on MetaQuotes-Demo data, frozen settings.

Rules: research/validation/week-list-forward-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/week_list.py /tmp/gold_m1_stitched.parquet /tmp/hx [mix|brain]
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
OUT = HERE.parent / "reports" / "week-list-forward-2026-12-05.json"
CSV = HERE / "validation" / "week-trades-2026-11-30_to_12-04.csv"
OLD_MIX = [("fresh_v", "long", "1h"), ("fresh_v", "long", "2h"), ("fresh_v", "short", "2h"), ("fresh_v", "long", "4h"),
           ("qm", "long", "1h"), ("qm", "long", "4h"), ("qm", "short", "1h")]
REBUILT = [("fresh_v", "long", "12h")]
WEEK, FWD, COST = pd.Timestamp("2026-11-30"), pd.Timestamp("2026-01-10"), 0.40
IST = pd.Timedelta("5h30min")


def real(x, side):
    """Oriented price back to a real gold price (shorts are simulated on 1/price)."""
    return x if side == "long" else 1.0 / x


def describe(t: pd.DataFrame, d: pd.DataFrame, m1s: pd.DataFrame, tf: str, side: str, rr: float, name: str) -> pd.DataFrame:
    """Real prices, exit reason and minute-level times for a stream's trades (t from ea_order.run / run_live)."""
    from winner_anatomy import srv_to_utc
    step = pd.Timedelta(tf); rows = []
    mt, ml, mh = m1s.index.values, m1s.low.values, m1s.high.values
    for r in t.itertuples():
        tgt_o = r.entry + rr * (r.entry - r.stop)
        why = "stop" if r.exit <= r.stop else ("target" if r.exit >= tgt_o else "time")
        en, st, tg, xp = (real(v, side) for v in (r.entry, r.stop, tgt_o, r.exit))

        def touch(bar, level, below):
            i, j = np.searchsorted(mt, np.datetime64(bar)), np.searchsorted(mt, np.datetime64(bar + step))
            hit = np.flatnonzero(ml[i:j] <= level) if below else np.flatnonzero(mh[i:j] >= level)
            return pd.Timestamp(mt[i + hit[0]]) if len(hit) else bar
        long = side == "long"
        t_in = touch(r.t_in, en, long)                      # a buy limit fills when price comes down to it
        if why == "time":
            t_out = r.t_out + step
        else:
            t_out = max(touch(r.t_out, xp, (why == "stop") == long), t_in)
        still_open = bool(why == "time" and r.t_out == d.index[-1])
        u_in, u_out = srv_to_utc(pd.DatetimeIndex([t_in]))[0], srv_to_utc(pd.DatetimeIndex([t_out]))[0]
        rows.append(dict(stream=name, side="buy" if long else "sell", entry_ist=u_in + IST, entry_server=t_in, entry=round(en, 2), stop=round(st, 2),
                         target=round(tg, 2), exit_ist=u_out + IST, exit_server=t_out, exit=round(xp, 2),
                         result="open at data end" if still_open else why, r=round(float(r.r), 2),
                         usd_per_001_lot=round((xp - en) * (1 if long else -1) - COST, 2)))
    return pd.DataFrame(rows)


def summary(t: pd.DataFrame) -> dict:
    return dict(trades=int(len(t)), win=round(float((t.r > 0).mean()), 3) if len(t) else None, r=round(float(t.r.mean()), 3) if len(t) else None,
                total_r=round(float(t.r.sum()), 1) if len(t) else 0.0)


def load(path):
    import scalp14 as S
    from winner_anatomy import utc_to_srv
    m1u = S.load_m1(path); m1s = m1u.copy(); m1s.index = utc_to_srv(m1s.index)
    return m1u, m1s[~m1s.index.duplicated()].sort_index()


def mix(path, res):
    import ea_order as EO, scalp14 as S
    m1u, m1s = load(path); week = []
    for group, streams in (("old live mix", OLD_MIX), ("rebuilt bot", REBUILT)):
        fwd = []
        for setup, side, tf in streams:
            d = EO.oriented(m1s.resample(tf).agg(S.AGG).dropna(), side); z = EO.zones(d, setup)
            t = EO.run_live(d, z, tf, side, COST, rr=2.0); name = f"{setup} {side} {tf}"
            t26 = t[t.t_in >= FWD]; res[f"2026 {name}"] = summary(t26); fwd.append(t26)
            w = t[t.t_in >= WEEK]
            if len(w):
                x = describe(w, d, m1s, tf, side, 2.0, name); x.insert(0, "bot", group); week.append(x)
            print(group, name, res[f"2026 {name}"], "week:", len(w), flush=True)
        res[f"2026 {group} (all streams)"] = summary(pd.concat(fwd))
    wk = pd.concat(week, ignore_index=True) if week else pd.DataFrame()
    res["data_end_server"] = str(m1s.index[-1]); res["data_end_utc"] = str(m1u.index[-1])
    return wk


def brain(path, root, res):
    import ea_order as EO
    import quant_brain as B, quant_brain2 as Q
    m1u, m1s = load(path); streams, pool = Q.build(m1s); X = Q.features(pool, m1u, root)
    B.FIRST_YEAR = 2026
    s, cut = Q.score(pool, X); yr = pd.DatetimeIndex(pool.t).year.values
    res["brain_inputs_empty_in_2026"] = [c for c in X.columns if X[c][yr == 2026].isna().all()]
    week = []
    for label, mask in (("no brain", yr == 2026), ("brain best 10%", (yr == 2026) & (s >= cut["B10"]))):
        allt = []
        for sid, st in enumerate(streams):
            zi = pool.zi.values[mask & (pool.sid.values == sid)]
            if len(zi) == 0:
                continue
            zk, top, stop = st["z"]
            t = EO.run(st["d"], (zk[zi], top[zi], stop[zi]), st["tf"], st["side"], COST, rr=Q.RR); t = t[t.t_in >= FWD]
            allt.append(t)
            w = t[t.t_in >= WEEK]
            if label != "no brain" and len(w):
                x = describe(w, st["d"], m1s, st["tf"], st["side"], Q.RR, f"{st['setup']} {st['side']} {st['tf']}"); x.insert(0, "bot", "brain v2 best 10% (1R)"); week.append(x)
        a = pd.concat(allt) if allt else pd.DataFrame(columns=["r", "t_in"])
        res[f"2026 {label} (40 streams, 1R)"] = summary(a); res[f"week {label} (40 streams, 1R)"] = summary(a[a.t_in >= WEEK])
        print(label, res[f"2026 {label} (40 streams, 1R)"], "week", res[f"week {label} (40 streams, 1R)"], flush=True)
    return pd.concat(week, ignore_index=True) if week else pd.DataFrame()


def main(path, root, what="mix brain"):
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    parts = [pd.read_csv(CSV)] if CSV.exists() else []
    if "mix" in what:
        parts = [p[p.bot.str.startswith("brain")] for p in parts] + [mix(path, res)]
    if "brain" in what:
        parts = [p[~p.bot.str.startswith("brain")] for p in parts] + [brain(path, root, res)]
    wk = pd.concat([p for p in parts if len(p)], ignore_index=True) if any(len(p) for p in parts) else pd.DataFrame()
    if len(wk):
        wk["entry_ist"] = pd.to_datetime(wk.entry_ist); wk = wk.sort_values(["bot", "entry_ist"]); wk.to_csv(CSV, index=False)
    OUT.write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(main(a[0], a[1], " ".join(a[2:]) or "mix brain"))
