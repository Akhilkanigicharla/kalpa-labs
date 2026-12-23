"""A480: daily check of the v1.4 demo against the 1 Nov - 10 Dec replay (7 days from 11 Dec 2026).

Reads the EA's own log lines (MQL5/Files/EA_XAUUSD_log.txt, server time) and the replay trade list, and writes a short
plain-English report: trades opened and closed, wins, R and $ on the demo, ML gate take/skip, safety skips, next to what
the replay did per trading day. Read-only: it never touches the account.
Usage (from 07-trading): python3 research/demo_vs_replay.py LOG.txt OUT.md [REPLAY.csv [v1.4|v1.7]], where LOG.txt is the EA log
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
#--- A506: the yardstick must be the version that runs (v1.7 since 18 Dec 2026; deploy run 50243192109 at 06:50 UTC).
#    v1.7's replay list (research/quant_mistakes_v17.py) compounds its balance, so it is refitted to $10K with the v1.7
#    weights (Demo_v17_stack_10K.set) and the A499 rule: 0.01 lot only if it risks at most 2x the budget.
V17_WEIGHTS = {"Donchian H1": 0.5, "Donchian M30": 0.35, "Pullback M15": 0.25, "Pullback M5": 0.125}
VERSIONS = {"v1.4": dict(start=START, days=REPLAY_DAYS, window="1 Nov - 10 Dec", since="11 Dec 03:21 IST", weights=None, max_x=1.5),
            "v1.7": dict(start=pd.Timestamp("2026-12-18 08:50:00"), days=None, window="1 Sep - 11 Dec", since="18 Dec 12:20 IST",
                         weights=V17_WEIGHTS, max_x=2.0)}
#--- A500: v1.8 = v1.7 with EMT M5 off (Demo_v18_noemt_10K.set), so its yardstick is the v1.7 list without EMT M5.
#    start: set to the server time of the v1.8 deploy when it goes on the demo (Akhil's yes); until then the daily check stays on v1.7.
VERSIONS["v1.8"] = dict(VERSIONS["v1.7"], start=pd.Timestamp("2026-12-22 10:20:00"), since="22 Dec 1:50 PM IST",   # deploy run 51003474076, EA init 10:20:58 server
                        exclude=("EMT M5",))
#--- A519: v1.9 = v1.8 + the wild-gold skip (Donchian H1 and Pullback M15 skipped when D1 ATR14 / its 100-day median > 1.5),
#    on the demo since 22 Dec 11:52 server (3:22 PM IST, deploy run 51021677093). The replay list has no ATR column, so the
#    yardstick is v1.8's list; the skip removes few trades (v1.9 replay 4.52 vs 4.65 trades a day).
VERSIONS["v1.9"] = dict(VERSIONS["v1.8"], start=pd.Timestamp("2026-12-22 11:52:00"), since="22 Dec 3:22 PM IST")
#--- A562: v2.0 = v1.9 + the advisory desk rule (forecast skip / half size), on the demo since 23 Dec 13:38 server (5:08 PM IST,
#    deploy run 51318347688). The replay list has no forecast column, so the yardstick stays v1.9's list.
VERSIONS["v2.0"] = dict(VERSIONS["v1.9"], start=pd.Timestamp("2026-12-23 13:38:00"), since="23 Dec 5:08 PM IST")
TS = r"(?P<t>\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2})"
PAT = {
    "open": re.compile(TS + r".*\[MIX\s*\] (?P<s>.+?) (?P<side>BUY|SELL) (?:market|limit [\d.]+) lot=(?P<lot>[\d.]+).* ok=1"),
    "close": re.compile(TS + r".*\[MIX\s*\] (?P<s>.+?) closed pnl=(?P<pnl>-?[\d.]+) R=(?P<r>-?[\d.]+)(?P<learn> learn=1)?"),
    "ml": re.compile(TS + r".*\[MIX\s*\] (?P<s>.+?) ML p=(?P<p>[\d.]+) base=(?P<b>[\d.]+).*-> (?P<d>take|skip)"),
    "room": re.compile(TS + r".*\[MIX\s*\] skip: (?P<k>day room|floor room)"),
    "minlot": re.compile(TS + r".*\[MIX\s*\] (?P<s>.+?) skipped: min lot"),   # A481: too small for 0.01 lot on $10K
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


#--- A481: preset Demo_v14_E8rules_10K.set weights; members not listed trade at weight 1.0
WEIGHTS = {"Donchian H1": 0.5, "Donchian M30": 0.35, "15min": 0.25, "5min": 0.125}


def fits_10k(replay: pd.DataFrame, equity: float = 9822.56, risk_pct: float = 0.30, spread: float = 0.25,
             weights: dict | None = None, max_x: float = 1.5) -> pd.DataFrame:
    """Replay trades a $10K account can place: CMixEngine::Lot() skips a trade when its budget rounds below 0.01 lot and
    one 0.01 lot (100 oz, $1 = $1 a 0.01 lot per oz) at its stop would risk more than 1.5x the budget."""
    keep = []
    for _, t in replay.iterrows():
        w = next((v for k, v in (weights or WEIGHTS).items() if k in str(t.strategy)), 1.0)
        budget = equity * risk_pct / 100.0 * w
        eff = abs(float(t.entry) - float(t.stop)) + spread
        lots = int(budget / (eff * 100.0) / 0.01 + 1e-9)
        keep.append(lots >= 1 or eff * 1.0 <= max_x * budget)
    return replay[pd.Series(keep, index=replay.index)]


def scorecard(closes: list) -> list:
    """A483: one line per strategy: trades (learning ones), won, win rate, $ and R total, worst drop from its own peak."""
    if not closes:
        return []
    c = pd.DataFrame(closes).assign(pnl=lambda d: d.pnl.astype(float), r=lambda d: d.r.astype(float), learn=lambda d: d.learn.notna())
    rows = []
    for s, g in c.groupby("s"):
        cum = g.pnl.cumsum(); dd = float((cum - cum.cummax().clip(lower=0)).min())
        rows.append((float(g.pnl.sum()), f"| {s[:28]} | {len(g)} ({int(g.learn.sum())}) | {int((g.r > 0).sum())} | {(g.r > 0).mean():.0%} "
                                         f"| {g.pnl.sum():+.2f} | {g.r.sum():+.2f} | {dd:.2f} |"))
    rows.sort(key=lambda x: -x[0])
    return ["", "**Scorecard by strategy (learning trades in brackets):**", "",
            "| Strategy | Trades | Won | Win rate | $ | R | Worst drop $ |", "|---|---|---|---|---|---|---|"] + [r for _, r in rows]


def report(ev: dict, replay: pd.DataFrame, now: pd.Timestamp, version: str = "v1.4") -> str:
    v = VERSIONS[version]
    days = max(1, len(pd.bdate_range((v["start"] + pd.Timedelta(hours=1)).normalize(), now.normalize())))
    closes = pd.DataFrame(ev["close"]); n = len(closes)
    r = closes.r.astype(float) if n else pd.Series(dtype=float); pnl = closes.pnl.astype(float).sum() if n else 0.0
    ml = pd.DataFrame(ev["ml"]); take = int((ml.d == "take").sum()) if len(ml) else 0; skip = int((ml.d == "skip").sum()) if len(ml) else 0
    if v.get("exclude") and "strategy" in replay.columns:
        replay = replay[~replay.strategy.isin(v["exclude"])]
    rp = fits_10k(replay, weights=v["weights"], max_x=v["max_x"]) if {"entry", "stop", "strategy"} <= set(replay.columns) else replay
    if not len(rp): rp = replay
    rp_n = len(rp); rp_r = float(rp.r.mean()); rp_win = float((rp.r > 0).mean())
    rdays = v["days"] or max(1, len(pd.bdate_range(pd.to_datetime(replay.t_in).min().normalize(), pd.to_datetime(replay.t_in).max().normalize())))
    exp_trades = rp_n / rdays * days
    lines = [f"# Gold bot {version} demo vs replay, {now:%d %b %Y} (day {days})", "",
             f"**Demo since {v['since']}:** {len(ev['open'])} trades opened, {n} closed, "
             f"{int((r > 0).sum()) if n else 0} won, {r.sum():+.2f}R, ${pnl:+.2f}.",
             f"**Replay pace on $10K ({v['window']}, {rp_n} of {len(replay)} replay trades fit 0.01 lot):** about {exp_trades:.0f} "
             f"trades in {days} trading days, {rp_win:.0%} won, {rp_r:+.2f}R a trade.",
             f"**Too small for 0.01 lot (skipped):** {len(ev['minlot'])}.",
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
    lines += scorecard(ev["close"])
    if n:
        lines += ["", "| Closed (server time) | Strategy | R | $ |", "|---|---|---|---|"]
        lines += [f"| {c['t']:%d %b %H:%M} | {c['s'][:40]} | {float(c['r']):+.2f} | {float(c['pnl']):+.2f} |" for c in ev["close"][-15:]]
    return "\n".join(lines) + "\n\nResearch only, not investment advice.\n"


def silence_line(last_log: pd.Timestamp, server_now: pd.Timestamp) -> str:
    """First line of the report (Telegram shows it): how old the bot's last log line is. The EA logs a heartbeat every
    10 minutes, weekends included, so more than 3 hours of silence means it is not running (12-17 Dec 2026: 5 days unseen)."""
    h = (server_now - last_log).total_seconds() / 3600
    if h > 3:
        return f"**BOT SILENT: last log line {last_log:%d %b %H:%M} server time, {h:.0f} hours ago. It is not running; check the server.**\n\n"
    return f"Bot alive: last log line {last_log:%d %b %H:%M} server time.\n\n"


BLOCKERS = {"looking for entries": "state=STATE_SEEK_ENTRY", "guard check": "state=STATE_GUARD_CHECK", "suspended": "state=STATE_SUSPENDED", "no fresh prices": "Stale price detected",
            "spread too wide": "gate closed: spread", "news calendar missing": "Economic calendar unavailable", "restarts": "=== EA BOOT ==="}


def diagnose(text: str, ev: dict, start: pd.Timestamp = START) -> list[str]:
    """Why few trades (Akhil, 18 Dec 2026): per-day counts and the bot's most common log lines since the start.
    Numbers are masked (#), so no price, ticket or account id leaves the server in the report."""
    from collections import Counter
    kinds, days, blocks, hours, tail, last = Counter(), {}, {}, {}, [], None
    for k in ("ml", "minlot", "open", "close", "room"):
        for d in ev[k]:
            days.setdefault(d["t"].normalize(), Counter())[k] += 1
    for line in text.splitlines():
        m = re.search(TS + r".*?\[(?P<tag>[A-Za-z_]+)\s*\]\s*(?P<msg>.*)", line)
        if m and pd.Timestamp(m["t"].replace(".", "-")) >= start:
            kinds[(m["tag"], re.sub(r"-?\d+(?:\.\d+)?", "#", m["msg"])[:90])] += 1
            t = pd.Timestamp(m["t"].replace(".", "-")); tail.append(f"{t:%d %b %H:%M} [{m['tag']}] " + re.sub(r"-?\d+(?:\.\d+)?", "#", m["msg"])[:110]); del tail[:-12]
            if last is None or t.normalize() != last.normalize():
                hours = {}
            last = t
            for key, needle in BLOCKERS.items():
                if needle in m["msg"]:
                    blocks.setdefault(t.normalize(), Counter())[key] += 1; hours.setdefault(t.hour, Counter())[key] += 1
    out = ["", "## Why so few trades: what the bot logged", "", "| Day (server) | Signals at the ML gate | Too small for 0.01 lot | Opened | Closed | Safety skips |", "|---|---|---|---|---|---|"]
    out += [f"| {d:%d %b} | {c['ml']} | {c['minlot']} | {c['open']} | {c['close']} | {c['room']} |" for d, c in sorted(days.items())] or ["| (no signal lines yet) | 0 | 0 | 0 | 0 | 0 |"]
    out += ["", "| Day (server) | " + " | ".join(BLOCKERS) + " |", "|---|" + "---|" * len(BLOCKERS)]
    out += [f"| {d:%d %b} | " + " | ".join(str(c[k]) for k in BLOCKERS) + " |" for d, c in sorted(blocks.items())]
    if hours:
        out += ["", f"Last day by hour (server time; last log line {last:%d %b %H:%M}): " + ", ".join(f"{h:02d}h {c['looking for entries']}/{c['guard check'] + c['suspended']}/{c['no fresh prices']}" for h, c in sorted(hours.items())) + "  (looking / blocked / no prices)"]
        out += ["", "Last log lines (numbers masked):"] + [f"- {x}" for x in tail[-12:]]
    out += ["", "Most common log lines (numbers masked):"] + [f"- {n}x [{tag}] {msg}" for (tag, msg), n in kinds.most_common(14)]
    return out


def main(log: str, out: str, replay: str = str(REPLAY), version: str = "v1.4") -> int:
    text = Path(log).read_text(errors="replace")
    start = VERSIONS[version]["start"]
    ev = parse(text, start)
    stamps = re.findall(r"\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2}", text)        # last line of any kind = how far the log goes
    now = max([pd.Timestamp(x.replace(".", "-")) for x in stamps[-50:]] + [start])
    md = report(ev, pd.read_csv(replay), now, version)
    md = silence_line(now, pd.Timestamp.now("UTC").tz_localize(None) + pd.Timedelta(hours=2)) + md
    md = md.replace("\n\nResearch only, not investment advice.\n", "\n" + "\n".join(diagnose(text, ev, start)) + "\n\nResearch only, not investment advice.\n")
    Path(out).parent.mkdir(parents=True, exist_ok=True); Path(out).write_text(md); print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
