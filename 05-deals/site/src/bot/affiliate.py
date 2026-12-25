"""Affiliate-link agent for the Telugu Deals channel (Akhil, 12 Dec 2026: "automate that too, assign an agent").

Turns a deal's `product_page` (a plain Flipkart/Amazon/Myntra… product URL) into an affiliate link by code, so nobody
makes links by hand. Provider: Cuelinks Publisher API v3, `POST /pub_api/v3/links/convert`
(https://developers.cuelinks.com/docs/reference/links/convert, read 12 Dec 2026): header `Authorization: Token <key>`,
body {url, channel_id?, shorten?, subid?}, response data.tracking_url / data.short_url / data.affiliated.
Why Cuelinks: EarnKaro publishes no developer API (its link tools need a signed-in account), and Flipkart's own
affiliate sign-ups are paused (cuelinks.com blog 26 May 2026; haulpack.com 5 Sep 2026), see 05-deals/docs/affiliate-links.md.

Secrets (Akhil adds them himself in GitHub > Settings > Secrets and variables > Actions; never in chat or files):
  CUELINKS_API_KEY      key with the write:links scope (cuelinks.com/api-key)
  CUELINKS_CHANNEL_ID   optional; defaults to 342231, the "Telugu Deals" Telegram channel (t.me/Telugudeals2027),
                        shown Verified in Akhil's Cuelinks My Channels on 13 Dec 2026 (not a secret)

No key = no change: deals keep whatever link the team typed (EarnKaro links made in the app still work).
A link is used only if Cuelinks says it earns (`affiliated: true`) AND following its redirects lands on the same
product (same store, same item id). The key is never printed, logged or written to a file.
"""
import ipaddress
import json
import re
import socket
import urllib.error
import urllib.parse
import urllib.request

API = "https://developers.cuelinks.com/pub_api/v3/links/convert"
USER_AGENT = "KalpaDealsLinkCheck/1.0 (affiliate link check before posting)"

# Which stores the Cuelinks agent may make links for, read from each store's Cuelinks campaign page on 13 Dec 2026
# (cuelinks.com/campaigns/<store>-affiliate-program, fields "Social media" and Allowed/Disallowed Media).
# telegram=False: Cuelinks forbids Telegram/social promotion for that store, so the agent never makes its link;
#   the team may still post it with an EarnKaro app link (EarnKaro's own 2026 store pages allow Telegram).
# shorten=False: the store forbids cloaked or masked links (Amazon: "You will not cloak, hide..."), so we post the
#   full tracking link, not a short one.
# A store not listed here is refused until its terms are checked. See 05-deals/docs/affiliate-links.md.
STORES = {
    "flipkart.com":       {"name": "Flipkart",  "telegram": True,  "shorten": True},
    "amazon.in":          {"name": "Amazon",    "telegram": True,  "shorten": False},
    "tatacliq.com":       {"name": "Tata CLiQ", "telegram": True,  "shorten": True},
    "boat-lifestyle.com": {"name": "boAt",      "telegram": True,  "shorten": True},
    "myntra.com":         {"name": "Myntra",    "telegram": False, "shorten": True},
    "ajio.com":           {"name": "Ajio",      "telegram": False, "shorten": True},  # also "API traffic" not allowed
    "nykaa.com":          {"name": "Nykaa",     "telegram": False, "shorten": True},
}


def store_of(url: str) -> str:
    """The STORES key for a URL, or "" if the store is not one we checked."""
    host = (urllib.parse.urlsplit(url).hostname or "").lower().rstrip(".")
    return next((s for s in STORES if host == s or host.endswith("." + s)), "")
MAX_HOPS = 8
TELEGRAM_CHANNEL_ID = "342231"  # Cuelinks channel id of Telugu Deals (Telegram, Verified 13 Dec 2026)


class LinkError(Exception):
    """A link could not be made or checked. The message never contains the API key."""


def needs_link(d: dict) -> bool:
    link = str(d.get("link", "")).strip()
    return bool(d.get("product_page")) and not link.startswith("https://")


