"""Daily deals picker for Telugu Deals (b5, 13 Dec 2026). Python standard library only.

Each poster pass asks the Cuelinks Offers API (offers.py) for today's live offers of the stores in picker.json, keeps
only honest, postable ones, writes a Telugu title with the best free model for Telugu (cached, checked by rules) and
hands them to channel.py as kind "offer". channel.py's gates still decide what posts.

Why offers and not product prices: the feed carries store-wide sale offers and coupons (13 Dec 2026 probe: boAt 2 deals
+ 7 coupons, Tata CLiQ 9 deals + 6 coupons, none with a product price), and boAt's terms forbid bots reading its
prices (boat-lifestyle.com/pages/terms-of-use 6.2(b), 10.3). So an offer post states the store's own offer, its end
date, and says plainly that we did not check item prices.

Rules kept here:
  * only stores whose Cuelinks access is open/approved (Amazon turns on by itself once approved);
  * only Cuelinks tracking links that redirect to that store's own domain (checked hop by hop, no page is read);
  * no titles with a rupee price (a price needs an 'as of' time we can't give), no urgency words, no luxury
    offers starting above max_price, nothing ending today;
  * Telugu title: every number must be in the store's English title and only as a percent; no 'free', no
    'no-cost'; otherwise a plain template title is used. Model and time are kept in offers_te.json.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

import affiliate
import campaigns
import offers
import verdict

HERE = Path(__file__).resolve().parent
CONFIG = HERE / "picker.json"
CACHE = HERE / "offers_te.json"
CUELINKS_HOSTS = ("linksredirect.com", "clnk.in", "kalpalabs.dpdns.org")  # last: /go/ codes only, see post.link_problem  # clnk.in: Cuelinks' own short links (affiliate.short_link)
RUPEE = re.compile(r"(₹|\brs\.?|\binr)\s*[\d,]+", re.IGNORECASE)
URGENCY = re.compile(r"hurry|last chance|limited[- ]time|don'?t miss|not to miss|ends? (today|soon)|only today|"
                     r"grab (it )?now|త్వరపడ|తొందర|ఇప్పుడే|చివరి అవకాశం|మిస్ కా", re.IGNORECASE)
FREE = re.compile(r"\bfree\b|ఫ్రీ|ఉచిత", re.IGNORECASE)
NO_COST = re.compile(r"no[\s-]*cost|నో\s*కాస్ట్", re.IGNORECASE)
TELUGU = re.compile(r"[ఀ-౿]")
UPTO = re.compile(r"(?:up\s*to|upto|min(?:imum)?|flat)\s*(\d{1,2})\s*%", re.IGNORECASE)
PRICE_TAIL = re.compile(r"(?:[\s,:\-–@]|\b(?:at|a|an|cool|great|price|prices|of|for|just|only|from|starting|starts|now|"
                        r"under|below|@)\b)*(?:₹|\brs\.?|\binr)\s*[\d,]+(?![\d,])(?!\s*(?:/-\s*)?(?:off|discount|cashback|extra)\b)"
                        r"(?:\s*/-)?(?:\s*only)?[!.]*", re.IGNORECASE)
# "Rs. 1000 Off" is a discount amount, not an item price: it needs no 'as of' time, so it may stay.
DISCOUNT_AMT = re.compile(r"(?:₹|\brs\.?|\binr)\s*([\d,]+)\s*(?:/-\s*)?(?:off|discount|cashback|extra)\b", re.IGNORECASE)
START_PRICE = re.compile(r"(?:₹|rs\.?|inr)\s*([\d,]{3,})", re.IGNORECASE)
# Telugu writing: same best-first free list as the agents' "indic" route (00-hq/agents/runner.py ROUTES, A479,
# checked 10 Dec 2026 against IndicLLMs and provider model lists).
WRITERS = [
    ("GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions", "qwen/qwen3.8-27b"),
    ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1/chat/completions", "google/gemma-4-26b-a4b-it:free"),
    ("GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "gemini-3.8-flash"),
    ("GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-120b"),
]
PROMPT = ("Translate this Indian shopping offer title into short, natural Telugu for a Telugu deals channel. "
          "Keep brand names in English letters. Keep every number exactly as it is, with its % sign; write a rupee "
          "discount like 'Rs. 1000 Off' as 'రూ.1000 తగ్గింపు'. "
          "Do not add anything that is not in the title: no prices, no urgency, no 'free', no emojis, no hashtags. "
          "Reply with the Telugu title only, one line, at most 80 characters.\n\nTitle: ")


def load_config(path: Path = CONFIG) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_cache(path: Path = CACHE) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save_cache(cache: dict, path: Path = CACHE) -> None:
    keep = dict(sorted(cache.items())[-400:])  # small file; old offers fall out
    path.write_text(json.dumps(keep, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


# ---------- the Telugu title ----------

def has_price(en: str) -> bool:
    """A rupee item price (not a discount amount) in the store's words."""
    return bool(RUPEE.search(DISCOUNT_AMT.sub(" ", en)))


