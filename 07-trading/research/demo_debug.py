"""A645: every real demo trade opened up: what the bot's own inputs said at entry, what gold did next, why it lost, what the new formula did on the same days, and
each reason as a rule, tested on the past. Plan and the meaning of every reason first: research/demo-debug-2026-12-31.md. Lines say REAL or SIMULATED.
Usage: python3 research/demo_debug.py FB_DIR M1_VOL.parquet FX_DIR OUTSIDE.csv MACRO.csv GC_1M.csv OUT_DIR. Research only: no server, no orders."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE / "validation")]
import all_asks as A  # noqa: E402
import demo_audit_data as D  # noqa: E402
import fb_core as C  # noqa: E402
import fb_run as B  # noqa: E402

say = A.say; T = pd.Timedelta; SP = .20
REASONS = {"gave back a profit": "it was up by half its risk or more, then lost", "stop too tight": "the stop was hit, and within 24 hours gold went the trade's way by the whole risk", "news": "a big US release came in the hour before the trade closed or in the 15 minutes after, or the bot closed it because of news",
           "same losing idea again": "the same setup, same side, had lost in the 24 hours before, or was still open and losing", "against the trend": "the 4-hour trend and the last 5 days both pointed the other way", "late entry": "gold had already moved a full normal day in the trade's direction in the 24 hours before",
           "wrong direction": "none of the above: gold simply went the other way"}


def splice(m, gc_file, real):
    gc = pd.read_csv(gc_file, parse_dates=["time_utc"]).dropna(); gc = gc.set_index(D.to_srv(gc.pop("time_utc"))).astype(float); gc = gc[~gc.index.duplicated()].sort_index(); z, info = D.splice(m[["open", "high", "low", "close"]], gc[["open", "high", "low", "close"]], real)
    v = pd.concat([m.vol, gc.vol[gc.index > m.index[-1]]]); both = gc.index.intersection(m.index); k = float(m.vol.reindex(both).median() / max(gc.vol.reindex(both).median(), 1)) if len(both) > 100 else 1.0; v[v.index > m.index[-1]] *= k; z["vol"] = v.reindex(z.index).fillna(1.0).clip(lower=1.0); return z, info | dict(volume_scale=round(k, 2))


def features(m, h1, q, fx_dir, macro):
    c = np.full((len(q), C.CTX), np.nan); c[:, :] = A.ctx_for(q, fx_dir, macro); return C.inputs(m, h1, q.t_in, q.side.values, q.risk_px.values, c)


def flags(q, F, adr24, lost_before):
    """The reasons that can be known at the entry. True = the rule would say no."""
    return dict(news=((F.news_until < 2) | (F.news_since < 1)).values, repeat=lost_before, trend=((F.ema_h4_stack < 0) & (F.mom_5day < 0)).values, late=adr24 >= 1.0, session=~((F.hour >= 10) & (F.hour < 20)).values, small=(q.risk_px.values < 25 * SP))


def moved(m, d, q):
    """How far gold had moved the trade's way in 24 hours, in normal days (the average of 20 daily ranges)."""
    ix = m.index.values; ti = pd.DatetimeIndex(q.t_in); a = np.searchsorted(ix, ti.values) - 1; b = np.searchsorted(ix, (ti - T("24h")).values) - 1; c = m.close.values; rg = (d.high - d.low).rolling(20).mean().shift().reindex(ti.normalize(), method="ffill").values; return q.side.values * (c[np.maximum(a, 0)] - c[np.maximum(b, 0)]) / rg


def lost_before(q, net):
    """The same setup and side lost, or stood open, in the 24 hours before."""
    ti, te = q.t_in.values.astype("datetime64[ns]"), q.end.values.astype("datetime64[ns]"); day = np.timedelta64(24, "h"); out = np.zeros(len(q), bool)
    for _, g in q.reset_index(drop=True).groupby(["name", "side"]):
        i = g.index.values
        for j in i: k = i[(te[i] <= ti[j]) & (te[i] > ti[j] - day)]; out[j] = (net[k] < 0).any()
    return out


