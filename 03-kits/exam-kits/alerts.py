#!/usr/bin/env python3
"""Exam alerts (A163): remind 7, 3 and 1 days before each official exam date.

Dates come only from dates.json (each row: exam id, event, ISO date, the official page it was read from, checked date).
Modes:
  (default)  dry run: print today's reminders, send nothing.
  --test     send ONE sample reminder (next upcoming date) to Akhil's PRIVATE chat (CEO_CHAT_ID). Ids starting with "-"
             are channels/groups and are refused, so a test can never reach the public.
  --channel  post today's reminders to the exam channel (EXAM_CHANNEL_ID). Refused unless EXAM_ALERTS_GO=1, which Akhil
             sets only after he says "go" (CLAUDE.md rule 9). Never TELEGRAM_CHAT_ID: that is the deals channel.
Users opt in by joining the channel; no phone numbers or chat ids are stored (DPDP, TRAI).
Stdlib only. The bot token is never printed.
"""
import argparse, datetime as dt, json, os, pathlib, sys, time, urllib.error, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
DAYS = (7, 3, 1)
LANGS = ("en", "te", "hi", "tenglish", "hinglish")
T = {  # {n} days left; the "1" form says tomorrow
    "en": ("⏰ {exam}: {event} in {n} days ({date}).", "⏰ {exam}: {event} is tomorrow ({date}).", "Confirm on the official site: {url}"),
    "te": ("⏰ {exam}: {event} కి ఇంకా {n} రోజులు ({date}).", "⏰ {exam}: {event} రేపే ({date}).", "అధికారిక సైట్‌లో చెక్ చేయండి: {url}"),
    "hi": ("⏰ {exam}: {event} में {n} दिन बाकी ({date})।", "⏰ {exam}: {event} कल है ({date})।", "आधिकारिक साइट पर पक्का करें: {url}"),
    "tenglish": ("⏰ {exam}: {event} ki inka {n} rojulu ({date}).", "⏰ {exam}: {event} repe ({date}).", "Official site lo check cheyyandi: {url}"),
    "hinglish": ("⏰ {exam}: {event} mein {n} din baaki ({date}).", "⏰ {exam}: {event} kal hai ({date}).", "Official site par confirm karein: {url}"),
}
MAX_ROWS, MAX_TEXT = 500, 120


def known_exams():
    ids = {p.stem for p in (HERE / "exams").glob("*.json")}
    return ids | {p.name for p in HERE.parent.iterdir() if p.is_dir() and p.name.startswith("gate-")}


def load(path, known=None):
    """Validate every row; a bad row stops the run (wrong dates are worse than none)."""
    rows = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise ValueError(f"dates.json must be a list of at most {MAX_ROWS} rows")
    known = known_exams() if known is None else known
    out = []
    for i, r in enumerate(rows, 1):
        if not isinstance(r, dict):
            raise ValueError(f"row {i}: not an object")
        for k in ("exam", "name", "event", "date", "source", "checked"):
            if not isinstance(r.get(k), str) or not r[k].strip() or len(r[k]) > (300 if k == "source" else MAX_TEXT):
                raise ValueError(f"row {i}: '{k}' missing or too long")
        if r["exam"] not in known:
            raise ValueError(f"row {i}: unknown exam id '{r['exam']}'")
        if not r["source"].startswith("https://"):
            raise ValueError(f"row {i}: source must be an https official page")
        try:
            d, c = dt.date.fromisoformat(r["date"]), dt.date.fromisoformat(r["checked"])
        except ValueError:
            raise ValueError(f"row {i}: date/checked must be YYYY-MM-DD") from None
        out.append({**r, "date": d, "checked": c})
    return out


def due(rows, today):
    """Rows whose date is exactly 7, 3 or 1 days after today, nearest first."""
    hits = [(r, (r["date"] - today).days) for r in rows]
    return sorted([(r, n) for r, n in hits if n in DAYS], key=lambda x: (x[1], x[0]["exam"]))


def text(row, n, langs=("en", "te")):
    parts = []
    for lang in langs:
        many, one, tail = T[lang]
        v = {"exam": row["name"], "event": row["event"], "n": n, "date": row["date"].strftime("%d %b %Y"), "url": row["source"]}
        parts.append((one if n == 1 else many).format(**v) + " " + tail.format(**v))
    return "\n\n".join(parts)


def private_chat(chat_id):
    return bool(chat_id) and not str(chat_id).startswith("-")


def send(token, chat_id, msg, tries=3, wait=2.0, opener=urllib.request.urlopen):
    body = json.dumps({"chat_id": chat_id, "text": msg, "disable_web_page_preview": True}).encode()
    for k in range(tries):
        req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", body, {"Content-Type": "application/json"})
        try:
            with opener(req, timeout=20) as r:
                return r.status
        except urllib.error.HTTPError as e:
            if e.code < 500 and e.code != 429:
                return e.code  # 4xx: retrying will not help
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(wait * (2 ** k))
    return 0


def main(argv=None, env=os.environ, opener=urllib.request.urlopen, wait=2.0):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--test", action="store_true")
    g.add_argument("--channel", action="store_true")
    ap.add_argument("--dates", default=str(HERE / "dates.json"))
    ap.add_argument("--today", help="YYYY-MM-DD (default: today in IST)")
    ap.add_argument("--lang", default="en,te", help="comma list from " + ",".join(LANGS))
    a = ap.parse_args(argv)
    langs = tuple(x.strip() for x in a.lang.split(",") if x.strip())
    if not langs or any(x not in LANGS for x in langs):
        print(f"--lang must use {','.join(LANGS)}", file=sys.stderr); return 2
    today = dt.date.fromisoformat(a.today) if a.today else dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date()
    rows = load(a.dates)
    token = env.get("TELEGRAM_BOT_TOKEN", "")

    if a.test:
        nxt = sorted((r for r in rows if r["date"] > today), key=lambda r: r["date"])
        if not nxt:
            print("no upcoming dates in dates.json"); return 1
        r = nxt[0]
        msgs = ["[TEST · only you see this]\n" + text(r, (r["date"] - today).days, langs)]
        chat = env.get("CEO_CHAT_ID", "")
        if not private_chat(chat):
            print("refusing: CEO_CHAT_ID must be Akhil's private chat", file=sys.stderr); return 2
    else:
        msgs = [text(r, n, langs) for r, n in due(rows, today)]
        chat = env.get("EXAM_CHANNEL_ID", "")
        if a.channel and env.get("EXAM_ALERTS_GO") != "1":
            print("refusing: EXAM_ALERTS_GO is not 1 (Akhil has not said go)", file=sys.stderr); return 2
        if a.channel and (not chat or chat == env.get("TELEGRAM_CHAT_ID")):
            print("refusing: EXAM_CHANNEL_ID missing or equal to the deals channel", file=sys.stderr); return 2

    print(f"{today}: {len(msgs)} reminder(s)")
    for m in msgs:
        print("---\n" + m)
    if not (a.test or a.channel):
        return 0
    if not token:
        print("(dry run: TELEGRAM_BOT_TOKEN not set)"); return 0
    bad = [s for s in (send(token, chat, m, wait=wait, opener=opener) for m in msgs) if s != 200]
    if bad:
        print(f"telegram send failed: {bad}", file=sys.stderr); return 1
    print(f"sent {len(msgs)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