# Amazon Associates India (17 Dec 2026): Akhil's own account, store/tracking ID "kalpalabs21-21" (corrected by Akhil 22 Dec 2026;
# the earlier "kalpalabs" + "-21" form was wrong and earned nothing) (not a secret; it is
# visible in every Amazon link). Amazon.in links are made here, with no network call, in Amazon's own tagged format
# (www.amazon.in/dp/<ASIN>/?tag=<id>), never shortened or redirected (Operating Agreement s.3 "Special Links", s.7
# "Redirecting Link"; linking requirements in 05-deals/docs/affiliate-links.md). Override: env AMAZON_ASSOCIATE_TAG.
AMAZON_TAG = "kalpalabs21-21"
AMAZON_TAG_RE = re.compile(r"[a-z0-9][a-z0-9-]{1,40}-21")
ASIN_RE = re.compile(r"/(?:dp|gp/product|gp/aw/d)/([A-Z0-9]{10})(?:[/?]|$)")
# Amazon Operating Agreement s.10 (affiliate-program.amazon.in/gp/associates/agreement, read 17 Dec 2026): this exact
# statement, clearly and prominently. Every post with an Amazon link carries it, next to the link.
AMAZON_DISCLOSURE = ("As an Amazon Associate I earn from qualifying purchases. / "
                     "అమెజాన్ అసోసియేట్‌గా అర్హత ఉన్న కొనుగోళ్లపై మాకు కమీషన్ వస్తుంది.")


def amazon_tag(env: dict) -> str:
    tag = (env.get("AMAZON_ASSOCIATE_TAG") or "").strip() or AMAZON_TAG
    if not AMAZON_TAG_RE.fullmatch(tag):
        raise LinkError("AMAZON_ASSOCIATE_TAG must look like name-21 (Amazon.in tracking ID)")
    return tag


def amazon_link(product_page: str, env: dict) -> str:
    """https://www.amazon.in/dp/<ASIN>/?tag=<tracking id> for an amazon.in product page, or LinkError."""
    u = urllib.parse.urlsplit(str(product_page).strip())
    host = (u.hostname or "").lower()
    if u.scheme != "https" or not (host == "amazon.in" or host.endswith(".amazon.in")):
        raise LinkError("not an https amazon.in product page")
    m = ASIN_RE.search(u.path + ("/" if not u.path.endswith("/") else ""))
    if not m:
        raise LinkError("no product id (ASIN) in the Amazon address")
    return f"https://www.amazon.in/dp/{m.group(1)}/?tag={amazon_tag(env)}"


def tag_amazon(url: str, env: dict) -> str:
    """An amazon.in link with our tracking ID as its only tag (another tag is replaced: this is our channel). amzn.to and
    other links are returned as they are."""
    u = urllib.parse.urlsplit(str(url).strip())
    if store_of(str(url)) != "amazon.in":
        return str(url)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(u.query, keep_blank_values=True) if k != "tag"]
    q.append(("tag", amazon_tag(env)))
    return urllib.parse.urlunsplit((u.scheme, u.netloc, u.path, urllib.parse.urlencode(q), u.fragment))


def is_amazon(url: str) -> bool:
    return store_of(str(url)) == "amazon.in" or (urllib.parse.urlsplit(str(url)).hostname or "").lower() == "amzn.to"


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
    store = store_of(product_page)
    if not store:
        raise LinkError("store not on the checked list (terms not read yet)")
    rule = STORES[store]
    if not rule["telegram"]:
        raise LinkError(f"{rule['name']} does not allow Telegram promotion through Cuelinks; use an EarnKaro app link")
    body = {"url": product_page, "shorten": rule["shorten"], "subid": "kalpa-telugu-deals"}
    chan = (env.get("CUELINKS_CHANNEL_ID") or "").strip() or TELEGRAM_CHANNEL_ID
    if chan:
        if not chan.isdigit():
            raise LinkError("CUELINKS_CHANNEL_ID must be a number")
        body["channel_id"] = int(chan)
    data = (post(API, body, {"Authorization": f"Token {key}", "Content-Type": "application/json",
                             "User-Agent": USER_AGENT}) or {}).get("data") or {}
    if data.get("affiliated") is not True:
        camp = data.get("campaign") or {}
        seen = f"campaign matched: {camp.get('name')}" if camp.get("name") else "no campaign matched"
        raise LinkError(f"Cuelinks says this link would not earn ({seen}; campaign inactive or account needs approval)")
    link = str((data.get("short_url") if rule["shorten"] else None) or data.get("tracking_url") or "")
    if not link.startswith("https://"):
        raise LinkError("Cuelinks returned no https link")
    return link


SHORT_HOST = "clnk.in"  # Cuelinks' own short links (developers.cuelinks.com links/convert, read 17 Dec 2026)


