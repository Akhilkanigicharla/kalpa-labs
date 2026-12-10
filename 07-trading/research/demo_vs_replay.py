"""A480: daily check of the v1.4 demo against the 1 Nov - 10 Dec replay (7 days from 11 Dec 2026).

Reads the EA's own log lines (MQL5/Files/EA_XAUUSD_log.txt, server time) and the replay trade list, and writes a short
plain-English report: trades opened and closed, wins, R and $ on the demo, ML gate take/skip, safety skips, next to what
the replay did per trading day. Read-only: it never touches the account.
Usage (from 07-trading): python3 research/demo_vs_replay.py LOG.txt OUT.md [REPLAY.csv], where LOG.txt is the EA log
followed by MQL5/Files/kalpa_alerts.log. Not investment advice.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
REPLAY = HERE / "validation" / "final-bot-replay-v14-2026-12-11.csv"
START = pd.Timestamp("2026-12-10 23:51:00")            # v1.4 started (server time, UTC+2) = 21:51 UTC
REPLAY_DAYS = 29                                         # trading days 2 Nov - 10 Dec 2026 in the replay
TS = r"(?P<t>\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2})"
PAT = {
    "open": re.compile(TS + r".*\[MIX\s*\] (?P<s>.+?) (?P<side>BUY|SELL) (?:market|limit [\d.]+) lot=(?P<lot>[\d.]+).* ok=1"),
    "close": re.compile(TS + r".*\[MIX\s*\] (?P<s>.+?) closed pnl=(?P<pnl>-?[\d.]+) R=(?P<r>-?[\d.]+)"),
    "ml": re.compile(TS + r".*\[MIX\s*\] (?P<s>.+?) ML p=(?P<p>[\d.]+) base=(?P<b>[\d.]+).*-> (?P<d>take|skip)"),
    "room": re.compile(TS + r".*\[MIX\s*\] skip: (?P<k>day room|floor room)"),
    "alert": re.compile(TS + r" XAUUSD_INST_EA (?P<m>.+)"),      # MQL5/Files/kalpa_alerts.log lines
}


def parse(text: str, start: pd.Timestamp = START) -> dict:
    out = {k: [] for k in PAT}
    for line in text.splitlines():
        for k, rx in PAT.items():
            m = rx.search(line)
            if m:
                d = m.groupdict(); d["t"] = pd.Timestamp(d["t"].replace(".", "-"))
                if d["t"] >= start:
                    out[k].append(d)
                break
    return out


def report(ev: dict, replay: pd.DataFrame, now: pd.Timestamp) -> str:
    days = max(1, len(pd.bdate_range((START + pd.Timedelta(hours=1)).normalize(), now.normalize())))
    closes = pd.DataFrame(ev["close"]); n = len(closes)
    r = closes.r.astype(float) if n else pd.Series(dtype=float); pnl = closes.pnl.astype(float).sum() if n else 0.0
    ml = pd.DataFrame(ev["ml"]); take = int((ml.d == "take").sum()) if len(ml) else 0; skip = int((ml.d == "skip").sum()) if len(ml) else 0
    rp_n = len(replay); rp_r = float(replay.r.mean()); rp_win = float((replay.r > 0).mean())
    exp_trades = rp_n / REPLAY_DAYS * days
    lines = [f"# Gold bot v1.4 demo vs replay, {now:%d %b %Y} (day {days} of 7)", "",
             f"**Demo since 11 Dec 03:21 IST:** {len(ev['open'])} trades opened, {n} closed, "
             f"{int((r > 0).sum()) if n else 0} won, {r.sum():+.2f}R, ${pnl:+.2f}.",
             f"**Replay pace (1 Nov - 10 Dec, $100K list):** about {exp_trades:.0f} trades in {days} trading days, "
             f"{rp_win:.0%} won, {rp_r:+.2f}R a trade. The $10K demo places fewer: about half the signals are too wide for 0.01 lot.",
             f"**ML gate:** {take} taken, {skip} skipped." + ("" if take + skip else " No lower-timeframe signal reached the gate yet."),
             f"**Safety skips (day or floor room):** {len(ev['room'])}.", ""]
    if n:
        avg = float(r.mean())
        lines.append(f"**Verdict:** {'in line with' if abs(avg - rp_r) <= 0.5 else 'off from'} the replay so far "
                     f"({avg:+.2f}R a trade against {rp_r:+.2f}R). {n} trades are too few to judge; the check is the pattern over 7 days.")
    else:
        lines.append("**Verdict:** no closed trade yet, so nothing to compare. That is normal for the first days on $10K.")
    if ev["alert"]:
        lines += ["", "**Alerts:**"] + [f"- {a['t']:%d %b %H:%M} {a['m'][:150]}" for a in ev["alert"][-5:]]
    if n:
        lines += ["", "| Closed (server time) | Strategy | R | $ |", "|---|---|---|---|"]
        lines += [f"| {c['t']:%d %b %H:%M} | {c['s'][:40]} | {float(c['r']):+.2f} | {float(c['pnl']):+.2f} |" for c in ev["close"][-15:]]
    return "\n".join(lines) + "\n\nResearch only, not investment advice.\n"


def main(log: str, out: str, replay: str = str(REPLAY)) -> int:
    text = Path(log).read_text(errors="replace")
    ev = parse(text)
    stamps = re.findall(r"\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2}", text)        # last line of any kind = how far the log goes
    now = max([pd.Timestamp(x.replace(".", "-")) for x in stamps[-50:]] + [START])
    md = report(ev, pd.read_csv(replay), now)
    Path(out).parent.mkdir(parents=True, exist_ok=True); Path(out).write_text(md); print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
