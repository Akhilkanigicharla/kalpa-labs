"""A598 (31 Dec 2026): for each real demo trade the test did not take, the step of the test where it drops out.

Run by demo_audit.py after the MATCH table. Lines start with WHY. The steps, in the test's own order:
  prices   no price bar at that minute in the joined file
  trend    (lower four) the test's H4 trend at that minute is not the side the bot traded
  signal   the test's setup rule gives no entry of that side near that minute
  gate     the test's news / session gate is shut at that entry
  lot      the builder takes it, the account's smallest-lot rule refuses it (0.01 lot would risk more than the version's
           factor x the setup's risk budget; the weights are the research ones, quick_exits_v15.LOWER)
  full     a signal is there and the gate is open, but the setup's places were taken by the test's own earlier trades
  paired   the builder takes it and it passes the rules: it was paired with another real trade of that setup
  other    a signal is there, the gate is open and a place is free: another rule of the builder refused it
exit_past_end = the entry's exit signal has not come by the last bar of the price file. new_families._run and
stack_hours_v17._run_k skip such trades (x >= n), so a research list never holds the trades of a trend still running
when its price file ends. demo_audit.sim_lists holds the exit at the last bar (clip_exit) so the replay keeps them.
Research only: no secrets, no server, no orders."""
from __future__ import annotations

import numpy as np
import pandas as pd

import demo_audit_data as D


def all_signals(m: pd.DataFrame) -> dict:
    import exhaustion_mean as EM, new_families as N, stack_hours_v17 as SH, volume_profile as VP, world_cup as WC
    sigs = dict(SH.lower_signals(m))
    for name, fn in (("Donchian H4", lambda: N.donchian(m, "4h")), ("Volume profile H1", lambda: VP.signals(m, np.ones(len(m)))),
                     ("Williams breakout", lambda: WC.williams(m)), ("EMT M5", lambda: EM.signals(m))):
        try:
            sigs[name] = fn()
        except Exception as e:
            print("GENFAIL why", name, repr(e)[:200], flush=True)
    return sigs


def clip_exit(sig: pd.DataFrame, n: int) -> tuple[pd.DataFrame, int]:
    """Signals with the exit index held inside the file, and how many had it past the end."""
    late = int((sig.xi.values >= n).sum())
    return sig.assign(xi=np.minimum(sig.xi.values, n - 1)), late


def _taken(raw: pd.DataFrame, sim: pd.DataFrame, setup: str, side: int, when, version: str) -> dict:
    """What the builder did with the signal at `when`: raw = its trades before the account rules, sim = after."""
    v = D.rules_at(version); cfg = f"k{v['kmax']}h{v['last_hour']}" if setup in D.LOWER else ""
    mine = raw[(raw.name == setup) & (raw.cfg == cfg) & (raw.side == side)]
    hit = mine[mine.t_in == when]
    if len(hit):
        kept = len(sim) and ((sim.name == setup) & (sim.t_in == when) & (sim.side == side)).any()
        return dict(step="paired" if kept else "lot", test_stop_dist=round(float(abs(hit.entry.iat[0] - hit.stop.iat[0])), 2), test_r=round(float(hit.r.iat[0]), 2))
    open_now = int(((mine.t_in < when) & (mine.t_out >= when)).sum()); places = v["kmax"] if setup in D.LOWER else 1
    return dict(step="full" if open_now >= places else "other", open_in_test=open_now)


def why(m: pd.DataFrame, real: pd.DataFrame, mt: pd.DataFrame, closed: np.ndarray, tol: dict, raw: pd.DataFrame | None = None, sim: pd.DataFrame | None = None) -> pd.DataFrame:
    import scalp_trend as S
    times, state = S.h4_state(m); sigs = all_signals(m); idx = m.index; n = len(m); rows = []
    for r, hit in zip(real.itertuples(), mt.in_test.values):
        if hit == "yes" or r.setup not in sigs:
            continue
        a = int(np.searchsorted(idx.values, np.datetime64(r.in_srv))); k = int(np.searchsorted(times, np.datetime64(r.in_srv), "right")) - 1
        row = dict(t_in_utc=r.t_in, setup=r.setup, side=r.side, real_usd=r.usd, h4_trend=int(state[k]) if k >= 0 else 0)
        if a >= n or (idx[a] - r.in_srv) > pd.Timedelta("6min"):
            rows.append(dict(row, step="prices")); continue
        s = sigs[r.setup]; s = s[s.ei.values < n]; t = idx[s.ei.values]; near = np.abs((t - r.in_srv).total_seconds().values) <= 60 * tol.get(r.setup, 60)
        c = s[near & (s.side.values == r.side)]; row.update(signals_near=int(near.sum()), same_side=int(len(c)))
        if not len(c):
            rows.append(dict(row, step="trend" if r.setup in D.LOWER and row["h4_trend"] != r.side else "signal")); continue
        j = int(np.abs((idx[c.ei.values] - r.in_srv).total_seconds().values).argmin()); e = int(c.ei.values[j]); x = int(c.xi.values[j])
        row.update(mins_apart=int((idx[e] - r.in_srv).total_seconds() // 60), test_stop_dist=round(float(c.stop_dist.values[j]), 2) if c.stop_dist.values[j] == c.stop_dist.values[j] else None,
                   real_stop_dist=round(abs(r.entry - r.stop), 2))
        row["exit_past_end"] = bool(x >= n)
        if closed[e]:
            rows.append(dict(row, step="gate")); continue
        rows.append(dict(row, **(_taken(raw, sim, r.setup, r.side, idx[e], r.ran_on) if raw is not None else dict(step="slot"))))
    return pd.DataFrame(rows)


def show(m, real, mt, closed, tol, raw=None, sim=None) -> None:
    w = why(m, real, mt, closed, tol, raw, sim)
    if not len(w):
        print("WHY nothing to explain", flush=True); return
    print("WHY table\n" + w.to_string(), flush=True)
    print("WHY steps:", w.step.value_counts().to_dict(), flush=True)
    for s, g in w.groupby("setup"):
        print("WHY", s, "|", g.step.value_counts().to_dict(), flush=True)
