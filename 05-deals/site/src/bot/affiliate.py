"""Affiliate-link agent for the Telugu Deals channel (Akhil, 12 Dec 2026: "automate that too, assign an agent").

Turns a deal's `product_page` (a plain Flipkart/Amazon/Myntra… product URL) into an affiliate link by code, so nobody
makes links by hand. Provider: Cuelinks Publisher API v3, `POST /pub_api/v3/links/convert`
(https://developers.cuelinks.com/docs/reference/links/convert, read 12 Dec 2026): header `Authorization: Token <key>`,
body {url, channel_id?, shorten?, subid?}, response data.tracking_url / data.short_url / data.affiliated.
Why Cuelinks: EarnKaro publishes no developer API (its link tools need a signed-in account), and Flipkart's own
affiliate sign-ups are paused (cuelinks.com blog 26 May 2026; haulpack.com 5 Sep 2026), see 05-deals/docs/affiliate-links.md.

Secrets (Akhil adds them himself in GitHub > Settings > Secrets and variables > Actions; never in chat or files):
  CUELINKS_API_KEY      key with the write:links scope (cuelinks.com/api-key)
  CUELINKS_CHANNEL_ID   optional number of the Telegram channel registered in Cuelinks

No key = no change: deals keep whatever link the team typed (EarnKaro links made in the app still work).
A link is used only if Cuelinks says it earns (`affiliated: true`) AND following its redirects lands on the same
product (same store, same item id). The key is never printed, logged or written to a file.
"""
import json
import re
import urllib.error
import urllib.parse
import urllib.request

API = "https://developers.cuelinks.com/pub_api/v3/links/convert"
USER_AGENT = "KalpaDealsLinkCheck/1.0 (affiliate link check before posting)"
MAX_HOPS = 8


class LinkError(Exception):
    """A link could not be made or checked. The message never contains the API key."""


def needs_link(d: dict) -> bool:
    link = str(d.get("link", "")).strip()
    return bool(d.get("product_page")) and not link.startswith("https://")


def _http_post(url: str, body: dict, headers: dict, timeout: float = 15) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:  # 401 bad key, 403 missing write:links scope, 422 no channel
        raise LinkError(f"Cuelinks refused the request (HTTP {e.code})") from None
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        raise LinkError(f"Cuelinks not reachable ({type(e).__name__})") from None


def convert(product_page: str, env: dict, post=_http_post) -> str:
    key = (env.get("CUELINKS_API_KEY") or "").strip()
    if not key:
        raise LinkError("no CUELINKS_API_KEY secret")
    if not product_page.startswith("https://"):
        raise LinkError("product_page must be a full https:// address")
    body = {"url": product_page, "shorten": True, "subid": "kalpa-telugu-deals"}
    chan = (env.get("CUELINKS_CHANNEL_ID") or "").strip()
    if chan:
        if not chan.isdigit():
            raise LinkError("CUELINKS_CHANNEL_ID must be a number")
        body["channel_id"] = int(chan)
    data = (post(API, body, {"Authorization": f"Token {key}", "Content-Type": "application/json",
                             "User-Agent": USER_AGENT}) or {}).get("data") or {}
    if data.get("affiliated") is not True:
        raise LinkError("Cuelinks says this link would not earn (campaign inactive or account needs approval)")
    link = str(data.get("short_url") or data.get("tracking_url") or "")
    if not link.startswith("https://"):
        raise LinkError("Cuelinks returned no https link")
    return link


def _item_key(url: str):
    """Store + product id, so two different URLs of the same product match."""
    p = urllib.parse.urlsplit(url)
    host = (p.hostname or "").lower()
    store = next((s for s in ("flipkart.com", "amazon.in", "myntra.com", "ajio.com") if host == s or host.endswith("." + s)), host)
    q = dict(urllib.parse.parse_qsl(p.query))
    m = (re.search(r"/p/(itm[0-9a-z]+)", p.path) or re.search(r"/(?:dp|gp/product)/([A-Z0-9]{10})", p.path)
         or re.search(r"/(\d{5,})/buy", p.path))
    return store, (q.get("pid") or (m.group(1) if m else p.path.rstrip("/")))


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def _next_hop(url: str, timeout: float = 10) -> str | None:
    """One request without following redirects; returns the Location, or None when we arrived."""
    opener = urllib.request.build_opener(_NoRedirect)
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers={"User-Agent": USER_AGENT})
        try:
            with opener.open(req, timeout=timeout):
                return None
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308) and e.headers.get("Location"):
                return urllib.parse.urljoin(url, e.headers["Location"])
            if method == "HEAD" and e.code in (403, 405, 429):
                continue
            if e.code in (403, 429, 503):  # the store blocks bots on the final page: we still saw where it points
                return None
            raise LinkError(f"link answered HTTP {e.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise LinkError("link not reachable") from None
    return None


def lands_on(link: str, product_page: str, hop=_next_hop) -> bool:
    """Follow the affiliate link's redirects (at most MAX_HOPS) and compare store + item id with the product page."""
    want, url = _item_key(product_page), link
    for _ in range(MAX_HOPS):
        if _item_key(url) == want:
            return True
        nxt = hop(url)
        if not nxt:
            return False
        url = nxt
    return _item_key(url) == want


def fill_links(deals: list, env: dict, out=print, post=_http_post, hop=_next_hop) -> list:
    """For each deal that has a product_page but no https link: make one, check it, put it in. Returns the deals that
    can post; a deal whose link could not be made or checked is left out with a WARNING (the rest still post)."""
    if not (env.get("CUELINKS_API_KEY") or "").strip():
        if any(needs_link(d) for d in deals):
            out("NOTE no CUELINKS_API_KEY secret: deals without a typed affiliate link are skipped")
        return [d for d in deals if not needs_link(d)]
    keep = []
    for d in deals:
        if not needs_link(d):
            keep.append(d)
            continue
        try:
            link = convert(str(d["product_page"]), env, post)
            if not lands_on(link, str(d["product_page"]), hop):
                raise LinkError("the affiliate link does not open the same product")
        except LinkError as e:
            out(f"WARNING {d.get('id')}: no affiliate link ({e}); deal skipped")
            continue
        d = dict(d, link=link, link_made_by="cuelinks-api")
        out(f"{d['id']}: affiliate link made and checked")
        keep.append(d)
    return keep
