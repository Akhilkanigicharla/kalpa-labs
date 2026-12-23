#!/usr/bin/env python3
"""Telangana / AP government job alerts for Telegram (world b3 add-on, roadmap A525; Akhil 22 Dec 2026: "Build the bot").

Reads only the official recruitment pages in sources.json, finds links that are new since the last run, and posts each
one to the Kalpa job-alerts Telegram channel with the board's own wording, the official link and, where one fits, a free
Kalpa notes page. Python standard library only; runs free on GitHub Actions (job-alerts.yml).

How an alert earns a post (three checks, so a wrong or vanished link is never posted):
  1. Official host: the link's host must be in that source's allowed_hosts (gov.in board sites only).
  2. Seen twice: a new link is held as "pending" and posted only when the next run still finds it on the official page.
  3. Link alive: just before posting, the link itself must answer 2xx. A link that fails is retried for up to 6 runs.
The first run of a source only records what is already there ("seeding") and posts nothing, so the channel never gets
a flood of old notices. Nothing is rewritten by an AI: the title is the board's own text.

Safety:
  * Dry run is the default (prints only). A real post needs --live, TELEGRAM_BOT_TOKEN and Akhil's "go" (the file LIVE
    next to this script, or repo variable JOBS_LIVE=go). Posts go to @Kalplabs unless TG_JOBS_CHANNEL_ID is set.
    The token is never printed or stored.
  * A source that can't be read is reported and skipped; it never produces an alert and never wipes its state.
  * No personal data: the bot posts to a channel and stores nothing about readers.

Usage:
  python alerts.py                       # dry run: fetch, update a copy of the state, print what would be posted
  python alerts.py --live                # post (needs the token and Akhil's go) and save state.json
  python alerts.py --preview out.html    # also write a phone-size preview of the messages
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
IST = timezone(timedelta(hours=5, minutes=30))
UA = "Mozilla/5.0 (compatible; KalpaJobAlerts/1.0; +https://kalpalabs.dpdns.org/)"
TELEGRAM_LIMIT = 4096
MAX_PAGE_BYTES = 3_000_000
MAX_TITLE = 300
MAX_LINK_TRIES = 6
MAX_POSTS_PER_RUN = 8          # a burst beyond this waits for the next run (no channel floods)
KEEP_SEEN = 3000               # per source; oldest keys are dropped after this
GENERIC = {"click here", "here", "download", "view", "view more", "more", "read more", "new", "pdf", "link", "open",
           "apply", "apply online", "details", "notification", "web note", "click", "download pdf", "view details"}
UTM = "utm_source=telegram&utm_medium=job_alerts"


# ---------------------------------------------------------------- parsing
class LinkParser(HTMLParser):
    """Collects (href, anchor text, text of the enclosing table row or list item, last heading above it)."""

    BLOCKS = ("tr", "li", "p", "div")
    HEADINGS = ("h1", "h2", "h3", "h4", "h5")

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str, str, str]] = []
        self._a: list | None = None        # [href, text parts]
        self._blocks: list[list] = []      # stack of [tag, text parts, pending links]
        self._h: list | None = None        # text parts of the heading being read
        self.heading = ""

    def handle_starttag(self, tag, attrs):
        if tag in self.BLOCKS:
            self._blocks.append([tag, [], []])
        if tag in self.HEADINGS:
            self._h = []
        if tag == "a":
            href = dict(attrs).get("href") or ""
            self._a = [href, []]

    def handle_data(self, data):
        if self._a is not None:
            self._a[1].append(data)
        if self._h is not None:
            self._h.append(data)
        if self._blocks:
            self._blocks[-1][1].append(data)

    def handle_endtag(self, tag):
        if tag in self.HEADINGS and self._h is not None:
            self.heading = clean(" ".join(self._h))
            self._h = None
        if tag == "a" and self._a is not None:
            href, parts = self._a
            self._a = None
            text = clean(" ".join(parts))
            if self._blocks:
                self._blocks[-1][2].append((href, text, self.heading))
            else:
                self.links.append((href, text, "", self.heading))
        if tag in self.BLOCKS:
            # close the nearest open block of this tag (tolerates sloppy government HTML)
            for i in range(len(self._blocks) - 1, -1, -1):
                if self._blocks[i][0] == tag:
                    blk = self._blocks.pop(i)
                    row = clean(" ".join(blk[1]))
                    for href, text, head in blk[2]:
                        self.links.append((href, text, row, head))
                    if self._blocks:   # outer blocks also see this text
                        self._blocks[-1][1].extend(blk[1])
                    break

    def close(self):
        super().close()
        while self._blocks:
            blk = self._blocks.pop()
            row = clean(" ".join(blk[1]))
            for href, text, head in blk[2]:
                self.links.append((href, text, row, head))


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def bare(text: str) -> str:
    """Text without leading/trailing arrows, bullets and emoji (some boards put '↗' before every link)."""
    return re.sub(r"^[^\w(]+|[^\w).]+$", "", clean(text))


def title_for(text: str, row: str, heading: str = "") -> str:
    """The board's own words: the link text, else the row around it, else the heading above it plus the link text."""
    t = bare(text)
    generic = not t or t.lower().strip(" .:-|") in GENERIC or len(t) < 6 or len(t.split()) <= 3
    if generic:
        r = bare(row)
        if r and r.lower() != t.lower() and len(r) > len(t):
            t = r
        elif heading:
            t = f"{bare(heading)}: {t}" if t else bare(heading)
    t = re.sub(r"\b(click here|download|view)\b\.?$", "", t, flags=re.I).strip(" -|:")
    return t[:MAX_TITLE].rstrip() + ("…" if len(t) > MAX_TITLE else "")