def short_link(tracking_link: str, env: dict, post=_http_post, landing: str = "") -> str:
    """17 Dec 2026 (Akhil: the deal links "look fishy", shorten them): the offer's own store address, converted again by
    Cuelinks with shorten=true, gives a short link like https://fkrt.clnk.in/xY7z that earns for the same channel.
    Cuelinks' own shortener, not a public one: tracking stays with the network and no third party sees the clicks.
    Only stores whose terms allow short links (shorten=True; Amazon never). Raises LinkError when there is none."""
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(tracking_link).query))
    dest = q.get("url", "") or landing  # landing: where the link's redirects end, when it names no url=
    store = store_of(dest)
    if not store or not STORES[store]["shorten"]:
        raise LinkError("this store's terms do not allow a short link")
    link = convert(dest, env, post)
    host = (urllib.parse.urlsplit(link).hostname or "").lower()
    if not (host == SHORT_HOST or host.endswith("." + SHORT_HOST)):
        raise LinkError(f"Cuelinks gave no {SHORT_HOST} short link")
    return link


GO_BASE = "https://kalpalabs.dpdns.org/go/"  # 00-hq/site/netlify.toml: /go/<code> -> https://clnk.in/<code>
GO_CODE = re.compile(r"[A-Za-z0-9]{3,16}")


def kalpa_link(short: str) -> str:
    """17 Dec 2026 (Akhil picked a short link on Kalpa's own site): https://clnk.in/E8g3 -> https://kalpalabs.dpdns.org/go/E8g3,
    or '' when the link is not a bare clnk.in code. The caller still checks the /go/ address really redirects there."""
    u = urllib.parse.urlsplit(short)
    code = u.path.strip("/")
    if u.scheme != "https" or (u.hostname or "").lower() != SHORT_HOST or u.query or not GO_CODE.fullmatch(code):
        return ""
    return GO_BASE + code


def _item_key(url: str):
    """Store + product id, so two different URLs of the same product match."""
    p = urllib.parse.urlsplit(url)
    host = (p.hostname or "").lower()
    store = store_of(url) or host
    q = dict(urllib.parse.parse_qsl(p.query))
    m = (re.search(r"/p/(itm[0-9a-z]+)", p.path) or re.search(r"/(?:dp|gp/product)/([A-Z0-9]{10})", p.path)
         or re.search(r"/(\d{5,})/buy", p.path)  # Myntra
         or re.search(r"/p-(mp\d+)", p.path)  # Tata CLiQ
         or re.search(r"/products/([a-z0-9-]+)", p.path)  # boAt (Shopify)
         or re.search(r"/p/(\d+)", p.path))  # Nykaa
    return store, (q.get("pid") or (m.group(1) if m else p.path.rstrip("/")))


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None


def _next_hop(url: str, timeout: float = 10) -> str | None:
    """One request without following redirects; returns the Location, or None when we arrived."""
    u = urllib.parse.urlsplit(url)
    if u.scheme != "https" or not (u.hostname or "").strip():
        raise LinkError("refused non-https redirect")
    try:
        infos = socket.getaddrinfo(u.hostname, u.port or 443, type=socket.SOCK_STREAM)
    except OSError:
        raise LinkError("link host not reachable") from None
    if not infos or any(not ipaddress.ip_address(s[4][0].split("%", 1)[0]).is_global for s in infos):
        raise LinkError("refused non-public redirect target")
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
    keep, rest = [], []
    for d in deals:  # Amazon.in: our own Associates tag, no Cuelinks and no network needed
        if needs_link(d) and store_of(str(d["product_page"])) == "amazon.in":
            try:
                d = dict(d, link=amazon_link(str(d["product_page"]), env), link_made_by="amazon-associates")
            except LinkError as e:
                out(f"WARNING {d.get('id')}: no Amazon link ({e}); deal skipped")
                continue
            out(f"{d['id']}: Amazon Associates link made")
        rest.append(d)
    deals = rest
    if not (env.get("CUELINKS_API_KEY") or "").strip():
        if any(needs_link(d) for d in deals):
            out("NOTE no CUELINKS_API_KEY secret: deals without a typed affiliate link are skipped")
        return keep + [d for d in deals if not needs_link(d)]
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


def check(product_page: str, env: dict, out=print, post=_http_post, hop=_next_hop) -> int:
    """One-time check (13 Dec 2026): make one link with the saved key and confirm it earns and opens the same
    product. Posts nothing. Prints no key. Exit 0 = good, 1 = not good."""
    try:
        link = convert(product_page, env, post)
    except LinkError as e:
        out(f"CHECK FAILED: {e}")
        return 1
    ok = lands_on(link, product_page, hop)
    out(f"Cuelinks says the link earns: yes\nLink: {link}\nOpens the same product: {'yes' if ok else 'NO'}")
    return 0 if ok else 1


if __name__ == "__main__":
    import os, sys
    sys.exit(check(sys.argv[2], os.environ)) if len(sys.argv) == 3 and sys.argv[1] == "--check" else print("usage: python affiliate.py --check <product page URL>") or sys.exit(2)
