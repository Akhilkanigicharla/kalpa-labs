"""A384: gate-aware simulator at 1-minute resolution, checked against the live demo account.

Rules: research/validation/live-match-2026-12-05.md section 0 (written before this was run). Gate rules follow
the old CMixEngine.OnTick: a resting limit order is cancelled the moment a gate closes.
Usage (from 07-trading): python3 research/live_gates.py /tmp/gold_m1_stitched.parquet [week|long]
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
OUT = HERE.parent / "reports" / "live-match-2026-12-05.json"
EVENTS = "/tmp/hfdata/data/events/high_impact_events.csv"
COST, RR, NEWS_MIN, SPIKE_ATR, BUDGET = 0.40, 2.0, 120, 3.0, 30.0
SPREAD = 0.20   # measured from the live stop-outs of 1-3 Dec 2026: between $0.12 and $0.27
WEIGHTS = {"fresh_v long 1h": 1.0, "fresh_v long 2h": 1.0, "fresh_v short 2h": 1.0, "fresh_v long 4h": 0.5,
           "qm long 1h": 0.5, "qm long 4h": 0.5, "qm short 1h": 0.5}
CODES = {"m0": "fresh_v long 1h", "m1": "qm long 1h", "m2": "qm short 1h", "m4": "fresh_v long 2h", "m5": "fresh_v short 2h"}
LIVE = [  # code, opened (server), entry, stop, target, closed (server), exit, usd : from Akhil's MT5 history screenshots
    ("m5", "2026-11-30 10:00:15", 3656.29, 3687.18, 3596.04, "2026-12-01 03:28:34", 3596.04, 60.25),
    ("m5", "2026-12-01 04:36:16", 3614.44, 3641.11, 3562.25, "2026-12-01 05:58:39", 3641.11, -26.67),
    ("m5", "2026-12-01 21:52:25", 3614.44, 3643.48, 3557.73, "2026-12-02 15:15:26", 3643.48, -29.04),
    ("m5", "2026-12-03 03:54:50", 3656.29, 3679.16, 3611.39, "2026-12-03 08:42:34", 3679.16, -22.87),
    ("m2", "2026-12-03 03:54:58", 3660.08, 3671.27, 3637.90, "2026-12-03 04:03:54", 3671.27, -11.19),
    ("m4", "2026-12-03 04:19:49", 3656.29, 3632.65, 3703.58, "2026-12-03 12:00:17", 3703.58, 47.29),
    ("m1", "2026-12-03 08:02:38", 3645.98, 3635.96, 3666.02, "2026-12-03 08:24:38", 3666.02, 20.04),
    ("m0", "2026-12-03 20:13:20", 3743.50, 3714.49, 3801.51, "2026-12-04 04:35:58", 3714.49, -29.01),
    ("m4", "2026-12-03 22:11:46", 3754.87, 3723.88, 3816.86, "2026-12-04 04:06:38", 3723.88, -30.99)]


def _sec(idx) -> np.ndarray:
    return pd.DatetimeIndex(idx).values.astype("datetime64[s]").astype(np.int64)


def extra_events(first, last) -> pd.DatetimeIndex:
    """US releases the MT5 calendar marks high-impact that our event file lacks, by their fixed rules (UTC, naive):
    ISM Manufacturing (1st business day, 10:00 New York), ISM Services (3rd business day, 10:00), ADP (Wednesday before
    the first Friday, 08:15). Holidays are not handled: a few dates a year are off by a day."""
    out = []
    for m in pd.period_range(first, last, freq="M"):
        bd = pd.bdate_range(m.start_time, m.end_time)
        fri = next(d for d in pd.date_range(m.start_time, m.end_time) if d.dayofweek == 4)
        for d, hm in ((bd[0], "10:00"), (bd[2], "10:00"), (fri - pd.Timedelta("2D"), "08:15")):
            out.append(pd.Timestamp(f"{d.date()} {hm}", tz="America/New_York").tz_convert("UTC").tz_localize(None))
    return pd.DatetimeIndex(sorted(out))


def gates(m1s: pd.DataFrame, events_csv: str = EVENTS, extended: bool = False, news_min: int = NEWS_MIN, spike: bool = True):
    """Merged [start, end) intervals, in server-time seconds, during which the EA's gate is shut."""
    from winner_anatomy import utc_to_srv
    days = pd.date_range(m1s.index[0].normalize(), m1s.index[-1].normalize() + pd.Timedelta("1D"), freq="1D")
    iv = [(_sec(days + pd.Timedelta("23h50min")), _sec(days + pd.Timedelta("24h20min")))]                     # rollover
    ev = pd.read_csv(events_csv); eu = pd.DatetimeIndex(pd.to_datetime(ev.event_utc, utc=True).dt.tz_localize(None))
    if extended:
        eu = eu.append(extra_events(m1s.index[0], m1s.index[-1])).sort_values()
    e = utc_to_srv(eu)
    e = e[~e.isna()]; iv.append((_sec(e - pd.Timedelta(minutes=news_min)), _sec(e + pd.Timedelta(minutes=news_min))))   # news
    b = m1s.resample("15min").agg({"high": "max", "low": "min", "close": "last"}).dropna()
    pc = b.close.shift(1); tr = pd.concat([b.high - b.low, (b.high - pc).abs(), (b.low - pc).abs()], axis=1).max(axis=1)
    hit = (b.high - b.low) > SPIKE_ATR * tr.rolling(14).mean().shift(1)                                      # bar k against ATR of bar k-1
    if spike:
        t = b.index[hit.values] + pd.Timedelta("15min"); iv.append((_sec(t), _sec(t + pd.Timedelta("15min"))))
    fri = days[days.dayofweek == 4]; u0 = fri + pd.Timedelta("20h"); u1 = fri + pd.Timedelta("3D8h")           # Fri 20:00 to Mon 08:00 GMT
    iv.append((_sec(utc_to_srv(u0)), _sec(utc_to_srv(u1))))
    s = np.concatenate([a for a, _ in iv]); x = np.concatenate([b_ for _, b_ in iv]); o = np.argsort(s); s, x = s[o], x[o]
    gs, ge = [s[0]], [x[0]]
    for a, b_ in zip(s[1:], x[1:]):
        if a <= ge[-1]:
            ge[-1] = max(ge[-1], b_)
        else:
            gs.append(a); ge.append(b_)
    return np.array(gs, np.int64), np.array(ge, np.int64)