def item_key(url: str) -> str:
    """Stable id for a link. TGPSC preview links carry a base64 path plus an access time; keep only the file path."""
    p = urllib.parse.urlsplit(url)
    m = re.search(r"/preview/([A-Za-z0-9+/=_-]+)", p.path)
    if m:
        raw = m.group(1)
        for cut in range(len(raw), max(len(raw) - 24, 0), -1):   # the site appends a fixed tail after the base64
            chunk = raw[:cut]
            try:
                dec = base64.b64decode(chunk + "=" * (-len(chunk) % 4), validate=False).decode("utf-8")
            except (ValueError, UnicodeDecodeError):
                continue
            if "accesstime=" not in dec and ".pdf" not in dec.lower():
                continue
            return f"{p.netloc.lower()}/preview:{dec.split('accesstime=')[0]}"
    query = urllib.parse.parse_qsl(p.query, keep_blank_values=True)
    query = [(k, v) for k, v in query if not k.lower().startswith(("utm_", "accesstime")) and k.lower() not in {"t", "ts", "_"}]
    return f"{p.netloc.lower()}{p.path}" + ("?" + urllib.parse.urlencode(sorted(query)) if query else "")


def candidates(source: dict, page_url: str, page_html: str) -> dict[str, dict]:
    """Official links on one page that look like notices: {key: {url, title}}."""
    parser = LinkParser()
    parser.feed(page_html)
    parser.close()
    allowed = {h.lower() for h in source["allowed_hosts"]}
    include = [re.compile(p, re.I) for p in source.get("include", [])]
    out: dict[str, dict] = {}
    for href, text, row, head in parser.links:
        href = (href or "").strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        url = safe_url(urllib.parse.urljoin(page_url, href))
        p = urllib.parse.urlsplit(url)
        if p.scheme != "https" or p.hostname is None or p.hostname.lower() not in allowed:
            continue                                   # check 1: official host only
        if p.username or p.password or p.port not in (None, 443):
            continue
        if include and not any(rx.search(url) or rx.search(text) for rx in include):
            continue
        title = title_for(text, row, head)
        if len(title) < 6:
            continue
        key = item_key(url)
        if key not in out or len(title) > len(out[key]["title"]):
            out[key] = {"url": url, "title": title}
    return out


