"""A661: the demo's own closed trades from the terminal's journal, so that every weekend's relearn learns from them by itself. Reads lines only: no login, no orders.
Usage: demo_trades.py JOURNAL.txt OUT.csv [SINCE "2026-12-31 20:00"]. The journal is the terminal's logs/YYYYMMDD.log files one after another, each after a line "-- YYYYMMDD"; its clock is UTC.
A close is tied to its trade by the ticket in the terminal's own line ("close #..."), or, at a stop or a target, by the price the broker had for that trade. What can't be tied is counted, never guessed. Only counts are printed: the log of a run is public."""
import re
import sys

import pandas as pd

FAR = 1.5      # dollars an ounce a stop may fill past its price and still be tied to it

N = r"([\d.]+)"; LINE = re.compile(r"^\S+\s+\d\s+(\d\d:\d\d:\d\d)\.\d+\s+Trades\s+'[^']*': (.*)$")
ASK = re.compile(rf"^(?:market (buy|sell)|(buy|sell) (?:limit|stop)) {N} XAUUSD (?:at {N} )?sl: {N}(?: tp: {N})?"); CLOSE = re.compile(rf"^market (buy|sell) {N} XAUUSD, close #(\d+)")
DEAL = re.compile(rf"^deal #(\d+) (buy|sell) {N} XAUUSD at {N} done \(based on order #(\d+)\)"); MOVE = re.compile(rf"^modify #(\d+) (?:buy|sell) {N} XAUUSD.* -> sl: {N}, tp: {N} done")
sign = lambda side: 1 if side == "buy" else -1  # noqa: E731


def read(text):
    """(closed trades, deals that could not be tied to a trade, trades still open)."""
    day, seen, live, closing, lost, out, asked = None, set(), {}, {}, [], [], []
    for raw in text.replace("\r", "").splitlines():
        if m := re.match(r"^-- (\d{8})$", raw.strip()): day = m[1]
        if not day or not (m := LINE.match(raw.strip())): continue
        t, s = pd.Timestamp(f"{day} {m[1]}"), m[2]
        if c := CLOSE.match(s): closing.setdefault((c[1], float(c[2])), []).append(c[3])
        elif c := ASK.match(s): asked = [*asked, dict(side=c[1] or c[2], lot=float(c[3]), sl=float(c[5]), tp=float(c[6]) if c[6] else None)][-20:]
        elif s.startswith("failed market") and asked: asked.pop()
        elif (c := MOVE.match(s)) and c[1] in live: live[c[1]].update(sl=float(c[3]), tp=float(c[4]) or None)
        if not (d := DEAL.match(s)) or d[1] in seen: continue
        seen.add(d[1]); side, lot, price, order = d[2], float(d[3]), float(d[4]), d[5]; told = closing.get((side, lot), []); k = next((x for x in told if x in live), None); why = "closed by the bot"
        if k: told.remove(k)
        else:      # no ticket in the terminal's lines: the broker's own stop or target. It fills there or a little past it
            near = sorted((min(abs(price - p) for p in (v["sl"], v["tp"]) if p), x) for x, v in live.items() if v["side"] != side and abs(v["lot"] - lot) < 1e-9)
            if near and near[0][0] <= FAR: k = near[0][1]; v = live[k]; why = "target hit" if v["tp"] and abs(price - v["tp"]) < abs(price - v["sl"]) else "trailing stop" if sign(v["side"]) * (v["sl"] - v["entry"]) >= 0 else "stop loss hit"
        want = None if k else next((a for a in reversed(asked) if a["side"] == side and abs(a["lot"] - lot) < 1e-9 and sign(side) * (price - a["sl"]) > 0), None)
        if k: v = live.pop(k); u = sign(v["side"]); out.append(dict(t_in=v["t"], t_out=t, setup="demo", side=u, lot=lot, entry=v["entry"], exit=price, stop=v["stop"], target=v["target"], usd=round(u * (price - v["entry"]) * lot * 100, 2), reason=why, version="journal", raw_deal_lines=1))
        elif want: asked.remove(want); live[order] = dict(t=t, side=side, lot=lot, entry=price, sl=want["sl"], tp=want["tp"], stop=want["sl"], target=want["tp"])
        else: lost.append(raw.strip()[:120])
    return out, lost, live


def main(journal, out, since="2026-12-31 20:00"):
    rows, lost, live = read(open(journal, encoding="utf-8", errors="replace").read()); D = pd.DataFrame(rows, columns="t_in,t_out,setup,side,lot,entry,exit,stop,target,usd,reason,version,raw_deal_lines".split(",")); D = D[pd.DatetimeIndex(D.t_in) >= since]; D.to_csv(out, index=False)
    print("DEMO TRADES FROM THE JOURNAL", dict(closed=len(D), won=int((D.usd > 0).sum()), lost=int((D.usd <= 0).sum()), dollars_without_swap=round(float(D.usd.sum()), 2), still_open=len(live), closes_not_tied=len(lost)), flush=True)


if __name__ == "__main__": main(*sys.argv[1:])