def main(fb, price, fx_dir, ext_csv, macro, gc_file, out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); rd = lambda p: pd.read_csv(p, parse_dates=["date"]).set_index("date").sort_index()  # noqa: E731
    real = D.real_trades(); m0 = B.prices(price); m, info = splice(m0, gc_file, real); say("PRICES", info); tp = A.Test(m, rd(ext_csv), rd(macro).ry); g = tp.g; A.DAYS = g.days; h1 = C.hourly(m); o, h, l, c = (m[x].values for x in ("open", "high", "low", "close")); ix = m.index.values
    # 1 and 2: the real trades
    r = real.assign(name=real.setup, end=real.out_srv, risk_px=(real.entry - real.stop).abs(), net=0.0); r["t_in"], r["t_utc"] = r.in_srv, real.t_in; r["net"] = r.usd / (r.lot * 100 * r.risk_px); r = r.sort_values("t_in", kind="stable").reset_index(drop=True); F = features(m, h1, r, fx_dir, macro); V = A.votes(r, F, None, np.zeros(len(r), bool)); adr = moved(m, g.d, r); again = lost_before(r, r.net.values)
    for j in range(len(r)):                                                                          # still open and losing counts as the same idea too
        k = (r.name == r.name[j]) & (r.side == r.side[j]) & (r.t_in < r.t_in[j]) & (r.end > r.t_in[j]) & (r.net < 0); again[j] |= bool(k.any())
    from winner_anatomy import utc_to_srv
    t = (C.EXE / "CMlGate_model.mqh").read_text(); t = t[t.index("MLG_NEWS_UTC[]"):]; ev = np.sort(utc_to_srv(pd.DatetimeIndex(np.array([int(z) for z in t[t.index("{") + 1:t.index("}")].split(",")], np.int64).astype("datetime64[s]"))).values.astype("datetime64[ns]")); say("NEWS LIST", dict(events=len(ev), last=str(ev[-1]))); rows = []
    for j, q in r.iterrows():
        a = int(np.searchsorted(ix, np.datetime64(q.t_in))); x = int(np.searchsorted(ix, np.datetime64(q.end))); have = a < len(ix) and abs((m.index[a] - q.t_in) / T("1min")) <= 6; s = q.side; rk = q.risk_px; best = worst = after = np.nan; turn = None
        if have:
            gap = o[a] - (q.entry - (SP if s > 0 else 0)); px = lambda i: s * (c[i] - gap - q.entry) / rk; w = slice(a, max(x, a + 1)); fav = (h[w].max() - gap - q.entry) if s > 0 else (q.entry - (l[w].min() - gap + SP)); adv = (q.entry - (l[w].min() - gap)) if s > 0 else ((h[w].max() - gap + SP) - q.entry); best, worst = fav / rk, adv / rk  # noqa: E731
            z = min(int(np.searchsorted(ix, np.datetime64(q.end + T("24h")))), len(ix) - 1); after = px(z); e = slice(min(x + 1, z), z + 1); reach = ((h[e] - gap - q.entry) if s > 0 else (q.entry - (l[e] - gap + SP))) / rk; hit = np.flatnonzero(reach >= 1); turn = round(float((m.index[min(x + 1, z) + hit[0]] - q.end) / T("1h")), 1) if len(hit) else None
        end = np.datetime64(q.end, "ns"); near = ev[(ev >= end - np.timedelta64(60, "m")) & (ev <= end + np.timedelta64(15, "m"))]; f = F.iloc[j]; trend = bool(f.ema_h4_stack < 0 and f.mom_5day < 0); lost = q.usd < 0
        why = None if not lost else "gave back a profit" if have and best >= .5 else "stop too tight" if q.reason == "stop loss hit" and turn is not None else "news" if len(near) or "news" in q.reason else "same losing idea again" if again[j] else "against the trend" if trend else "late entry" if adr[j] >= 1 else "wrong direction" if have or trend else "no prices for this minute"
        rows.append(dict(opened_utc=str(q.t_utc), closed_server=str(q.end), version=q.ran_on, setup=q.name if isinstance(q.name, str) else q.setup, side="buy" if s > 0 else "sell", lot=q.lot, entry=q.entry, stop=q.stop, exit=q.exit, usd=q.usd, in_risk=round(q.net, 2), how_closed=q.reason, minutes=int((q.end - q.t_in) / T("1min")), best=None if not have else round(best, 2), worst=None if not have else round(worst, 2), after_24h=None if not have else round(after, 2), hours_to_one_risk_after_stop=turn, moved_before=round(float(adr[j]), 2), again=bool(again[j]), trend_against=trend, news_near=len(near) > 0,
                         outside_london_new_york=bool(not 10 <= q.t_in.hour < 20), stop_under_5_dollars=bool(rk < 25 * SP), h4=float(f.ema_h4_stack), h1=float(f.ema_h1_stack), five_day=round(float(f.mom_5day), 2), agree=[n for n, v in V.items() if v[j] > 0], against=[n for n, v in V.items() if v[j] < 0], reason=why)); say("REAL TRADE", rows[-1])
    R = pd.DataFrame(rows); R["setup"] = r.setup.values; L = R[R.usd < 0]; say("REAL TOTAL", dict(trades=len(R), won=int((R.usd > 0).sum()), lost=len(L), usd=round(float(R.usd.sum()), 2), lost_usd=round(float(L.usd.sum()), 2), stops=int((R.how_closed == "stop loss hit").sum())))
    for only, tag in ((L, "all losing trades"), (L[L.how_closed == "stop loss hit"], "stopped out")):
        k = only.groupby("reason").usd.agg(["size", "sum"]).sort_values("sum"); say(f"REAL REASONS {tag}", {n: [int(v["size"]), round(float(v["sum"]), 2)] for n, v in k.iterrows()}); say(f"REAL FLAGS {tag}, a trade can have several", {n: [int(only[n].sum()), round(float(only.usd[only[n].astype(bool)].sum()), 2)] for n in ("again", "trend_against", "news_near", "outside_london_new_york", "stop_under_5_dollars")} | dict(late=[int((only.moved_before >= 1).sum()), round(float(only.usd[only.moved_before >= 1].sum()), 2)]))
    say("REAL OPINIONS average result in risk when it agreed and when it was against, all trades", {n: [int((v > 0).sum()), round(float(r.net[v > 0].mean()), 2) if (v > 0).any() else None, int((v < 0).sum()), round(float(r.net[v < 0].mean()), 2) if (v < 0).any() else None] for n, v in V.items()})
    # 3: the formula on the same days
    base = tp.book([tp.play(tp.F[n], name=n) for n in A.CORE]); w0, W = tp.size(base, A.CORE); d0, d1 = r.t_in.min().normalize(), m.index[-1]; q = base.assign(w=w0)[(base.t_in >= d0) & (base.end < d1)].reset_index(drop=True); q["usd_001"] = q.net * q.risk_px; say("FORMULA SAME DAYS, 0.01 lot each, SIMULATED on real dates", dict(days=f"{d0} to {d1}", trades=len(q), wins=int((q.net >= .25).sum()), tiny=int(((q.net > 0) & (q.net < .25)).sum()), losers=int((q.net <= 0).sum()), usd=round(float(q.usd_001.sum()), 2)))
    acc = A.G.money(base[base.t_in < d1].reset_index(drop=True), w0[(base.t_in < d1).values], 10000.0)[0]; acc = acc[(acc.t_in >= d0) & (acc.t_out < d1)]; tk = acc[acc.why == ""]; say("FORMULA SAME DAYS, $10,000 with its own lot rule", dict(taken=len(tk), usd=round(float(tk.usd.sum()), 2), skipped=acc[acc.why != ""].why.value_counts().to_dict()))
    for _, z in q.iterrows(): say("FORMULA TRADE", dict(opened_server=str(z.t_in), closed=str(z.end), part=z["name"], side="buy" if z.side > 0 else "sell", risk_px=round(z.risk_px, 2), in_risk=round(z.net, 2), usd_001=round(z.usd_001, 2)))
    cmp = []
    for j, a in r.iterrows():
        z = q[(q.t_in <= a.end) & (q.end >= a.t_in)]; same, opp = z[z.side == a.side], z[z.side != a.side]; one = a.usd / (a.lot * 100)                                # dollars for 0.01 lot
        if len(same): did, res = "held the same side", float(same.usd_001.mean())
        elif len(opp): did, res = "held the other side", float(opp.usd_001.mean())
        else: did, res = "stayed out", 0.0
        cmp.append(dict(opened=str(a.t_in), setup=a.setup, side=int(a.side), real_usd=a.usd, real_usd_001=round(one, 2), formula=did, formula_usd_001=round(res, 2), verdict="better" if res > one + .5 else "worse" if res < one - .5 else "about the same")); say("SIDE BY SIDE", cmp[-1])
    K = pd.DataFrame(cmp); say("SIDE BY SIDE COUNT", {f"{a} | {b}": int(n) for (a, b), n in K.groupby(["formula", "verdict"]).size().items()}); R.to_csv(out / "real-trades-opened-up.csv", index=False); K.to_csv(out / "side-by-side.csv", index=False)
    # 4: every reason as a rule, on the past, for the formula and for today's bot list
    past = tp.m.index[-1] - T("20D"); base = base[base.t_in < past].reset_index(drop=True); ft, fF, fz = B.load(fb); ok = fz["ok"]; bt = ft[ok].reset_index(drop=True); bt = bt.assign(a=np.minimum(g.at(bt.t_in.values), g.last), x=np.maximum(g.at(bt.t_out.values) + 1, g.at(bt.t_in.values) + 1), s=bt.side, dist=bt.risk_px, stop=np.nan); at_open = g.o[bt.a.values] + np.where(bt.s > 0, SP, 0.0); bt["px"] = np.where(np.abs(bt.entry - at_open) > .05, bt.entry + np.where(bt.s > 0, tp.sp[bt.a.values] - SP, 0.0), np.nan); TRY = 0      # waiting orders are in at their own price
    def frames(k): return bt[k][["a", "x", "s", "dist", "stop", "px", "name"]]  # noqa: E704
    bot = tp.book([tp.play(frames(bt.name == n), one=False, name=n) for n in bt.name.unique()]); wb = bot.name.map(ft.groupby("name").w.first()).values.astype(float) / 2                             # money() doubles: w in quarters of a percent
    for tag, z, w in (("formula", base, tp.size(base, A.CORE)[0]), ("today's bot", bot, wb)):
        f = features(m, h1, z, fx_dir, macro); fl = flags(z, f, moved(m, g.d, z), lost_before(z, z.net.values)); base_line = A.judge(z, w); say(f"RULE {tag} | as it is", base_line); every = np.zeros(len(z), bool)
        names = dict(news="news: not taken 2 hours before to 1 hour after a big US release", repeat="same losing idea: waits 24 hours after it lost", trend="only when the 4-hour trend or the last 5 days agree", late="not after a full normal day's move", session="only London and New York hours", small="no stop under $5")
        for n, k in fl.items():
            every |= k if n in ("news", "repeat", "trend", "late") else False; TRY += 2; say(f"RULE {tag} | {names[n]}", A.judge(z, w * ~k) | dict(hit=round(float(k.mean()), 3), in_risk_when_hit=round(float(z.net[k].mean()), 3), otherwise=round(float(z.net[~k].mean()), 3))); say(f"RULE {tag} | {names[n]}: half size instead", A.judge(z, w * np.where(k, .5, 1)))
        TRY += 2; say(f"RULE {tag} | news, repeat, trend and late together", A.judge(z, w * ~every)); say(f"RULE {tag} | the four together, half size instead", A.judge(z, w * np.where(every, .5, 1)))
        for wide in (1.5, 2.0):
            if tag == "formula": q2 = tp.book([tp.play(tp.F[n].assign(dist=np.where(np.isfinite(tp.F[n].stop), np.abs(g.o[tp.F[n].a.values] - tp.F[n].stop), tp.F[n].dist) * wide, stop=np.nan), name=n) for n in A.CORE]); q2 = q2[q2.t_in < past].reset_index(drop=True); w2 = tp.size(q2, A.CORE)[0]
            else: q2 = tp.book([tp.play(frames(bt.name == n).assign(dist=lambda v: v.dist * wide), one=False, name=n) for n in bt.name.unique()]); w2 = q2.name.map(ft.groupby("name").w.first()).values.astype(float) / 2
            TRY += 1; say(f"RULE {tag} | stop {wide} times wider, smaller lot, same dollars at risk", A.judge(q2, w2))
    say("TRIES", TRY); (out / "info.json").write_text(json.dumps(info, default=str))


if __name__ == "__main__":
    main(*sys.argv[1:])
