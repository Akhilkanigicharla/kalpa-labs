"""Amazon straight through Akhil's own Amazon.in Associates account (b5, 23 Dec 2026). Python standard library only.

Why: Amazon has been "pending" on Cuelinks since 13 Dec 2026 and picker.py skips it (Amazon links may not be
shortened), so no Amazon link was ever posted and the Associates account (3 qualified sales within 180 days of
17 Dec 2026) earned nothing. Akhil, 23 Dec 2026: "Yes, use my tag".

What: one Amazon post a day, ranked first: one of Amazon's own deal pages listed in picker.json "amazon_pages",
tagged with the Associates tracking ID by affiliate.tag_amazon, never shortened, redirected or UTM-tagged
(channel.add_utm leaves Amazon alone), with the Operating Agreement s.10 statement added by channel.build.
Nothing is read from Amazon (no scraping): no price, percent or end date is stated, and the post says so.
Titles are our own plain words; numbers, prices, urgency and 'free' are refused. A page repeats at most every
"amazon_repost_after_days" days (channel._eligible). DEALS_AUTO=off stops it like the Cuelinks offers.
"""
from __future__ import annotations

import re
import urllib.parse
from datetime import date

import affiliate
import picker

KIND_SOURCE = "amazon-direct"
PATH = re.compile(r"/[A-Za-z0-9/_-]{0,80}")
NOTE = ("ధరలు, స్టాక్ అమెజాన్ పేజీలో చూడండి; మేము ఒక్కో వస్తువు ధర చెక్ చేయలేదు. / "
        "Prices and stock are on Amazon's page; we did not check item prices.")


def page_problem(page: dict) -> str:
    """Why an amazon_pages entry must not be used, or ''."""
    u = urllib.parse.urlsplit(str(page.get("url") or "").strip())
    if u.scheme != "https" or u.hostname != "www.amazon.in" or u.query or u.fragment or u.port \
            or not PATH.fullmatch(u.path or "/"):
        return "url must be a plain https://www.amazon.in/<path> address (no query, no other host)"
    if not re.fullmatch(r"[a-z0-9-]{2,40}", str(page.get("id") or "")):
        return "id must be short lowercase letters, digits or -"
    en, te = str(page.get("title_en") or "").strip(), str(page.get("title_te") or "").strip()
    if not en or re.search(r"\d", en) or picker.has_price(en) or picker.URGENCY.search(en) or picker.FREE.search(en):
        return "title_en must be plain words with no numbers, price, urgency or 'free'"
    why = picker.title_ok(te, en)
    return f"title_te refused ({why})" if why else ""


def pick(day: date, env: dict, out=print, cfg: dict | None = None) -> list[dict]:
    """Today's Amazon post as a channel deal of kind 'offer', or [] (never raises)."""
    cfg = cfg if cfg is not None else picker.load_config()
    store = next((s for s in cfg.get("stores", {}).values() if s.get("direct") == "amazon-associates"), None)
    if not store or (env.get("DEALS_AUTO") or "").strip().lower() == "off":
        return []
    good = []
    for p in (p for p in cfg.get("amazon_pages") or [] if isinstance(p, dict)):
        why = page_problem(p)
        if why:
            out(f"AMAZON page {p.get('id')}: skipped ({why})")
        else:
            good.append(p)
    if not good:
        out("AMAZON: no usable amazon_pages in picker.json")
        return []
    page = good[day.toordinal() % len(good)]
    try:
        link = affiliate.tag_amazon(str(page["url"]).strip(), env)
    except affiliate.LinkError as e:
        out(f"AMAZON: skipped ({e})")
        return []
    return [{"id": f"amz-{page['id']}-{day:%Y%m%d}", "kind": "offer", "auto": True, "date": day.isoformat(),
             "store": store.get("store", "Amazon"), "title_te": str(page["title_te"]).strip(),
             "title_en": str(page["title_en"]).strip(), "writer": "picker.json", "link": link, "source": KIND_SOURCE,
             "category": "other", "priority": int(cfg.get("amazon_priority", 1)),
             "repost_after_days": int(cfg.get("amazon_repost_after_days", 3))}]


def post_lines(d: dict, gate_error=ValueError) -> list[str]:
    """The lines of an Amazon page post. Raises gate_error unless the link is www.amazon.in with exactly one tag."""
    u = urllib.parse.urlsplit(str(d.get("link", "")))
    tags = [v for k, v in urllib.parse.parse_qsl(u.query) if k == "tag"]
    if u.hostname != "www.amazon.in" or len(tags) != 1:
        raise gate_error(f"{d['id']}: an Amazon page post needs a www.amazon.in link with exactly one Associates tag")
    why = page_problem({"id": "ok", "url": urllib.parse.urlunsplit((u.scheme, u.netloc, u.path, "", "")),
                        "title_en": d.get("title_en"), "title_te": d.get("title_te")})
    if why:
        raise gate_error(f"{d['id']}: {why}")
    return [f"నేటి ఆఫర్ (Amazon): {str(d['title_te']).strip()}", f"Amazon page: {str(d['title_en']).strip()}", NOTE]
