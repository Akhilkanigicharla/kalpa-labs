"""Read today's live offers for our approved stores from the Cuelinks Offers API (b5, 13 Dec 2026).

API (developers.cuelinks.com/docs/reference/offers, read 13 Dec 2026): GET /pub_api/v3/offers, scope read:offers,
header `Authorization: Token <key>`; filters campaign_id, offer_type (deal|coupon), valid_on (YYYY-MM-DD), page,
per_page (max 500). Each offer carries title, description, tracking_url (already an affiliate link for our channel),
original_price, discount_price, percent_off, start_date, end_date, campaign_id, campaign_name, categories.
Offers are the network's own deal feed for publishers, so nothing is scraped from any store.
Read-only. Never prints the key. Python standard library only.

  python3 offers.py --probe     # counts and 3 sample offers per store (used by CI to check the key and the feed)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date

import campaigns

MAX_PAGES = 4
PER_PAGE = 200


class FeedError(Exception):
    """The feed could not be read. The message never contains the key."""


def fetch(campaign_id: int, key: str, day: date, get=campaigns.get, offer_type: str = "deal",
          channel_id: str = "342231") -> list[dict]:
    """All live offers of one campaign valid on `day` (offer_type 'deal' or 'coupon'). channel_id puts our Telegram
    channel into each tracking_url (without it the feed used another channel of the account, 13 Dec 2026 preview)."""
    rows: list[dict] = []
    for page in range(1, MAX_PAGES + 1):
        code, res = get("/offers", key, {"campaign_id": campaign_id, "offer_type": offer_type, "valid_on": day.isoformat(),
                                         "channel_id": channel_id, "per_page": PER_PAGE, "page": page})
        if code == 403:
            raise FeedError("HTTP 403: the key lacks the read:offers scope (make a new key with it)")
        if code == 401:
            raise FeedError("HTTP 401: the key was not accepted")
        if code != 200 or not isinstance(res, dict):
            raise FeedError(f"offers feed answered HTTP {code}")
        data = res.get("data") or []
        rows += [o for o in data if isinstance(o, dict)]
        meta = res.get("meta") or {}
        if not data or not meta.get("next_page"):
            break
    return rows


def access(campaign_id: int, key: str, get=campaigns.get) -> str:
    """This account's access status for a campaign ('approved', 'not_applied', ... or 'unknown')."""
    code, res = get(f"/campaigns/{campaign_id}", key)
    if code != 200 or not isinstance(res, dict):
        return "unknown"
    c = res.get("data") if isinstance(res.get("data"), dict) else res
    return str(c.get("access_status") or "unknown")


def probe(stores: dict, key: str, day: date, out=print, get=campaigns.get) -> int:
    bad = 0
    stores = {n: s for n, s in stores.items() if "campaign_id" in s}  # Amazon goes direct (picker.amazon_direct), not Cuelinks
    for name, s in stores.items():
        cid = int(s["campaign_id"])
        out(f"\n{name} (campaign {cid}): access {access(cid, key, get)}")
        try:
            rows = fetch(cid, key, day, get)
        except FeedError as e:
            out(f"  offers: {e}")
            bad += 1
            continue
        priced = [o for o in rows if o.get("discount_price")]
        out(f"  live deal offers today: {len(rows)}, with a price: {len(priced)}")
        try:
            out(f"  live coupons today: {len(fetch(cid, key, day, get, 'coupon'))}")
        except FeedError as e:
            out(f"  coupons: {e}")
        for o in rows[:12]:
            u = campaigns.urllib.parse.urlsplit(str(o.get("tracking_url", "")))
            out(f"  * [{o.get('id')}] {str(o.get('title', ''))[:90]} | {campaigns.text(o.get('description'))[:120]} | "
                f"pct {o.get('percent_off')} | {o.get('start_date')}..{o.get('end_date')} | cats "
                f"{[c.get('name') for c in o.get('categories') or []]} | {u.hostname}{u.path[:60]}")
        for o in priced[:3]:
            out(f"  - {str(o.get('title', ''))[:70]} | ₹{o.get('discount_price')} (was {o.get('original_price')}, "
                f"{o.get('percent_off')}% off) | ends {o.get('end_date')} | link host "
                f"{campaigns.urllib.parse.urlsplit(str(o.get('tracking_url', ''))).hostname}")
    return 1 if bad == len(stores) else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--config", default=os.path.join(os.path.dirname(__file__), "picker.json"))
    a = ap.parse_args(argv)
    key = (os.environ.get("CUELINKS_API_KEY") or "").strip()
    if not key:
        print("CUELINKS_API_KEY secret: MISSING (offers feed not read)")
        return 0
    with open(a.config, encoding="utf-8") as f:
        stores = json.load(f)["stores"]
    return probe(stores, key, date.today()) if a.probe else 0


if __name__ == "__main__":
    sys.exit(main())