def title_ok(te: str, en: str) -> str:
    """Why a Telugu title must not be used, or ''."""
    te = te.strip()
    if not 6 <= len(te) <= 90 or "\n" in te:
        return "length"
    if len(TELUGU.findall(te)) < 4:
        return "not Telugu"
    if re.search(r"https?://|#|[<>{}]|₹|\brs\b", te, re.IGNORECASE):
        return "link, hashtag or rupee sign"
    if FREE.search(te) or NO_COST.search(te) or URGENCY.search(te):
        return "free / no-cost / urgency words"
    en_nums = set(re.findall(r"\d+", en.replace(",", "")))
    amounts = {a.replace(",", "") for a in DISCOUNT_AMT.findall(en)}
    for m in re.finditer(r"\d+", te.replace(",", "")):
        n, t = m.group(), te.replace(",", "")
        if n not in en_nums:
            return f"number {n} is not in the store's title"
        pct = t[m.end():m.end() + 2].lstrip().startswith("%")
        rupees = n in amounts and "రూ" in t[max(0, m.start() - 4):m.end() + 8]
        if not (pct or rupees):
            return "numbers only as a percent or the store's rupee discount (రూ.)"
    return ""


def template_title(en: str, name_te: str) -> str:
    m, a = UPTO.search(en), DISCOUNT_AMT.search(en)
    if m:
        return f"{name_te} ఆఫర్: {m.group(1)}% వరకు తగ్గింపు"
    return f"{name_te} ఆఫర్: రూ.{a.group(1).replace(',', '')} తగ్గింపు" if a else f"{name_te} స్టోర్ ఆఫర్"


def _chat(url: str, key: str, model: str, text: str, env: dict, timeout: float = 30) -> str:
    url = url.format(**{k: env.get(k, "") for k in ("CLOUDFLARE_ACCOUNT_ID",)})
    body = json.dumps({"model": model, "temperature": 0.2, "max_tokens": 200,
                       "messages": [{"role": "user", "content": text}]}).encode()
    req = urllib.request.Request(url, data=body, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                                          "User-Agent": "KalpaDealsPicker/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        out = json.loads(r.read().decode())
    msg = out["choices"][0]["message"]["content"] or ""
    return re.sub(r"<think>.*?</think>", "", msg, flags=re.S).strip().strip('"“”').splitlines()[0].strip()


def telugu_title(offer_id: str, en: str, name_te: str, env: dict, cache: dict, chat=_chat, now=None) -> tuple[str, str]:
    """(title_te, who wrote it). Cached per offer; every model answer is checked by title_ok."""
    hit = cache.get(offer_id)
    if hit and hit.get("en") == en and not title_ok(hit.get("te", ""), en):
        return hit["te"], hit.get("by", "cache")
    for key_name, url, model in WRITERS:
        key = (env.get(key_name) or "").strip()
        if not key:
            continue
        try:
            te = chat(url, key, model, PROMPT + en, env)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, IndexError, TypeError):
            continue
        if not title_ok(te, en):
            cache[offer_id] = {"en": en, "te": te, "by": model, "at": (now or datetime.now(timezone.utc)).strftime("%Y-%m-%d %H:%M UTC")}
            return te, model
    return template_title(en, name_te), "template"