@njit(cache=True)
def _sim(mt, mo, mh, ml, mc, t0, level, stop, target, long, gs, ge, cs, step, wait_s, hold_s, max_stop, spread):
    """One strategy. Prices are real (shorts: stop above, target below). Returns per trade: zone index, fill and
    exit minute index, entry and exit price; plus how many setups were placed and how many pendings a gate cancelled."""
    n = len(mt); nz = len(t0)
    zi = np.empty(nz, np.int64); fi = np.empty(nz, np.int64); xi = np.empty(nz, np.int64); en = np.empty(nz); xp = np.empty(nz)
    m = 0; free = -1; placed = 0; cancelled = 0
    for z in range(nz):
        t = t0[z]
        if t < free:
            continue
        g = np.searchsorted(gs, t, side="right") - 1
        if g >= 0 and t < ge[g]:                              # gate shut at the bar close: wait for it to open
            if ge[g] >= t + step:
                continue                                      # a newer bar has closed by then: this setup is skipped
            t = ge[g]
        if abs(level[z] - stop[z]) > max_stop:
            continue                                          # sizing skip: 0.01 lot would risk too much
        i = np.searchsorted(mt, t)
        if i < n and ((long and mo[i] + spread <= level[z]) or ((not long) and mo[i] >= level[z])):
            continue                                          # market already through the level: MT5 rejects the limit order
        placed += 1
        gn = np.searchsorted(cs, t, side="right")             # cs: starts of the gate closures that cancel a resting order
        cancel = cs[gn] if gn < len(cs) else mt[n - 1] + 1
        expire = min(t + wait_s, cancel)
        f = -1
        while i < n and mt[i] < expire:
            if (long and ml[i] + spread <= level[z]) or ((not long) and mh[i] >= level[z]):
                f = i
                break
            i += 1
        if f < 0:
            if expire == cancel and cancel < t + wait_s:
                cancelled += 1
            free = expire
            continue
        px = min(level[z], mo[f] + spread) if long else max(level[z], mo[f])
        if (long and px <= stop[z]) or ((not long) and px >= stop[z]):
            free = mt[f]
            continue
        j = f; ex = n - 1; out = mc[n - 1]
        while j < n:
            if mt[j] - mt[f] >= hold_s:
                ex = j; out = mo[j]
                break
            if long:
                if ml[j] <= stop[z]:
                    ex = j; out = min(stop[z], mo[j]) if j > f else stop[z]
                    break
                if mh[j] >= target[z] and (j > f or mc[j] >= target[z]):
                    ex = j; out = max(target[z], mo[j]) if j > f else target[z]
                    break
            else:
                if mh[j] + spread >= stop[z]:
                    ex = j; out = max(stop[z], mo[j] + spread) if j > f else stop[z]
                    break
                if ml[j] + spread <= target[z] and (j > f or mc[j] + spread <= target[z]):
                    ex = j; out = min(target[z], mo[j] + spread) if j > f else target[z]
                    break
            j += 1
        zi[m] = z; fi[m] = f; xi[m] = ex; en[m] = px; xp[m] = out; m += 1
        free = mt[ex]
    return zi[:m], fi[:m], xi[:m], en[:m], xp[:m], placed, cancelled