# ---------------------------------------------------------------- network
def fetch(url: str, timeout: int = 30) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-IN,en"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(MAX_PAGE_BYTES + 1)
            if len(body) > MAX_PAGE_BYTES:
                return 0, ""
            charset = r.headers.get_content_charset() or "utf-8"
            return r.status, body.decode(charset, "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception:  # noqa: BLE001 - any network failure means "not readable this run"
        return 0, ""


def fetch_rendered(url: str, timeout: int = 45) -> tuple[int, str]:
    """For boards whose page is built by JavaScript (TGPRB): open it in headless Chromium and read the finished page.
    Playwright is installed only in the workflow (pinned there); without it the source is reported as not read."""
    try:
        from playwright.sync_api import sync_playwright  # noqa: PLC0415 - optional, CI only
    except ImportError:
        return 0, ""
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(user_agent=UA)
            resp = page.goto(url, wait_until="networkidle", timeout=timeout * 1000)
            body = page.content()
            code = resp.status if resp else 0
            browser.close()
            return code, body[:MAX_PAGE_BYTES]
    except Exception:  # noqa: BLE001 - a page that won't render is "not readable this run"
        return 0, ""


def safe_url(url: str) -> str:
    """Boards sometimes put spaces in PDF names; send a properly quoted link to Telegram and to the link check."""
    p = urllib.parse.urlsplit(url.strip())
    return urllib.parse.urlunsplit((p.scheme, p.netloc, urllib.parse.quote(urllib.parse.unquote(p.path), safe="/+()&,-._~:@"),
                                    p.query, ""))


def alive(url: str, timeout: int = 30) -> int:
    """HTTP status of the link itself (GET with a small range; some boards refuse HEAD)."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Range": "bytes=0-1023"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            r.read(1024)
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:  # noqa: BLE001
        return 0


# ---------------------------------------------------------------- state machine
def step(state: dict, source: dict, found: dict[str, dict] | None, now: str, check=alive) -> list[dict]:
    """Update one source's state with this run's findings. Returns the alerts that passed all three checks."""
    s = state.setdefault(source["id"], {"seeded": False, "seen": {}, "pending": {}})
    if found is None:                    # page not readable: keep everything as it was
        s["last_error"] = now
        return []
    s["last_ok"] = now
    if not s["seeded"]:
        for key in found:
            s["seen"][key] = now
        s["seeded"] = True
        s["pending"] = {}
        return []
    ready = []
    for key, it in found.items():
        if key in s["seen"]:
            continue
        p = s["pending"].get(key)
        if p is None:
            s["pending"][key] = {"url": it["url"], "title": it["title"], "first": now, "runs": 1, "tries": 0}
            continue
        p["runs"] += 1                                  # check 2: still on the official page on a later run
        p["url"], p["title"] = it["url"], it["title"]
        p["tries"] += 1
        code = check(p["url"])                          # check 3: the link itself answers
        if 200 <= code < 300:
            ready.append({"key": key, "source": source["id"], "url": p["url"], "title": p["title"], "first": p["first"]})
        elif p["tries"] >= MAX_LINK_TRIES:
            s["seen"][key] = now                        # give up quietly; never post a dead link
            s.setdefault("dropped", []).append({"key": key, "code": code, "at": now})
            s["dropped"] = s["dropped"][-50:]
            del s["pending"][key]
    for key in list(s["pending"]):                      # gone from the page before it was confirmed: drop it
        if key not in found:
            del s["pending"][key]
    if len(s["seen"]) > KEEP_SEEN:
        for key in sorted(s["seen"], key=s["seen"].get)[: len(s["seen"]) - KEEP_SEEN]:
            del s["seen"][key]
    return ready


def mark_posted(state: dict, alert: dict, now: str) -> None:
    s = state[alert["source"]]
    s["seen"][alert["key"]] = now
    s["pending"].pop(alert["key"], None)


# ---------------------------------------------------------------- message
def kit_for(title: str, source: dict, kits: list[dict]) -> dict | None:
    for k in kits:
        if source["state"] in k.get("states", [source["state"]]) and re.search(k["match"], title, re.I):
            return k
    return None


def message(alert: dict, source: dict, kits: list[dict], now_ist: datetime) -> str:
    e = html.escape
    lines = [f"🔔 <b>{e(source['name'])}</b> · new on the official site",
             "",
             e(alert["title"]),
             "",
             f'Official link: <a href="{e(alert["url"], quote=True)}">{e(urllib.parse.urlsplit(alert["url"]).hostname or "")}</a>']
    kit = kit_for(alert["title"], source, kits)
    if kit:
        sep = "&" if "?" in kit["url"] else "?"
        lines.append(f'Free study notes: <a href="{e(kit["url"] + sep + UTM, quote=True)}">{e(kit["label"])}</a>')
    lines += ["",
              f"<i>Seen twice on {e(source['full_name'])}'s own site, link checked {now_ist:%d %b, %I:%M %p} IST. "
              "Always read the official notice for dates and eligibility.</i>"]
    text = "\n".join(lines)
    return text if len(text) <= TELEGRAM_LIMIT else text[: TELEGRAM_LIMIT - 1] + "…"


def send(token: str, chat: str, text: str) -> bool:
    data = urllib.parse.urlencode({"chat_id": chat, "text": text, "parse_mode": "HTML",
                                   "link_preview_options": json.dumps({"is_disabled": True})}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=data)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return bool(json.loads(r.read()).get("ok"))
    except Exception:  # noqa: BLE001 - never print the URL, it holds the token
        return False


# ---------------------------------------------------------------- preview
def preview_html(messages: list[str]) -> str:
    """A phone-size page that shows the posts the way the channel would (for Akhil to look at before 'go')."""
    allowed = re.compile(r"</?(b|i)>|<a href=\"[^\"]*\">|</a>")
    def render(m):
        out, pos = [], 0
        for t in allowed.finditer(m):
            out.append(m[pos:t.start()].replace("\n", "<br>"))
            tag = t.group(0)
            out.append(tag.replace("<a ", '<a rel="noopener noreferrer" target="_blank" ') if tag.startswith("<a ") else tag)
            pos = t.end()
        out.append(m[pos:].replace("\n", "<br>"))
        return "".join(out)
    cards = "\n".join(f'<article class="msg">{render(m)}</article>' for m in messages) or \
        '<p class="empty">No new notices right now. The first run only records what is already on the boards\' sites.</p>'
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Kalpa job alerts · preview</title>
<style>
:root{{color-scheme:light dark;--bg:#e7ebf0;--card:#fff;--ink:#111;--muted:#5b6470;--link:#1a73b8}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0e1621;--card:#182533;--ink:#f1f3f5;--muted:#9aa7b4;--link:#6ab3f3}}}}
*{{box-sizing:border-box}}body{{margin:0;font:16px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans Telugu",sans-serif;background:var(--bg);color:var(--ink)}}
header{{position:sticky;top:0;padding:12px 16px;background:var(--card);border-bottom:1px solid rgba(127,127,127,.25)}}
header h1{{margin:0;font-size:17px}}header p{{margin:2px 0 0;color:var(--muted);font-size:13px}}
main{{max-width:480px;margin:0 auto;padding:12px}}.msg{{background:var(--card);border-radius:14px;padding:12px 14px;margin:0 0 10px;box-shadow:0 1px 1px rgba(0,0,0,.12);overflow-wrap:anywhere}}
.msg i{{color:var(--muted);font-size:13px}}a{{color:var(--link);min-height:44px}}.empty{{color:var(--muted);text-align:center;padding:24px}}
</style></head><body><header><h1>Kalpa TG/AP Job Alerts</h1><p>Preview only · not posted</p></header>
<main>{cards}</main></body></html>"""


# ---------------------------------------------------------------- run
def load(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def run(cfg: dict, state: dict, now: datetime, get=fetch, check=alive, render=fetch_rendered,
        samples: dict | None = None) -> tuple[list[tuple[dict, dict]], list[str]]:
    """One pass over every source. Returns ([(alert, source)], report lines). `samples` collects what was found
    on each page (for the --sample preview only; never posted)."""
    stamp = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    ready, report = [], []
    for src in cfg["sources"]:
        found: dict[str, dict] = {}
        ok = False
        for url in [src["page"], *src.get("also", [])]:
            code, body = (render if src.get("render") else get)(url)
            if 200 <= code < 300 and body:
                ok = True
                found.update(candidates(src, url, body))
            report.append(f"{src['name']}: {url} -> {code or 'no answer'}")
        if samples is not None and ok:
            samples[src["id"]] = list(found.items())
        alerts = step(state, src, found if ok else None, stamp, check=check)
        s = state[src["id"]]
        report.append(f"{src['name']}: {'read' if ok else 'NOT READ'}; {len(found)} official links; "
                      f"{len(s['pending'])} waiting for a second look; {len(alerts)} ready")
        ready += [(a, src) for a in alerts]
    return ready, report


# The existing public channel @Kalplabs: the Kalpa bot (TELEGRAM_BOT_TOKEN) is already its admin and posts there
# (00-hq/marketing/autopilot/README.md). A separate channel can still be used later with the secret TG_JOBS_CHANNEL_ID.
DEFAULT_CHANNEL = "@Kalplabs"
CHANNEL = re.compile(r"^(@[A-Za-z][A-Za-z0-9_]{4,31}|-100\d{6,15})$")


def channel_id(env) -> str:
    """Channel to post to: the TG_JOBS_CHANNEL_ID secret when set and well-formed, else the existing @Kalplabs."""
    c = str(env.get("TG_JOBS_CHANNEL_ID", "") or "").strip()
    return c if CHANNEL.match(c) else DEFAULT_CHANNEL


def is_go(env, here: Path) -> bool:
    """Akhil's go: the file LIVE (one word "go") committed next to this script, or the repo variable JOBS_LIVE=go.
    The file exists so the switch needs no GitHub settings page (his phone can't sign in there)."""
    if str(env.get("JOBS_LIVE", "") or "").strip().lower() == "go":
        return True
    f = here / "LIVE"
    try:
        return f.is_file() and f.read_text(encoding="utf-8").strip().lower() == "go"
    except OSError:
        return False


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--preview", default="")
    ap.add_argument("--state", default=str(HERE / "state.json"))
    ap.add_argument("--sample", type=int, default=0,
                    help="dry run only: also show N notices from each official page as they would look (for a preview)")
    a = ap.parse_args(argv)

    cfg = load(HERE / "sources.json", {})
    state_path = Path(a.state)
    state = load(state_path, {})
    now = datetime.now(timezone.utc)
    samples: dict = {}
    ready, report = run(cfg, state, now, samples=samples)
    print("\n".join(report))

    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat = channel_id(os.environ)
    live = bool(a.live and token and chat and is_go(os.environ, HERE))
    if a.live and not live:
        print("Dry run: posting needs TELEGRAM_BOT_TOKEN and Akhil's go (file 03-kits/job-alerts/LIVE, or JOBS_LIVE=go).")

    msgs, posted = [], 0
    for alert, src in ready[:MAX_POSTS_PER_RUN]:
        text = message(alert, src, cfg.get("kits", []), now.astimezone(IST))
        msgs.append(text)
        if live:
            if send(token, chat, text):
                mark_posted(state, alert, now.strftime("%Y-%m-%dT%H:%MZ"))
                posted += 1
            else:
                print(f"Send failed for one {src['name']} alert; it stays pending.")
        else:
            print("---- would post ----\n" + text)
    if len(ready) > MAX_POSTS_PER_RUN:
        print(f"{len(ready) - MAX_POSTS_PER_RUN} more wait for the next run.")
    if a.sample and not live:
        by_id = {x["id"]: x for x in cfg["sources"]}
        for sid, items in samples.items():
            src = by_id[sid]
            notices = [it for it in items if re.search(r"notif|recruit|press|key|result", it[1]["title"], re.I)]
            for key, it in (notices or items)[: a.sample]:
                text = message({"key": key, "source": sid, "url": it["url"], "title": it["title"], "first": ""},
                               src, cfg.get("kits", []), now.astimezone(IST))
                msgs.append(text)
                print("---- sample (not posted) ----\n" + json.dumps(text, ensure_ascii=False))
    if a.preview:
        Path(a.preview).write_text(preview_html(msgs), encoding="utf-8")
    if live or not state_path.exists():
        # live: save what was posted; first dry run: save the seed so the next run can confirm
        state_path.write_text(json.dumps(state, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Done: {posted} posted, {len(ready)} ready, live={bool(live)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
