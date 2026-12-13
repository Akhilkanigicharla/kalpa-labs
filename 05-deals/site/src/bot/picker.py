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
from datetime import date, datetime
from pathlib import Path

import affiliate
import campaigns
import offers
import verdict

HERE = Path(__file__).resolve().parent
CONFIG = HERE / "picker.json"
CACHE = HERE / "offers_te.json"
CUELINKS_HOSTS = ("linksredirect.com", "clnk.in")
RUPEE = re.compile(r"(₹|\brs\.?|\binr)\s*[\d,]+", re.IGNORECASE)
URGENCY = re.compile(r"hurry|last chance|limited[- ]time|don'?t miss|not to miss|ends? (today|soon)|only today|"
                     r"grab (it )?now|త్వరపడ|తొందర|ఇప్పుడే|చివరి అవకాశం|మిస్ కా", re.IGNORECASE)
FREE = re.compile(r"\bfree\b|ఫ్రీ|ఉచిత", re.IGNORECASE)
NO_COST = re.compile(r"no[\s-]*cost|నో\s*కాస్ట్", re.IGNORECASE)
TELUGU = re.compile(r"[ఀ-౿]")
UPTO = re.compile(r"(?:up\s*to|upto|min(?:imum)?|flat)\s*(\d{1,2})\s*%", re.IGNORECASE)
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
          "Keep brand names in English letters. Keep every number exactly as it is, with its % sign. "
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
    en_nums = set(re.findall(r"\d+", en))
    for m in re.finditer(r"\d+", te):
        if m.group() not in en_nums:
            return f"number {m.group()} is not in the store's title"
        if not te[m.end():m.end() + 2].lstrip().startswith("%"):
            return "numbers only as a percent"
    return ""


def template_title(en: str, name_te: str) -> str:
    m = UPTO.search(en)
    return f"{name_te} ఆఫర్: {m.group(1)}% వరకు తగ్గింపు" if m else f"{name_te} స్టోర్ ఆఫర్"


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
            cache[offer_id] = {"en": en, "te": te, "by": model, "at": (now or datetime.utcnow()).strftime("%Y-%m-%d %H:%M UTC")}
            return te, model
    return template_title(en, name_te), "template"


# ---------- picking ----------

def lands_on_store(link: str, domain: str, hop=affiliate._next_hop) -> bool:
    """Follow redirects without reading any page body; True if they reach the store's own domain."""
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


def skip_reason(o: dict, day: date, cfg: dict) -> str:
    title = re.sub(r"\s+", " ", str(o.get("title") or "")).strip()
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
    if RUPEE.search(title):
        return "rupee price in the title (we can't say when it was true)"
    if URGENCY.search(title) or FREE.search(title) or NO_COST.search(title):
        return "urgency, free or no-cost words"
    m = START_PRICE.search(f"{title} {desc}")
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
    return s + (8 if o.get("coupon_code") else 0)  # Tata CLiQ pays only on Cuelinks or on-site coupons


def auto_deals(day: date, env: dict, out=print, get=campaigns.get, chat=_chat, hop=affiliate._next_hop,
               cfg: dict | None = None, cache: dict | None = None, rates: dict | None = None, save: bool = True) -> list[dict]:
    """Today's offer deals, best first. Never raises for a feed problem: it warns and returns what it has."""
    cfg = cfg if cfg is not None else load_config()
    cache = cache if cache is not None else load_cache()
    rates = rates if rates is not None else verdict.load_rates()
    key = (env.get("CUELINKS_API_KEY") or "").strip()
    if not key or (env.get("DEALS_AUTO") or "").strip().lower() == "off":
        return []
    picked = []
    for name, s in cfg["stores"].items():
        domain = s["domain"]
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
                rows += offers.fetch(int(s["campaign_id"]), key, day, get, kind)
            except offers.FeedError as e:
                out(f"WARNING picker {name} {kind}s: {e}")
        good = []
        for o in rows:
            why = skip_reason(o, day, cfg)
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
            en = re.sub(r"\s+", " ", str(o["title"])).strip()
            te, by = telugu_title(f"cl{o['id']}", en, s["name_te"], env, cache, chat)
            picked.append({
                "id": f"cl{o['id']}-{day:%Y%m%d}", "kind": "offer", "auto": True, "date": day.isoformat(),
                "store": s["store"], "title_te": te, "title_en": en, "writer": by,
                "coupon": str(o.get("coupon_code") or "").strip(), "valid_until": str(o["end_date"])[:10],
                "link": str(o["tracking_url"]).strip(), "offer_id": o["id"], "source": "cuelinks-offers",
                "category": "other", "priority": 0, "repost_after_days": int(cfg.get("repost_after_days", 7)),
                "_score": score(o, s["store"], day, rates)})
            took += 1
    picked.sort(key=lambda d: -d.pop("_score"))
    if save:
        save_cache(cache)
    return picked