def weekend_starts(m1s: pd.DataFrame) -> np.ndarray:
    """Server-time seconds of every Friday 20:00 GMT: the only closure that cancels an order under A376's keep rule."""
    from winner_anatomy import utc_to_srv
    days = pd.date_range(m1s.index[0].normalize(), m1s.index[-1].normalize() + pd.Timedelta("1D"), freq="1D")
    return _sec(utc_to_srv(days[days.dayofweek == 4] + pd.Timedelta("20h")))


def run(m1s, gs, ge, setup, side, tf, rr=RR, max_stop=1e12, spread=0.0, cost=COST, keep_soft=False, keep=None) -> pd.DataFrame:
    import ea_order as EO, scalp14 as S
    d = EO.oriented(m1s.resample(tf).agg(S.AGG).dropna(), side); zk, top, stop = EO.zones(d, setup)
    if keep is not None:                                   # A394: only the setups a filter (the brain) let through
        zk, top, stop = zk[keep], top[keep], stop[keep]
    step = int(pd.Timedelta(tf).total_seconds()); wait, hold = EO.PARAMS[tf]; long = side == "long"
    tgt = top + rr * (top - stop)
    lv, st, tg = (top, stop, tgt) if long else (1 / top, 1 / stop, 1 / tgt)       # the EA mirrors shorts the same way
    t0 = _sec(d.index[zk]) + step
    zi, fi, xi, en, xp, placed, cancelled = _sim(_sec(m1s.index), m1s.open.values, m1s.high.values, m1s.low.values, m1s.close.values,
                                                 t0, lv, st, tg, long, gs, ge, weekend_starts(m1s) if keep_soft else gs, step,
                                                 wait * step, hold * step, max_stop, spread)
    sgn = 1.0 if long else -1.0; risk = np.abs(en - st[zi])
    t = pd.DataFrame(dict(stream=f"{setup} {side} {tf}", side="buy" if long else "sell", zone_bar=d.index[zk[zi]], t_in=m1s.index[fi], entry=np.round(en, 2),
                          stop=np.round(st[zi], 2), target=np.round(tg[zi], 2), t_out=m1s.index[xi], exit=np.round(xp, 2),
                          r=(sgn * (xp - en) - cost) / risk, usd_001=np.round(sgn * (xp - en), 2)))
    t.attrs.update(placed=int(placed), cancelled=int(cancelled))
    return t