# ---------- picking ----------

def lands_on_store(link: str, domain: str, hop=affiliate._next_hop) -> bool:
    """True if the link's own destination (Cuelinks' url= part) is the store's domain, or, when the link has none,
    if its redirects reach the store's domain. No page body is read."""
    q = dict(offers.campaigns.urllib.parse.parse_qsl(offers.campaigns.urllib.parse.urlsplit(link).query))
    dest = (offers.campaigns.urllib.parse.urlsplit(q.get("url", "")).hostname or "").lower()
    if dest:
        return dest == domain or dest.endswith("." + domain)
    url = link
    for _ in range(affiliate.MAX_HOPS):
        host = (offers.campaigns.urllib.parse.urlsplit(url).hostname or "").lower()
        if host == domain or host.endswith("." + domain):
            return True
        try:
            nxt = hop(url)
        except affiliate.LinkError:
            return False
        if not nxt:
            return False
        url = nxt
    return False


def clean_title(title: str) -> str:
    """The store's title with any rupee price phrase cut out (a price needs an 'as of' time we can't give).
    Removing a claim never adds one, so the rest stays the store's own words."""
    t = re.sub(r"\s+", " ", str(title or "")).strip()
    t = PRICE_TAIL.sub("", t).strip(" ,:-–")
    return t + ("!" if str(title or "").rstrip().endswith("!") and not t.endswith("!") else "")


def our_link(link: str, domain: str, channel_id: str) -> str:
    """Why a Cuelinks tracking link must not be used, or ''. Checked from the link itself, no request."""
    p = offers.campaigns.urllib.parse.urlsplit(link)
    q = dict(offers.campaigns.urllib.parse.parse_qsl(p.query))
    if q.get("cid") and q["cid"] != str(channel_id):
        return f"link is for Cuelinks channel {q['cid']}, not ours ({channel_id})"
    dest = (offers.campaigns.urllib.parse.urlsplit(q.get("url", "")).hostname or "").lower()
    if dest and not (dest == domain or dest.endswith("." + domain)):
        return f"link points to {dest}, not {domain}"
    return ""


def skip_reason(o: dict, day: date, cfg: dict) -> str:
    title = clean_title(o.get("title"))
    desc = campaigns.text(o.get("description"))
    link = str(o.get("tracking_url") or "")
    host = (offers.campaigns.urllib.parse.urlsplit(link).hostname or "").lower()
    if not title or not link.startswith("https://") or not any(host == h or host.endswith("." + h) for h in CUELINKS_HOSTS):
        return "no title or no Cuelinks https link"
    try:
        end = date.fromisoformat(str(o.get("end_date"))[:10])
        start = date.fromisoformat(str(o.get("start_date"))[:10])
    except ValueError:
        return "no start or end date"
    if not start <= day < end:
        return "not running, or ends today"
    if has_price(title) or len(title) < 12 or re.search(r"\b(unlock|get|save|enjoy|flat|extra)\s+off\b", title, re.I):
        return "title is only a price, or still has one"
    if URGENCY.search(title) or FREE.search(title) or NO_COST.search(title):
        return "urgency, free or no-cost words"
    m = START_PRICE.search(f"{o.get('title') or ''} {desc}")
    if m and int(m.group(1).replace(",", "")) > int(cfg.get("max_price", 15000)):
        return "starts above max_price"
    return ""


def score(o: dict, store: str, day: date, rates: dict) -> float:
    m = UPTO.search(str(o.get("title") or ""))
    pct = int(m.group(1)) if m else 0
    try:
        age = (day - date.fromisoformat(str(o.get("start_date"))[:10])).days
    except ValueError:
        age = 99
    s = verdict.rate_for({"store": store}, rates) * 10 + pct / 2 + max(0, 14 - age)
    return s + (8 if o.get("coupon_code") else 0) - (12 if vague_landing(o) else 0)  # Tata CLiQ pays only on coupons


def landing_url(link: str, hop=affiliate._next_hop, most: int = 6) -> str:
    """Where a tracking link's redirects end (no page is read), or '' when the chain is too long or breaks."""
    url = link
    for _ in range(most):
        try:
            nxt = hop(url)
        except Exception:  # noqa: BLE001  a broken hop just means no short link
            return ""
        if not nxt:
            return url
        url = nxt
    return ""


