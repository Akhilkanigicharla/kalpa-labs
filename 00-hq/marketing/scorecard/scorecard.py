#!/usr/bin/env python3
"""Daily marketing scorecard to Akhil's private Telegram chat (23 Dec 2026, Akhil: "Yes, start all 5", part 5:
"Daily scorecard on Telegram: visits, installs, checkouts and sales, so the agents do more of what works").

Runs on a GitHub runner (scorecard.yml), no Claude and no model at all. Every number comes from a read-only source:
  visits     Netlify's own request logs (observability API, the host's data: no tracking script on our pages, so the
             privacy page's "no tracking or analytics tools" stays true). Counts HTML pages fetched by real browsers in
             the last 24 h. Our own test robots (tap sweeps, Lighthouse: headless or emulated browsers, or one browser
             string with 50+ pages in a day) are left out, so the number is "about".
  installs   the public Chrome Web Store page of Tab Lifeboat ("N users").
  tl         Tab Lifeboat page views and store-button clicks per source, from our cookie-free counter (24 Dec 2026).
  members    Telegram getChatMemberCount for the Kalpa Labs channel and Telugu Deals.
  checkouts  Razorpay orders opened in the last 24 h (checkout_dropoff.mjs output), when a Razorpay key is in GitHub.
  sales      real sales in the last 24 h (sales_ledger.mjs output, the checkout's own records).
A number that can't be read says why; nothing is guessed. Yesterday's numbers come from 00-hq/status/scorecard.json.

Usage: python3 scorecard.py [--sales sales.json] [--dropoff dropoff.json] [--send] [--offline] [--now ISO]
Standard library only. Never prints a token, an email, a name, an IP or a payment ID.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

ROOT = pathlib.Path(__file__).resolve().parents[3]
HISTORY = ROOT / "00-hq" / "status" / "scorecard.json"
IST = timezone(timedelta(hours=5, minutes=30))
SITE_ID = "187b4397-f16b-4642-ab64-87d15bd43b47"  # kalpa-labs on Netlify (not secret: it is in deploy logs and URLs)
CWS_ID = "kkdmhgljkdoclnifiegbiaklgjmnbfcc"       # Tab Lifeboat on the Chrome Web Store
CHANNELS = {"Kalpa Labs channel": "-1005948662582", "Telugu Deals": "@Telugudeals2027"}
BROWSER_UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
NETLIFY = "https://api.netlify.com/api/v1/sites/{site}/observability/query/topk"


def http(method: str, url: str, body=None, headers=None, timeout=25):
    data = json.dumps(body).encode() if body is not None else None
    hdr = {"User-Agent": "kalpa-scorecard/1.0", **(headers or {})}
    if data is not None and "Content-Type" not in hdr:
        hdr["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data, method=method, headers=hdr)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode("utf-8", "replace")
    return raw


HTTP = http  # tests swap this


# ---------------------------------------------------------------- reads
def visits(env, now: datetime) -> dict:
    tok = env.get("NETLIFY_AUTH_TOKEN")
    if not tok:
        return {"ok": False, "why": "no Netlify token in GitHub"}
    to_ts = int(now.timestamp() * 1000)
    q = {"name": "user_agents", "page": 1, "per_page": 100,
         "filters": [{"field": "UserAgentCategory", "op": "=", "value": "browser"},
                     {"field": "ContentType", "op": "=", "value": "text/html"}]}
    url = NETLIFY.format(site=SITE_ID) + "?" + urllib.parse.urlencode({"from_ts": to_ts - 86_400_000, "to_ts": to_ts})
    body, why, items = {"data": [{"attributes": {"queries": [q]}}]}, [], None
    for ctype in ("application/json", "text/plain;charset=UTF-8"):  # 23-25 Dec: text/plain alone got HTTP 400 every night
        try:
            items = json.loads(HTTP("POST", url, body, {"Authorization": f"Bearer {tok}", "Content-Type": ctype}))["data"][0]["attributes"]["items"]
            break
        except urllib.error.HTTPError as e:
            msg = re.sub(r"\s+", " ", e.read().decode("utf-8", "replace"))[:160] if hasattr(e, "read") else ""
            why.append(f"HTTP {e.code} as {ctype.split(';')[0]}" + (f": {msg}" if msg else ""))
        except (urllib.error.URLError, KeyError, IndexError, ValueError, TimeoutError) as e:
            return {"ok": False, "why": f"Netlify didn't answer ({type(e).__name__})"}
    if items is None:
        return {"ok": False, "why": "Netlify answered " + "; ".join(why)}
    robots = [i for i in items if is_robot(i)]
    real = sum(i.get("count", 0) for i in items if i not in robots)
    return {"ok": True, "pages": real, "test_robots": sum(i.get("count", 0) for i in robots)}


ROBOT_UA = ("headless", "lighthouse", "moto g power", "playwright", "puppeteer")  # our tap sweeps and Lighthouse runs
ROBOT_MIN = 50  # 23 Dec 2026 logs: our test runs load 87-167 pages a day from one browser string; real people load 1-6


def is_robot(item: dict) -> bool:
    ua = str(item.get("key", "")).lower()
    return any(w in ua for w in ROBOT_UA) or int(item.get("count", 0)) >= ROBOT_MIN


def installs(now: datetime) -> dict:
    try:
        html = HTTP("GET", f"https://chromewebstore.google.com/detail/{CWS_ID}?hl=en&gl=US",
                    headers={"User-Agent": BROWSER_UA, "Accept-Language": "en-US,en;q=0.9"})
    except urllib.error.HTTPError as e:
        return {"ok": False, "why": f"store page answered HTTP {e.code}"}
    except (urllib.error.URLError, TimeoutError) as e:
        return {"ok": False, "why": f"store page didn't open ({type(e).__name__})"}
    m = users_in(html)
    if not m:
        hint = "a consent page" if "consent." in html else f"{len(html)} bytes without a user count"
        near = [html[max(0, i.start() - 80):i.end() + 20] for i in re.finditer(r"(?<![\w-])[Uu]sers?\b", html)][:6]
        if near and os.environ.get("SCORECARD_DEBUG"):
            print("store page near 'users':", [re.sub(r"\s+", " ", n) for n in near])
        return {"ok": False, "why": f"store page gave {hint}"}
    return {"ok": True, "users": int(re.sub(r"[,.]", "", m.group(1)))}


def users_in(html: str):
    """The "N users" count on a store page. The page splits it across tags or comments ("4<!-- -->users" read as
    "4users" on 23 Dec 2026), so tags are taken out first; thin and no-break spaces count as spaces."""
    flat = re.sub(r"<!--.*?-->|<[^>]+>", " ", html, flags=re.S).replace("&nbsp;", " ")
    return re.search(r"(?<![\w.,])(\d[\d,.]*)[\s\u00a0\u202f]*users?\b", flat, re.I)


TL_STATS = "https://kalpalabs.dpdns.org/tab-lifeboat/api/stats?days=1"


def tl_visits() -> dict:
    """Tab Lifeboat page views and Chrome Web Store button clicks from our own cookie-free counter (24 Dec 2026),
    with the sources that brought them (utm_source or the linking site)."""
    try:
        j = json.loads(HTTP("GET", TL_STATS, headers={"User-Agent": "kalpa-scorecard"}))
    except urllib.error.HTTPError as e:
        return {"ok": False, "why": f"counter answered HTTP {e.code}"}
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        return {"ok": False, "why": f"counter didn't answer ({type(e).__name__})"}
    day = (j.get("days") or [{}])[0]
    src = sorted(((k, v.get("view", 0), v.get("store", 0)) for k, v in (day.get("sources") or {}).items()), key=lambda r: -r[1])
    pages = day.get("pages") or {}  # 1 Jan 2027: Map Story and Chart Story pages share the counter; "store" = a Buy click there
    stories = {n: pages.get(n, {"view": 0, "store": 0}) for n in ("map-story", "chart-story")}
    return {"ok": True, "views": day.get("view", 0) - sum(v.get("view", 0) for v in stories.values()),
            "store": day.get("store", 0) - sum(v.get("store", 0) for v in stories.values()), "sources": [list(r) for r in src[:5]],
            "stories": stories}


def members(env) -> dict:
    tok = env.get("TELEGRAM_BOT_TOKEN")
    if not tok:
        return {"ok": False, "why": "no Telegram bot token"}
    out = {}
    for name, chat in CHANNELS.items():
        try:
            r = json.loads(HTTP("GET", f"https://api.telegram.org/bot{tok}/getChatMemberCount?" +
                                urllib.parse.urlencode({"chat_id": chat})))
            out[name] = r.get("result") if r.get("ok") else None
        except (urllib.error.URLError, ValueError, TimeoutError):
            out[name] = None
    return {"ok": any(v is not None for v in out.values()), "channels": out}


def posts(day: str) -> dict:
    """Our own posts for this IST day, from the marketing queue (00-hq/marketing/autopilot/queue): posted, expired, waiting."""
    q = ROOT / "00-hq" / "marketing" / "autopilot" / "queue" / f"{day.replace('-', '')[:4]}-{day[5:7]}-{day[8:10]}.json"
    try:
        items = json.loads(q.read_text()).get("items", [])
    except (OSError, ValueError):
        return {"ok": False, "why": "no queue file for the day"}
    n = {k: sum(1 for i in items if i.get("status") == k) for k in ("posted", "expired", "waiting", "skipped")}
    return {"ok": True, **n}


def checkouts(dropoff: dict | None) -> dict:
    if not dropoff:
        return {"ok": False, "why": "no Razorpay key in GitHub secrets"}
    if not dropoff.get("ok"):
        return {"ok": False, "why": "Razorpay didn't answer"}
    t = dropoff.get("total") or {}
    return {"ok": True, "opened": int(t.get("created", 0)) + int(t.get("attempted", 0)) + int(t.get("paid", 0)),
            "paid": int(t.get("paid", 0))}


def sales(doc: dict | None, now: datetime) -> dict:
    if not doc:
        return {"ok": False, "why": "sales list not read"}
    if not doc.get("ok"):
        return {"ok": False, "why": "sales list unreadable"}
    since = now - timedelta(days=1)
    n, money = 0, {}
    for s in doc.get("sales", []):
        try:
            at = datetime.fromisoformat(str(s.get("at")).replace("Z", "+00:00"))
        except ValueError:
            continue
        if at.tzinfo is None:
            at = at.replace(tzinfo=timezone.utc)
        if at < since or s.get("state") not in ("paid", "captured", None):
            continue
        n += 1
        if isinstance(s.get("amount"), int) and s.get("currency"):
            money[s["currency"]] = money.get(s["currency"], 0) + s["amount"]
    return {"ok": True, "count": n, "money": money}


# ---------------------------------------------------------------- text
def _num(cur, prev, key):
    if not cur.get("ok"):
        return f"not read ({cur.get('why')})"
    v = cur[key]
    p = (prev or {}).get(key) if (prev or {}).get("ok") else None
    return f"{v} ({'+' if v - p >= 0 else ''}{v - p} vs yesterday)" if isinstance(p, int) else f"{v}"


def fmt_money(m: dict) -> str:
    sym = {"INR": "₹", "USD": "$", "EUR": "€", "GBP": "£"}
    return ", ".join(f"{sym.get(c, c + ' ')}{v / 100:,.2f}" for c, v in sorted(m.items())) or "₹0"


def text(card: dict, prev: dict | None) -> str:
    prev = prev or {}
    lines = [f"📊 Kalpa scorecard, {card['day']} (last 24 h)"]
    v = card["visits"]
    lines.append("Site visits (pages opened by people, about): " + _num(v, prev.get("visits"), "pages"))
    lines.append("Tab Lifeboat users (Chrome Web Store): " + _num(card["installs"], prev.get("installs"), "users"))
    t = card.get("tl") or {"ok": False, "why": "not read"}
    if t.get("ok"):
        top = ", ".join(f"{n} {v}" for n, v, _ in t["sources"]) or "none yet"
        lines.append(f"Tab Lifeboat page visits: {t['views']}, store button clicks: {t['store']} (from: {top})")
        for name, v in (t.get("stories") or {}).items():
            lines.append(f"{name.replace('-', ' ').title()} page visits: {v.get('view', 0)}, Buy clicks: {v.get('store', 0)}")
    else:
        lines.append(f"Tab Lifeboat page visits: not read ({t.get('why')})")
    m = card["members"]
    if m.get("ok"):
        pm = ((prev.get("members") or {}).get("channels") or {})
        for name, cnt in m["channels"].items():
            p = pm.get(name)
            d = f" ({'+' if cnt - p >= 0 else ''}{cnt - p})" if isinstance(cnt, int) and isinstance(p, int) else ""
            lines.append(f"{name} members: {cnt if cnt is not None else 'not read'}{d}")
    else:
        lines.append(f"Telegram members: not read ({m.get('why')})")
    p = card.get("posts") or {"ok": False, "why": "not read"}
    lines.append(f"Posts out: {p['posted']} (expired without a tap {p['expired']}, waiting {p['waiting']}, skipped {p['skipped']})"
                 if p.get("ok") else f"Posts out: not read ({p.get('why')})")
    lines.append("Replies to our posts: not read (no reply source connected yet)")
    c = card["checkouts"]
    lines.append("Checkouts opened: " + (f"{c['opened']}" if c.get("ok") else f"not read ({c.get('why')})"))
    s = card["sales"]
    lines.append("Sales: " + (f"{s['count']} ({fmt_money(s['money'])})" if s.get("ok") else f"not read ({s.get('why')})"))
    return "\n".join(lines)


def send(msg: str, env) -> bool:
    tok, chat = env.get("TELEGRAM_BOT_TOKEN"), env.get("CEO_CHAT_ID")
    if not tok or not chat:
        return False
    r = json.loads(HTTP("POST", f"https://api.telegram.org/bot{tok}/sendMessage",
                        {"chat_id": chat, "text": msg, "disable_web_page_preview": True}))
    return bool(r.get("ok"))


def build(env, now: datetime, sales_doc=None, dropoff=None, offline=False) -> dict:
    day = now.astimezone(IST).strftime("%Y-%m-%d")
    if offline:
        skip = {"ok": False, "why": "offline run"}
        return {"day": day, "visits": skip, "installs": skip, "members": skip, "tl": skip,
                "checkouts": checkouts(dropoff), "sales": sales(sales_doc, now), "posts": posts(day)}
    return {"day": day, "posts": posts(day), "visits": visits(env, now), "installs": installs(now), "members": members(env), "tl": tl_visits(),
            "checkouts": checkouts(dropoff), "sales": sales(sales_doc, now)}


def main(argv=None, env=None) -> int:
    env = os.environ if env is None else env
    ap = argparse.ArgumentParser()
    ap.add_argument("--sales")
    ap.add_argument("--dropoff")
    ap.add_argument("--send", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--now")
    a = ap.parse_args(argv)
    now = datetime.fromisoformat(a.now) if a.now else datetime.now(timezone.utc)
    load = lambda p: json.loads(pathlib.Path(p).read_text()) if p and pathlib.Path(p).is_file() else None  # noqa: E731
    hist = load(HISTORY) or {"days": []}
    card = build(env, now, load(a.sales), load(a.dropoff), a.offline)
    prev = next((d for d in reversed(hist["days"]) if d["day"] < card["day"]), None)
    msg = text(card, prev)
    print(msg)
    if a.send:
        sent = send(msg, env)
        print("sent to Telegram" if sent else "not sent (no bot token or chat id)")
        hist["days"] = [d for d in hist["days"] if d["day"] != card["day"]] + [card]
        hist["days"] = hist["days"][-60:]
        HISTORY.write_text(json.dumps(hist, indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
