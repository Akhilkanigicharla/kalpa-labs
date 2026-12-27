"""The deal rule (24 Dec 2026, after Akhil's complaint about the channel). Python standard library only.

A deal may go out only if it is one real product a shopper can buy, checked the way a careful friend would:
  1. names one real product (not a store-wide sale, a coupon, a deals page or a card offer)
  2. links to that product's own page, and the link works (channel.py's live link check must say "ok")
  3. has today's price, checked at the store within the last hour
  4. shows why the price is good: our own recorded prices (3+ points in 90 days, today below the median)
     or a second store's price for the same product, checked within the hour and higher than ours
  5. has an end date that has not passed
  6. carries the ad label (post.DISCLOSURE, added by channel.build)
  7. is not the same product or the same store offer as a post from the last 7 days
If no deal passes, nothing is posted that day. This file only refuses; it never adds or rewrites a deal.
"""
from __future__ import annotations

import os
import re
from datetime import date, datetime, timedelta
from statistics import median
from urllib.parse import urlsplit

import post
import verdict

# On everywhere. Only the older unit tests switch it off (DEALS_RULE=off in their CI step); test_quality_gate.py tests it on.
ENFORCE = os.environ.get("DEALS_RULE", "on") != "off"
FRESH = timedelta(hours=1)
REPEAT = timedelta(days=7)
HISTORY_DAYS, MIN_POINTS = 90, 3
# a page that lists many items: search results, collections, sale and deal pages, category pages
LISTING = re.compile(r"/(deals?|s|search|collections?|offers?|sale|gp/goldbox|b|c-[a-z0-9]+)(/|$)|[?&](q|k|text|searchcategory)=", re.IGNORECASE)
VAGUE = re.compile(r"\bup\s*to\b|\bupto\b|\d+\s*%\s*off\b|\bsale\b|\bdeals?\b|\boffers?\b|\bextra\s+₹?\d+\s*off\b|\bflat\s+\d+", re.IGNORECASE)


def _price(v) -> int | None:
    try:
        return int(str(v).replace(",", "").lstrip("₹").strip())
    except ValueError:
        return None


def _checked(at, now: datetime) -> bool:
    try:
        t = post.parse_ist(str(at))
    except post.GateError:
        return False
    return t <= now and now - t <= FRESH


def _good_price(d: dict, price: int, now: datetime) -> str:
    """'' if the price is shown to be good, else why not."""
    cmp = d.get("compare") or {}
    if isinstance(cmp, dict) and cmp.get("store") and _price(cmp.get("price")):
        if str(cmp["store"]).strip().lower() == str(d.get("store", "")).strip().lower():
            return "the second price must come from a different store"
        if not _checked(cmp.get("as_of"), now):
            return "the second store's price was not checked within the hour"
        if _price(cmp["price"]) <= price:
            return "the second store is not dearer, so this is not a better price"
        return ""
    cutoff = now.date() - timedelta(days=HISTORY_DAYS)
    pts = [_price(h.get("price")) for h in d.get("history") or [] if isinstance(h, dict)
           and str(h.get("date", "")) >= cutoff.isoformat() and _price(h.get("price"))]
    if len(pts) < MIN_POINTS:
        return f"no proof it is a good price: needs {MIN_POINTS}+ recorded prices from the last {HISTORY_DAYS} days or a second store's price"
    if price >= median(pts):
        return "today's price is not below its usual recorded price"
    return ""


def problems(d: dict, now: datetime) -> list[str]:
    """Every reason this deal may not go out. Empty list = it passes the rule."""
    out = []
    kind = d.get("kind")
    if kind == "offer":
        name = " ".join(str(d.get(k, "")) for k in ("title_te", "title_en")).strip()
        page = str(d.get("product_page") or d.get("link") or "")
        if not name:
            out.append("offer missing title")
        if not page.startswith("https://"):
            out.append("offer missing https link")
        if d.get("valid_until"):
            try:
                if date.fromisoformat(str(d.get("valid_until"))) < now.date():
                    out.append("the deal has ended")
            except ValueError:
                out.append("bad end date (valid_until)")
        return out
    if kind != "product":
        return ["not one product: credit cards and unknown deal kinds are held"]
    name = " ".join(str(d.get(k, "")) for k in ("title_te", "title_en")).strip()
    if not name or VAGUE.search(name):
        out.append("the title must name one product, not a sale or a discount")
    page = str(d.get("product_page") or d.get("link") or "")
    parts = urlsplit(page)
    if not parts.netloc or LISTING.search(parts.path + ("?" + parts.query if parts.query else "")):
        out.append("the link must open the product's own page, not a list, search or sale page")
    price = _price(d.get("price", ""))
    if not price:
        out.append("no price")
    elif not _checked(d.get("price_as_of"), now):
        out.append("the price was not checked at the store within the last hour")
    else:
        why = _good_price(d, price, now)
        if why:
            out.append(why)
    try:
        if date.fromisoformat(str(d.get("valid_until", ""))) < now.date():
            out.append("the deal has ended")
    except ValueError:
        out.append("no end date (valid_until)")
    return out


def require(d: dict, now: datetime) -> tuple[str, str]:
    """channel.build's first step: (id, kind) if the deal passes, else post.GateError with every reason."""
    why = problems(d, now) if ENFORCE else []
    if why:
        raise post.GateError(f"{d.get('id')}: held by the deal rule: " + "; ".join(why))
    return d["id"], d["kind"]


def _page(url: str) -> str:
    p = urlsplit(str(url or ""))
    return (p.netloc.lower().removeprefix("www.") + p.path.rstrip("/")).lower()


def repeat(d: dict, state: dict, now: datetime) -> bool:
    """True if the same product or the same store offer went out in the last 7 days (another code or link does not count
    as new: the Tata CLiQ Adidas and boAt offers came back with different codes)."""
    if not ENFORCE:
        return False
    store = str(d.get("store", "")).strip().lower()
    title = re.sub(r"\W+", " ", str(d.get("title_te") or d.get("title_en") or "")).strip().lower()
    page = _page(d.get("product_page") or d.get("link"))
    for p in state.get("posted", []):
        try:
            if now - datetime.fromisoformat(p["at"]) >= REPEAT:
                continue
        except (KeyError, ValueError):
            continue
        same_title = title and store and str(p.get("store", "")).strip().lower() == store and \
            re.sub(r"\W+", " ", str(p.get("title", ""))).strip().lower() == title
        same_offer = d.get("offer_id") is not None and str(p.get("offer_id")) == str(d.get("offer_id"))
        if same_title or same_offer or (page and _page(p.get("page") or p.get("url")) == page):
            return True
    return False


def verdict_lines(d: dict, today: date) -> list[str]:
    """The verdict block of a product post: verdict.py's own lines, plus the second store's price and the end date,
    so the shopper sees why the price is good and until when (the rule's points 4 and 5)."""
    if not ENFORCE:
        return verdict.lines(d, today)
    cmp = d.get("compare") or {}
    try:
        out = verdict.lines(d, today)
    except post.GateError:
        if not cmp:
            raise
        out = [verdict.HEAD]
    if cmp:
        out.append(f"{cmp['store']}లో అదే వస్తువు ₹{_price(cmp['price']):,} / Same item at {cmp['store']}: ₹{_price(cmp['price']):,}")
    end = date.fromisoformat(str(d["valid_until"]))
    out.append(f"డీల్ చివరి తేదీ / Deal ends: {end:%d %b %Y} (స్టోర్ ప్రకారం / as per the store)")
    return out