def vague_landing(o: dict) -> bool:
    """17 Dec 2026: posts that open a store's home page or a search page read as ads, not deals. Prefer offers that
    land on one sale collection or carry a coupon code."""
    q = dict(offers.campaigns.urllib.parse.parse_qsl(offers.campaigns.urllib.parse.urlsplit(str(o.get("tracking_url") or "")).query))
    dest = offers.campaigns.urllib.parse.urlsplit(q.get("url", ""))
    return dest.path in ("", "/") or "/search" in dest.path or "text=" in dest.query


def auto_deals(day: date, env: dict, out=print, get=campaigns.get, chat=_chat, hop=affiliate._next_hop, post=affiliate._http_post,
               cfg: dict | None = None, cache: dict | None = None, rates: dict | None = None, save: bool = True) -> list[dict]:
    """Today's offer deals, best first. Never raises for a feed problem: it warns and returns what it has."""
    cfg = cfg if cfg is not None else load_config()
    cache = cache if cache is not None else load_cache()
    rates = rates if rates is not None else verdict.load_rates()
    key = (env.get("CUELINKS_API_KEY") or "").strip()
    channel_id = (env.get("CUELINKS_CHANNEL_ID") or "").strip() or affiliate.TELEGRAM_CHANNEL_ID
    if (env.get("DEALS_AUTO") or "").strip().lower() == "off":
        return []
    picked = []
    for name, s in cfg["stores"].items():
        domain = s["domain"]
        if s.get("direct") == "amazon-associates":  # Akhil, 23 Dec 2026: "Yes, use my tag" (no Cuelinks for Amazon)
            picked += amazon_direct(day, s, cfg, env, out)
            continue
        if not key:
            continue
        if not affiliate.STORES.get(domain, {}).get("telegram") or not affiliate.STORES[domain].get("shorten", True):
            out(f"PICKER {name}: skipped (Telegram or short tracking links not allowed for this store)")
            continue
        status = offers.access(int(s["campaign_id"]), key, get)
        if status not in ("open", "approved"):
            out(f"PICKER {name}: skipped (Cuelinks access {status})")
            continue
        rows = []
        for kind in ("deal", "coupon"):
            try:
                rows += offers.fetch(int(s["campaign_id"]), key, day, get, kind, channel_id)
            except offers.FeedError as e:
                out(f"WARNING picker {name} {kind}s: {e}")
        good = []
        for o in rows:
            why = skip_reason(o, day, cfg) or our_link(str(o.get("tracking_url") or ""), domain, channel_id)
            if why:
                out(f"PICKER skip {name} offer {o.get('id')}: {why}")
            else:
                good.append(o)
        good.sort(key=lambda o: -score(o, s["store"], day, rates))
        took = 0
        for o in good:
            if took >= int(cfg.get("per_store_max", 2)):
                break
            if not lands_on_store(str(o["tracking_url"]), domain, hop):
                out(f"PICKER skip {name} offer {o.get('id')}: link does not reach {domain}")
                continue
            link = str(o["tracking_url"]).strip()
            try:  # a short Cuelinks link when the store allows one; the long link stays if anything is off
                short = affiliate.short_link(link, env, post, landing_url(link, hop))
                if lands_on_store(short, domain, hop):
                    link = short
                    go = affiliate.kalpa_link(short)  # Kalpa's own short address, once the site serves /go/
                    try:
                        if go and hop(go) == short:
                            link = go
                        elif go:
                            out(f"PICKER {name} offer {o.get('id')}: kalpalabs /go/ not live yet, clnk.in link kept")
                    except affiliate.LinkError:
                        out(f"PICKER {name} offer {o.get('id')}: kalpalabs /go/ not reachable, clnk.in link kept")
                else:
                    out(f"PICKER {name} offer {o.get('id')}: short link does not reach {domain}, long link kept")
            except affiliate.LinkError as e:
                out(f"PICKER {name} offer {o.get('id')}: long link kept ({e})")
            en = clean_title(o["title"])
            te, by = telugu_title(f"cl{o['id']}", en, s["name_te"], env, cache, chat)
            picked.append({
                "id": f"cl{o['id']}-{day:%Y%m%d}", "kind": "offer", "auto": True, "date": day.isoformat(),
                "store": s["store"], "title_te": te, "title_en": en, "writer": by,
                "coupon": str(o.get("coupon_code") or "").strip(), "valid_until": str(o["end_date"])[:10],
                "link": link, "tracking_url": str(o["tracking_url"]).strip(), "offer_id": o["id"], "source": "cuelinks-offers",
                "category": "other", "priority": 0, "repost_after_days": int(cfg.get("repost_after_days", 7)),
                "_score": score(o, s["store"], day, rates)})
            took += 1
    picked.sort(key=lambda d: -d.pop("_score", 0))
    if save:
        save_cache(cache)
    return picked


