"""Read-only check of the Telugu Deals Cuelinks account (13 Dec 2026): for each store we may post, show the campaign's
access status for this account, payout, social-media rule and Telegram notes. Uses the API v3 read endpoints
(developers.cuelinks.com/docs/reference/campaigns, .../campaigns/show, .../channels). Applies for nothing.
Never prints the key."""
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://developers.cuelinks.com/pub_api/v3"
STORES = ["Flipkart", "Amazon", "Tata CLiQ", "boAt", "Myntra", "Ajio", "Nykaa"]
INDIA = 252


def get(path: str, key: str, params: dict | None = None):
    url = f"{BASE}{path}" + (("?" + urllib.parse.urlencode(params, doseq=True)) if params else "")
    req = urllib.request.Request(url, headers={"Authorization": f"Token {key}", "Accept": "application/json",
                                               "User-Agent": "KalpaDealsCampaignCheck/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, None
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        return 0, type(e).__name__


def text(html) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", str(html or ""))).strip()


def main() -> int:
    key = (os.environ.get("CUELINKS_API_KEY") or "").strip()
    if not key:
        print("CUELINKS_API_KEY secret: MISSING")
        return 1
    code, ch = get("/channels", key)
    if code == 200:
        for c in (ch or {}).get("data", []):
            print(f"Channel {c.get('id')}: {c.get('name')} | {c.get('category')} | {c.get('status')} | {c.get('source_url')}")
    else:
        print(f"Channels: HTTP {code} (key may lack read:channels)")
    for store in STORES:
        code, res = get("/campaigns", key, {"q": store, "per_page": 10})
        if code != 200:
            print(f"\n{store}: campaign search HTTP {code}" + (" (key lacks read:campaigns)" if code == 403 else ""))
            continue
        rows = [c for c in (res or {}).get("data", []) if any(x.get("id") == INDIA for x in c.get("countries") or [])
                or not c.get("countries")]
        if not rows:
            print(f"\n{store}: no India campaign found in search (may be paused or not listed)")
            continue
        for c in rows[:3]:
            print(f"\n{store} -> campaign {c.get('id')} '{c.get('name')}' ({c.get('domain')})")
            print(f"  access_status: {c.get('access_status')} | payout: {c.get('payout')} {c.get('payout_type') or ''} | "
                  f"social media allowed: {c.get('social_media_publishers_allowed')} | deeplink: {c.get('deeplink_allowed')} | "
                  f"cookie: {c.get('cookie_duration')}")
            dcode, d = get(f"/campaigns/{c.get('id')}", key)
            if dcode != 200:
                print(f"  detail: HTTP {dcode}" + (" (404 = not found, paused or deleted)" if dcode == 404 else ""))
                continue
            d = (d or {}).get("data", d) or {}
            media = d.get("media") or {}
            print(f"  media allowed: {media.get('allowed')} | disallowed: {media.get('disallowed')}")
            cats = [f"{p.get('name')} {p.get('payout')}" for p in (d.get('payout_categories') or []) if not p.get('is_header')][:6]
            if cats:
                print(f"  payout by category: {'; '.join(cats)}")
            info = text(d.get("important_info_html"))
            for m in re.finditer(r"[^.]*(telegram|social|paused|not allowed|forbidden)[^.]*\.", info, re.I):
                print(f"  note: {m.group(0).strip()[:220]}")
    return 0




PROMOTION = ("Telugu Deals is a Telugu-language Telegram channel (https://t.me/Telugudeals2027). We post a few checked "
             "product deals a day with an affiliate disclosure in every post. Organic posts only: no paid ads, no "
             "brand bidding, no cashback or coupon sharing.")


def request_access(campaign_id: int, key: str, channel_id: int = 342231) -> str:
    """Akhil's yes on 13 Dec 2026 ("Yes" to asking for Flipkart and Amazon India access). Run by hand only."""
    req = urllib.request.Request(f"{BASE}/campaigns/{campaign_id}/request_access", method="POST",
                                 data=json.dumps({"promotion_details": PROMOTION, "channel_id": channel_id}).encode(),
                                 headers={"Authorization": f"Token {key}", "Content-Type": "application/json",
                                          "User-Agent": "KalpaDealsCampaignCheck/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            d = (json.loads(r.read().decode()) or {}).get("data") or {}
            return f"campaign {campaign_id}: HTTP {r.status}, request status {d.get('status')}"
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read().decode())
            why = body.get("error") or body.get("message") or body.get("errors")
        except Exception:
            why = ""
        return f"campaign {campaign_id}: HTTP {e.code} {str(why)[:200]}"
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return f"campaign {campaign_id}: not reachable ({type(e).__name__})"


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--request-access":
        k = (os.environ.get("CUELINKS_API_KEY") or "").strip()
        if not k:
            print("CUELINKS_API_KEY secret: MISSING")
            sys.exit(1)
        for cid in sys.argv[2:]:
            print(request_access(int(cid), k))
        sys.exit(0)
    sys.exit(main())