def match(sim: pd.DataFrame) -> pd.DataFrame:
    """Each live trade against the simulated list: same strategy, entry within $0.10, opened within 15 minutes."""
    rows = []; used = set()
    for k, (code, opened, entry, stop, target, closed, exit_, usd) in enumerate(LIVE, 1):
        c = sim[(sim.stream == CODES[code]) & ((sim.entry - entry).abs() <= 0.10) & ((sim.t_in - pd.Timestamp(opened)).abs() <= pd.Timedelta("15min")) & ~sim.index.isin(used)]
        hit = c.index[0] if len(c) else None
        if hit is not None:
            used.add(hit)
        rows.append(dict(live=k, stream=CODES[code], opened=opened, entry=entry, usd=usd, matched=hit is not None,
                         sim_exit=float(sim.exit[hit]) if hit is not None else None, sim_usd=float(sim.usd_001[hit]) if hit is not None else None))
    out = pd.DataFrame(rows); out.attrs["extra"] = sim[~sim.index.isin(used)]
    return out


def summary(t: pd.DataFrame) -> dict:
    return dict(trades=int(len(t)), win=round(float((t.r > 0).mean()), 3) if len(t) else None, r=round(float(t.r.mean()), 3) if len(t) else None,
                total_r=round(float(t.r.sum()), 1), placed=t.attrs.get("placed"), cancelled_by_gate=t.attrs.get("cancelled"))


def load(path):
    """Bars indexed by broker server time. A file with a `time_srv` column is already on the server clock (A388: the
    MetaQuotes-Demo export is stamped server time minus 2 hours all year, so it is NOT UTC in summer); otherwise the
    file is true UTC and is converted."""
    import scalp14 as S
    from winner_anatomy import utc_to_srv
    d = pd.read_parquet(path)
    if "time_srv" in d.columns:
        m = d.set_index(pd.DatetimeIndex(d.pop("time_srv")))[["open", "high", "low", "close"]]
    else:
        m = S.load_m1(path); m.index = utc_to_srv(m.index)
    return m[~m.index.duplicated()].sort_index()


def week(path, res, spread=0.0, extended=False):
    m1s = load(path); m1s = m1s[m1s.index >= "2025-06-01"]; gs, ge = gates(m1s, extended=extended)
    sim = pd.concat([run(m1s, gs, ge, *k.split()[:1], k.split()[1], k.split()[2], max_stop=1.5 * BUDGET * w, spread=spread) for k, w in WEIGHTS.items()], ignore_index=True)
    sim = sim[(sim.t_in >= "2026-11-30") & (sim.t_in < "2026-12-04 17:50")].sort_values("t_in").reset_index(drop=True)
    mt = match(sim); extra = mt.attrs["extra"]
    res[f"week spread {spread}{' + ISM/ADP news' if extended else ''}"] = dict(sim_trades=int(len(sim)), live_trades=len(LIVE), live_reproduced=int(mt.matched.sum()), sim_only=int(len(extra)),
                                        sim_usd=round(float(sim.usd_001.sum()), 2), live_usd=round(sum(x[-1] for x in LIVE), 2))
    print("spread", spread, "extended", extended, list(res.values())[-1]); print(mt[["live", "stream", "opened", "entry", "usd", "matched", "sim_usd"]].to_string(index=False))
    print("simulated but not live:"); print(extra[["stream", "side", "zone_bar", "t_in", "entry", "stop", "t_out", "exit", "usd_001"]].to_string(index=False))
    return sim, mt


def long_run(path, res):
    m1s = load(path); gs, ge = gates(m1s, extended=True)
    for k in list(WEIGHTS) + ["fresh_v long 12h"]:
        setup, side, tf = k.split(); t = run(m1s, gs, ge, setup, side, tf, spread=SPREAD, cost=0.0)   # demo: no commission, limit fills at the level
        for name, a in (("2009-2026", t), ("2026 unseen", t[t.t_in >= "2026-01-10"])):
            a = a.copy(); a.attrs.update(t.attrs if name == "2009-2026" else {}); res[f"{name} {k}"] = summary(a)
        print(k, res[f"2009-2026 {k}"], "| 2026:", {x: res[f"2026 unseen {k}"][x] for x in ("trades", "win", "r", "total_r")}, flush=True)


def main(path, what="week long"):
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    if "week" in what:
        for sp, ext in ((0.0, False), (SPREAD, True)):
            week(path, res, sp, ext)
    if "long" in what:
        long_run(path, res)
    OUT.write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], " ".join(sys.argv[2:]) or "week long"))
