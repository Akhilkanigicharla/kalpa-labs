#!/usr/bin/env python3
"""A481: ML check feed. Reads the gold EA's own log on the bot server and sends what the ML gate decided to
Akhil's PostHog project, so the private "Is the ML brain working?" page can show it on his phone.

Read-only towards trading: it only READS files in MQL5/Files and two settings lines (never the login lines of
kalpa_start.ini), and it never talks to MT5. It sends no login, password, account number or server address.
Runs every 5 minutes (kalpa-mlfeed.timer). Standard library only.

Events (distinct_id "kalpa-gold-bot", no person profile):
  gold_ml_decision  one per "<strategy> ML p=.. base=.. -> take|skip" line, one per "<strategy> ML brain BUY|SELL p=.. cut=..
                    -> take|skip|would skip" line (base = the cut, decision "watch" for would skip), or "ML inputs not ready"
  gold_order        an order the EA sent (market or limit), with ok and return code
  gold_close        a mix trade closed: pnl and R
  gold_skip         a setup stopped after the ML gate (risk room, order checks, brain score, trading gate)
  gold_boot         EA start-up lines (boot, mix engine init, ML track-record load)
  gold_status       once per run: heartbeat age, state, preset, ML switches, news file freshness, new lines read

Usage: kalpa_mlfeed.py [--dry-run]      (--dry-run prints the events instead of sending them)
Env:   KALPA_FILES (MQL5/Files folder), KALPA_STATE (state folder), KALPA_POSTHOG_HOST, KALPA_POSTHOG_KEY
"""
import datetime as dt
import glob
import hashlib
import json
import os
import re
import sys
import time
import urllib.request
import uuid

FILES = os.environ.get("KALPA_FILES", "/home/mt5/.wine/drive_c/Program Files/MetaTrader 5/MQL5/Files")
INI = os.environ.get("KALPA_INI", "/home/mt5/.wine/drive_c/kalpa_start.ini")
STATE = os.environ.get("KALPA_STATE", "/var/lib/kalpa")
HOST = os.environ.get("KALPA_POSTHOG_HOST", "https://eu.i.posthog.com")
# PostHog project API keys are write-only ingest keys, made to sit in public web pages (posthog.com/docs/api)
KEY = os.environ.get("KALPA_POSTHOG_KEY", "phc_maGH3EQuPJgNo9Zb3Zw94QL9BaSERKEURVs7qVcbs35j")
DISTINCT = "kalpa-gold-bot"
LOG = "EA_XAUUSD_log.txt"
FIRST_READ = 3_000_000          # first run: only the last 3 MB of the log
MAX_READ = 2_000_000            # per run, so one run stays small
BATCH = 200
NS = uuid.UUID("6f0c1b1e-5a8f-4c55-9d2e-7a1b9e0c4a81")

LINE = re.compile(r"^\[(\w+)\]\s+(\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d) \[(\w+)\s*\] (.*?)(?:  \{(.*)\})?\s*$")
NAME = r"(\S.{0,60}?)"          # strategy names have spaces: "EMT M5", "MSNR qm long H1" (11 Dec fix)
R_ML = re.compile(NAME + r" ML p=([-\d.]+) base=([-\d.]+)(.*?) -> (take|skip)$")
R_NEWS = re.compile(r"news\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)")
R_NOTREADY = re.compile(NAME + r" ML (?:brain )?inputs not ready: skipped$")
R_BRAINALL = re.compile(NAME + r" ML brain (BUY|SELL) p=([-\d.]+) cut=([-\d.]+) -> (take|skip|would skip.*)$")   # A491 brain (v1.5 on), 17 Dec fix
R_ORDER = re.compile(r"^" + NAME + r" (BUY|SELL) (market|limit)( [\d.]+)? lot=([\d.]+) sl=([\d.]+)(.*?) ok=(\d) rc=(\d+)")
R_DRY = re.compile(r"^DRY-RUN " + NAME + r" (BUY|SELL) (market|limit)")
R_CLOSE = re.compile(NAME + r" closed pnl=([-\d.]+) R=([-\d.]+)$")
R_SKIP = re.compile(NAME + r" skipped: (.*)$")
R_BRAIN = re.compile(NAME + r" skipped by brain: score ([-\d.]+) < ([-\d.]+)$")
R_ROOM = re.compile(r"^skip: (day room|floor room)")
R_STOP = re.compile(NAME + r" skipped: stop ([\d.]+) < min ([\d.]+)$")
R_MINLOT = re.compile(NAME + r" skipped: (min lot .*)$")
R_INIT = re.compile(r"Mix engine init: (\d+) strategies.*dry_run=(\d), ready=(\d)")
R_HIST = re.compile(r"ML gate: (\d+) closed mix trades loaded")
R_HB = re.compile(r"ALIVE state=(\S+) equity=([-\d.]+) suspend=(\S+) time=(\d{4}\.\d\d\.\d\d \d\d:\d\d(?::\d\d)?)")