# ---------- Amazon, straight through Akhil's own Associates account ----------
# 23 Dec 2026: Amazon stays "pending" on Cuelinks (since 13 Dec), so no Amazon link was ever posted and the Associates
# account (3 qualified sales within 180 days of 17 Dec 2026) earned nothing. Akhil: "Yes, use my tag".
# Nothing is read from Amazon (its pages are not scraped and no price is stated): the post opens one of Amazon's own
# deal pages listed in picker.json "amazon_pages", tagged with the Associates tracking ID by affiliate.tag_amazon,
# never shortened or redirected, with the s.10 statement added by channel.build. Titles are our own plain words with
# no numbers, so the post makes no claim we could not check. One page a day, rotated by date; a page repeats only
# after "amazon_repost_after_days".
AMAZON_PAGE_PATH = re.compile(r"/[A-Za-z0-9/_-]{0,80}")


def amazon_page_problem(page: dict) -> str:
    """Why an amazon_pages entry must not be used, or ''."""
    url = str(page.get("url") or "").strip()
    u = offers.campaigns.urllib.parse.urlsplit(url)
    if u.scheme != "https" or u.hostname != "www.amazon.in" or u.query or u.fragment or not AMAZON_PAGE_PATH.fullmatch(u.path or "/"):
        return "url must be a plain https://www.amazon.in/<path> address (no query, no other host)"
    en, te = str(page.get("title_en") or "").strip(), str(page.get("title_te") or "").strip()
    if not re.fullmatch(r"[a-z0-9-]{2,40}", str(page.get("id") or "")):
        return "id must be short lowercase letters, digits or -"
    if not en or re.search(r"\d", en) or has_price(en) or URGENCY.search(en) or FREE.search(en):
        return "title_en must be plain words with no numbers, price, urgency or 'free'"
    why = title_ok(te, en)
    return f"title_te refused ({why})" if why else ""


def amazon_direct(day: date, s: dict, cfg: dict, env: dict, out=print) -> list[dict]:
    """Today's Amazon post: one of Amazon's own deal pages with our Associates tag, or [] (never raises)."""
    pages = [p for p in cfg.get("amazon_pages") or [] if isinstance(p, dict)]
    good = []
    for p in pages:
        why = amazon_page_problem(p)
        if why:
            out(f"PICKER Amazon page {p.get('id')}: skipped ({why})")
        else:
            good.append(p)
    if not good:
        out("PICKER Amazon: no usable amazon_pages in picker.json")
        return []
    page = good[day.toordinal() % len(good)]
    try:
        link = affiliate.tag_amazon(str(page["url"]).strip(), env)
    except affiliate.LinkError as e:
        out(f"PICKER Amazon: skipped ({e})")
        return []
    return [{
        "id": f"amz-{page['id']}-{day:%Y%m%d}", "kind": "offer", "auto": True, "date": day.isoformat(),
        "store": s["store"], "title_te": str(page["title_te"]).strip(), "title_en": str(page["title_en"]).strip(),
        "writer": "picker.json", "link": link, "source": "amazon-direct", "category": "other",
        "priority": int(cfg.get("amazon_priority", 1)),
        "repost_after_days": int(cfg.get("amazon_repost_after_days", 3)), "_score": 100.0}]
