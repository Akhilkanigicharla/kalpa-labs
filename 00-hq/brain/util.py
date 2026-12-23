"""Shared helpers for the company brain: time, redaction, the one HTTP function, JSON from model text.
Standard library only (the brain runs on a 1 GB Oracle box next to n8n)."""
import json, re, time, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
UA = "kalpa-brain/1.0"
SECRETISH = re.compile(r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9-]{20,}|gsk_[A-Za-z0-9]{20,}|"
                       r"AIza[0-9A-Za-z_-]{30,}|\d{8,10}:[A-Za-z0-9_-]{30,})")
URLISH = re.compile(r"https?://\S+")


def now_utc():
    return datetime.now(timezone.utc)


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def redact(text):
    return SECRETISH.sub("[redacted]", str(text))


def clean_line(text, limit=160):
    """Model or repo text going into a Telegram note: no links, no secrets, one line, capped."""
    t = URLISH.sub("[link]", redact(text)).replace("\n", " ").strip()
    return t[:limit]


# ---------------------------------------------------------------- HTTP with timeouts, retries and backoff
def http(method, url, headers=None, body=None, timeout=30, tries=3, raw=False):
    data = json.dumps(body).encode() if isinstance(body, (dict, list)) else body
    hdr = {"User-Agent": UA, **(headers or {})}
    if isinstance(body, (dict, list)):
        hdr["Content-Type"] = "application/json"
    for i in range(tries):
        req = urllib.request.Request(url, data=data, method=method, headers=hdr)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data_in = r.read()
                if raw == "bytes":
                    return r.status, data_in
                text = data_in.decode("utf-8", "replace")
                return r.status, (text if raw else (json.loads(text) if text.strip() else {}))
        except urllib.error.HTTPError as e:
            text = e.read().decode("utf-8", "replace")[:2000]
            retry = e.code in (429, 500, 502, 503, 504) and i < tries - 1
            if not retry:
                return e.code, {"error": text}
            wait = e.headers.get("Retry-After")
            time.sleep(min(float(wait), 60) if wait and wait.isdigit() else 2 ** (i + 1))
        except Exception as e:  # network: back off and retry, never crash the loop
            if i == tries - 1:
                return 0, {"error": f"{type(e).__name__}"}
            time.sleep(2 ** (i + 1))
    return 0, {"error": "no answer"}


def first_json(text):
    """The first JSON object in a model answer (models wrap JSON in prose or ``` fences)."""
    if not text:
        return None
    t = re.sub(r"```(?:json)?", "", text)
    start = t.find("{")
    while start != -1:
        depth = 0
        for i in range(start, len(t)):
            depth += {"{": 1, "}": -1}.get(t[i], 0)
            if depth == 0:
                try:
                    return json.loads(t[start:i + 1])
                except ValueError:
                    break
        start = t.find("{", start + 1)
    return None