def server_time(s):
    return dt.datetime.strptime(s, "%Y.%m.%d %H:%M:%S")


def parse_line(line, offset_s):
    """One log line -> (event name, properties) or None. offset_s = broker server time minus UTC, in seconds."""
    m = LINE.match(line.rstrip("\r\n"))
    if not m:
        return None
    level, ts, module, msg, _ctx = m.groups()
    utc = server_time(ts) - dt.timedelta(seconds=offset_s)
    base = {"server_time": ts, "level": level, "module": module}
    ev = None
    if module == "MIX":
        if (g := R_ML.match(msg)):
            p, b = float(g[2]), float(g[3])
            n = R_NEWS.search(g[4])
            ev = ("gold_ml_decision", {"strategy": g[1], "p": p, "base": b, "margin": round(p - b, 4),
                                       "decision": g[5], "inputs": 26 if n else 23, "news_used": bool(n),
                                       "news_t1": float(n[1]) if n else None, "news_t5": float(n[2]) if n else None,
                                       "news_vol": float(n[3]) if n else None,
                                       "news_note": "" if n else g[4].strip()})
        elif (g := R_BRAINALL.match(msg)):
            p, b = float(g[3]), float(g[4])
            ev = ("gold_ml_decision", {"strategy": g[1], "side": g[2], "p": p, "base": b, "margin": round(p - b, 4),
                                       "decision": "watch" if g[5].startswith("would") else g[5], "brain": "all",
                                       "inputs": 16, "news_used": False})
        elif (g := R_NOTREADY.match(msg)):
            ev = ("gold_ml_decision", {"strategy": g[1], "decision": "not_ready", "inputs": 0, "news_used": False})
        elif (g := R_DRY.match(msg)):
            ev = ("gold_order", {"strategy": g[1], "side": g[2], "kind": g[3], "dry_run": True, "ok": False})
        elif (g := R_ORDER.match(msg)):
            ev = ("gold_order", {"strategy": g[1], "side": g[2], "kind": g[3], "lot": float(g[5]), "sl": float(g[6]),
                                 "ok": g[8] == "1", "rc": int(g[9]), "dry_run": False})
        elif (g := R_CLOSE.match(msg)):
            ev = ("gold_close", {"strategy": g[1], "pnl": float(g[2]), "r": float(g[3])})
        elif (g := R_BRAIN.match(msg)):
            ev = ("gold_skip", {"strategy": g[1], "stage": "brain", "reason": f"brain score {g[2]} < {g[3]}"})
        elif (g := R_STOP.match(msg)):
            ev = ("gold_skip", {"strategy": g[1], "stage": "stop_size", "reason": msg[len(g[1]) + 10:]})
        elif (g := R_MINLOT.match(msg)):
            ev = ("gold_skip", {"strategy": g[1], "stage": "min_lot", "reason": g[2][:160]})
        elif (g := R_SKIP.match(msg)):
            ev = ("gold_skip", {"strategy": g[1], "stage": "order_check", "reason": g[2][:160]})
        elif (g := R_ROOM.match(msg)):
            ev = ("gold_skip", {"strategy": "", "stage": "risk_room", "reason": g[1]})
        elif (g := R_INIT.match(msg)):
            ev = ("gold_boot", {"what": "mix_init", "strategies": int(g[1]), "dry_run": g[2] == "1", "ready": g[3] == "1"})
        elif (g := R_HIST.search(msg)):
            ev = ("gold_boot", {"what": "ml_history", "closed_trades": int(g[1])})
        elif msg.startswith("gate closed: "):
            ev = ("gold_skip", {"strategy": "", "stage": "trading_gate", "reason": msg[13:173]})
    elif module == "LOGGER" and "EA BOOT" in msg:
        ev = ("gold_boot", {"what": "ea_boot", "detail": (_ctx or "")[:160]})
    if not ev:
        return None
    name, props = ev
    props.update(base)
    props["time_utc"] = utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    return name, props


def event(name, props, ts_utc, key_text):
    props = dict(props, **{"$process_person_profile": False, "$lib": "kalpa-mlfeed"})
    return {"event": name, "distinct_id": DISTINCT, "timestamp": ts_utc, "properties": props,
            "uuid": str(uuid.uuid5(NS, key_text))}


def load_state():
    try:
        with open(os.path.join(STATE, "mlfeed.json")) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(st):
    os.makedirs(STATE, exist_ok=True)
    tmp = os.path.join(STATE, "mlfeed.json.tmp")
    with open(tmp, "w") as f:
        json.dump(st, f)
    os.replace(tmp, os.path.join(STATE, "mlfeed.json"))


def heartbeat(now_utc):
    """(props, offset seconds or None). The offset (server time - UTC) is read off a fresh heartbeat."""
    path = os.path.join(FILES, "EA_XAUUSD_heartbeat.txt")
    try:
        mtime = dt.datetime.fromtimestamp(os.path.getmtime(path), dt.timezone.utc).replace(tzinfo=None)
        with open(path, encoding="latin-1") as f:
            text = f.read(400)
    except OSError:
        return {"hb": "missing"}, None
    age = (now_utc - mtime).total_seconds() / 60
    props = {"hb": "ok", "hb_age_min": round(age, 1), "hb_utc": mtime.strftime("%Y-%m-%dT%H:%M:%SZ")}
    m = R_HB.search(text)
    off = None
    if m:
        props.update(state=m[1], equity=float(m[2]), suspend=m[3])
        t = m[4] if len(m[4]) > 16 else m[4] + ":00"
        delta = (server_time(t) - mtime).total_seconds()
        rounded = round(delta / 1800) * 1800
        if age < 10 and abs(delta - rounded) < 180 and abs(rounded) <= 14 * 3600:
            off = rounded          # TimeCurrent stops when the market is shut, so only a fresh, clean heartbeat counts
    return props, off


def file_info(name, now_utc):
    path = os.path.join(FILES, name)
    try:
        st = os.stat(path)
    except OSError:
        return {"exists": False}
    return {"exists": True, "age_h": round((now_utc.timestamp() - st.st_mtime) / 3600, 2), "bytes": st.st_size}


def news_info(now_utc):
    info = file_info("kalpa_news_tone.csv", now_utc)
    if info.get("exists"):
        days = []
        try:
            with open(os.path.join(FILES, "kalpa_news_tone.csv"), encoding="latin-1") as f:
                for row in f:
                    p = row.strip().split(",")
                    if len(p) == 3 and re.match(r"\d{4}\.\d\d\.\d\d$", p[0]):
                        days.append(p[0])
        except OSError:
            pass
        info.update(rows=len(days), last_day=max(days) if days else "", first_day=min(days) if days else "")
    return info


def preset_info():
    """Only the preset name from kalpa_start.ini (the login lines are never read into memory past this match),
    then the ML switches from that preset."""
    out = {"preset": ""}
    try:
        with open(INI, encoding="latin-1") as f:
            for row in f:
                if row.startswith("ExpertParameters="):
                    out["preset"] = row.split("=", 1)[1].strip()[:80]
                    break
    except OSError:
        return out
    if re.match(r"^[A-Za-z0-9._-]+\.set$", out["preset"]):
        path = os.path.join(os.path.dirname(FILES), "Presets", out["preset"])
        try:
            with open(path, encoding="utf-16" if open(path, "rb").read(2) in (b"\xff\xfe", b"\xfe\xff") else "latin-1") as f:
                for row in f:
                    k, _, v = row.strip().partition("=")
                    if k in ("inp_MixMLGate", "inp_MixMLNews", "inp_DryRun"):
                        out[k[4:]] = v.split("||")[0].strip().lower() in ("true", "1")
        except OSError:
            pass
    return out


def ex5_info():
    path = os.path.join(os.path.dirname(FILES), "Experts", "EA_XAUUSD", "EA_XAUUSD.ex5")
    try:
        return {"ex5_built_utc": dt.datetime.fromtimestamp(os.path.getmtime(path), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    except OSError:
        return {"ex5_built_utc": ""}


def new_text(st):
    """Return (text, new state for the log position). Follows one rotation (log renamed to EA_XAUUSD_log_*.txt)."""
    path = os.path.join(FILES, LOG)
    try:
        s = os.stat(path)
    except OSError:
        return "", st.get("pos", {})
    pos = st.get("pos")
    chunks = []
    if pos and pos.get("ino") != s.st_ino:
        for old in sorted(glob.glob(os.path.join(FILES, "EA_XAUUSD_log_*.txt")), reverse=True)[:3]:
            try:
                if os.stat(old).st_ino == pos["ino"]:
                    with open(old, "rb") as f:
                        f.seek(pos["off"])
                        chunks.append(f.read(MAX_READ))
                    break
            except OSError:
                continue
        pos = None
    if not pos:
        start = max(0, s.st_size - FIRST_READ) if not st.get("pos") else 0
    else:
        start = pos["off"] if pos["off"] <= s.st_size else 0     # shrank = a fresh file
    with open(path, "rb") as f:
        f.seek(start)
        data = f.read(MAX_READ)
    end = data.rfind(b"\n") + 1                                   # only whole lines; the rest waits for next run
    if start > 0 and not st.get("pos"):
        first = data.find(b"\n") + 1                              # first run started mid-line
        data, start = data[first:end], start + first
        end = len(data)
    else:
        data = data[:end]
    chunks.append(data)
    return b"".join(chunks).decode("latin-1"), {"ino": s.st_ino, "off": start + end}


def send(events, dry):
    if dry:
        for e in events:
            print(json.dumps(e, sort_keys=True))
        return True
    for i in range(0, len(events), BATCH):
        body = json.dumps({"api_key": KEY, "batch": events[i:i + BATCH]}).encode()
        for k in range(3):
            try:
                req = urllib.request.Request(HOST + "/batch/", body, {"Content-Type": "application/json",
                                                                       "User-Agent": "kalpa-mlfeed/1.0"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    if r.status == 200:
                        break
            except Exception as e:        # network or HTTP error: back off, then give up for this run
                err = type(e).__name__
            time.sleep(2 * (k + 1))
        else:
            print(f"send failed ({err}); will retry next run", file=sys.stderr)
            return False
    return True


def main(argv):
    dry = "--dry-run" in argv
    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    st = load_state()
    hb, off = heartbeat(now)
    if off is not None:
        st["offset_s"] = off
    offset = st.get("offset_s", 7200)                              # MetaQuotes-Demo runs on GMT+2 in winter
    backfill = st.get("v") != 2 and bool(st.get("pos"))
    if backfill:
        st = dict(st, pos=None)            # read the last 3 MB again: lines with a spaced strategy name were dropped before v2
    text, pos = new_text(st)
    events, counts, last = [], {}, ""
    for line in text.splitlines():
        r = parse_line(line, offset)
        if r and backfill and not r[1].get("strategy"):
            r = None                       # sent by the first version already
        if r:
            name, props = r
            counts[name] = counts.get(name, 0) + 1
            events.append(event(name, props, props["time_utc"], hashlib.sha1(line.encode()).hexdigest() + name))
            last = props["time_utc"]
    status = {**hb, **preset_info(), **ex5_info(), "offset_h": offset / 3600, "new_events": counts,
              "news": news_info(now), "trades_csv": file_info("EA_XAUUSD_trades.csv", now),
              "lines_read": text.count("\n"), "last_event_utc": last}
    try:
        status["service"] = os.popen("systemctl is-active kalpa-mt5 2>/dev/null").read().strip()[:20]
    except OSError:
        status["service"] = ""
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    events.append(event("gold_status", status, stamp, "status" + stamp))
    if send(events, dry):
        if not dry:
            st["pos"] = pos
            st["v"] = 2
            st["last_ok_utc"] = stamp
            save_state(st)
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
