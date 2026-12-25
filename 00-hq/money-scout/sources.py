"""Money scout sources (A583): free, public, no login. Each reader returns raw finds:
{source, url, title, text, signals: {...numbers the source itself shows...}, licence, at}. A reader that fails returns []
and a note, so one closed door never stops the scout. `get(url, headers)` -> (status, body) is injected so tests stay offline.
Reddit and arXiv answer slowly or refuse cloud runners at times; that is reported, not retried in a loop."""
import glob, json, os, re, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

UA = "KalpaLabs-MoneyScout/1.0 (+https://kalpalabs.dpdns.org/)"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def http(url, headers=None, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(2_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:  # noqa: BLE001  DNS, timeout, TLS: the reader reports it
        return 0, type(e).__name__


def _age_days(iso, now):
    try:
        return max(1.0, (now - datetime.fromisoformat(iso.replace("Z", "+00:00"))).total_seconds() / 86400)
    except ValueError:
        return 365.0


def github(cfg, now, get=http, env=os.environ):
    since = (now - timedelta(days=60)).strftime("%Y-%m-%d")
    h = {"Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {env['GITHUB_TOKEN']}"} if env.get("GITHUB_TOKEN") else {})}
    out, notes = [], []
    per = max(1, cfg["budget"] // len(cfg["queries"]))
    for q in cfg["queries"]:
        st, body = get("https://api.github.com/search/repositories?" + urllib.parse.urlencode(
            {"q": q.format(since=since), "sort": "stars", "order": "desc", "per_page": per}), h)
        if st != 200:
            notes.append(f"github '{q[:30]}': HTTP {st}")
            continue
        for r in json.loads(body).get("items", []):
            age = _age_days(r.get("created_at", ""), now)
            out.append({"source": "github", "url": r["html_url"], "title": r["full_name"].split("/")[-1],
                        "text": " ".join(filter(None, [r.get("description") or "", " ".join(r.get("topics") or []), r.get("homepage") or ""])),
                        "signals": {"stars": r.get("stargazers_count", 0), "stars_per_day": round(r.get("stargazers_count", 0) / age, 2),
                                    "forks": r.get("forks_count", 0)},
                        "licence": ((r.get("license") or {}).get("spdx_id") or "unknown"), "at": r.get("created_at", "")})
    return out, notes


def hn(cfg, now, get=http, env=None):
    since = int((now - timedelta(days=30)).timestamp())
    out, notes = [], []
    per = max(1, cfg["budget"] // len(cfg["queries"]))
    for q in cfg["queries"]:
        st, body = get("https://hn.algolia.com/api/v1/search?" + urllib.parse.urlencode(
            {"query": q, "tags": "story", "numericFilters": f"created_at_i>{since},points>40", "hitsPerPage": per}))
        if st != 200:
            notes.append(f"hn '{q}': HTTP {st}")
            continue
        for x in json.loads(body).get("hits", []):
            out.append({"source": "hn", "url": f"https://news.ycombinator.com/item?id={x['objectID']}", "title": x.get("title") or "",
                        "text": " ".join(filter(None, [x.get("title") or "", x.get("url") or "", re.sub(r"<[^>]+>", " ", x.get("story_text") or "")[:1500]])),
                        "signals": {"points": x.get("points") or 0, "comments": x.get("num_comments") or 0},
                        "licence": "n/a", "at": x.get("created_at", "")})
    return out, notes


def reddit(cfg, now, get=http, env=None):
    out, notes = [], []
    per = max(1, cfg["budget"] // len(cfg["subs"]))
    for sub in cfg["subs"]:
        st, body = get(f"https://www.reddit.com/r/{sub}/top.json?t=week&limit={per}")
        if st != 200:
            notes.append(f"reddit r/{sub}: HTTP {st}")
            continue
        for c in json.loads(body).get("data", {}).get("children", []):
            d = c.get("data", {})
            if d.get("over_18") or d.get("stickied"):
                continue
            out.append({"source": "reddit", "url": "https://www.reddit.com" + d.get("permalink", ""), "title": d.get("title", ""),
                        "text": (d.get("title", "") + " " + (d.get("selftext") or ""))[:2000],
                        "signals": {"upvotes": d.get("ups", 0), "comments": d.get("num_comments", 0)}, "licence": "n/a",
                        "at": datetime.fromtimestamp(d.get("created_utc", 0), timezone.utc).isoformat()})
    return out, notes


def huggingface(cfg, now, get=http, env=None):
    st, body = get(f"https://huggingface.co/api/spaces?sort=likes&direction=-1&limit={cfg['budget']}&full=true")
    if st != 200:
        return [], [f"huggingface: HTTP {st}"]
    out = []
    for s in json.loads(body):
        card = s.get("cardData") or {}
        out.append({"source": "huggingface", "url": f"https://huggingface.co/spaces/{s['id']}", "title": card.get("title") or s["id"].split("/")[-1],
                    "text": " ".join(filter(None, [card.get("short_description") or "", " ".join(s.get("tags") or [])])),
                    "signals": {"likes": s.get("likes", 0)}, "licence": card.get("license") or "unknown", "at": s.get("createdAt", "")})
    return out, []


def arxiv(cfg, now, get=http, env=None):
    st, body = get("https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
        {"search_query": cfg["query"], "sortBy": "submittedDate", "sortOrder": "descending", "max_results": cfg["budget"]}))
    if st != 200:
        return [], [f"arxiv: HTTP {st}"]
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    for e in ET.fromstring(body).findall("a:entry", ns):
        out.append({"source": "arxiv", "url": (e.findtext("a:id", "", ns) or "").strip(), "title": " ".join((e.findtext("a:title", "", ns) or "").split()),
                    "text": " ".join((e.findtext("a:summary", "", ns) or "").split())[:2000], "signals": {}, "licence": "paper",
                    "at": e.findtext("a:published", "", ns) or ""})
    return out, []


def reels(cfg, now, get=None, env=None, root=ROOT):
    """Akhil's reels, as the research notes record them (one '## n. Title' section each, newest two files)."""
    out = []
    for f in sorted(glob.glob(os.path.join(root, cfg["glob"])))[-2:]:
        text = open(f, encoding="utf-8").read()
        for m in re.finditer(r"^##\s+\d*\.?\s*(.+?)\n(.*?)(?=^##\s|\Z)", text, re.M | re.S):
            out.append({"source": "reels", "url": os.path.relpath(f, root), "title": m.group(1).strip()[:120],
                        "text": " ".join(m.group(2).split())[:2000], "signals": {"sent_by_akhil": 1}, "licence": "n/a", "at": now.isoformat()})
    return out[:cfg["budget"]], []


def devto(cfg, now, get=http, env=None):
    """dev.to's public articles API (no key): builders writing about what they launched and what earns."""
    out, notes = [], []
    per = max(1, cfg["budget"] // len(cfg["tags"]))
    for n, tag in enumerate(cfg["tags"]):
        if n and get is http:
            time.sleep(1.5)  # dev.to answers 429 to quick bursts
        st, body = get(f"https://dev.to/api/articles?tag={urllib.parse.quote(tag)}&top=14&per_page={per}")
        if st != 200:
            notes.append(f"dev.to #{tag}: HTTP {st}")
            continue
        for a in json.loads(body):
            out.append({"source": "devto", "url": a.get("url", ""), "title": a.get("title", ""),
                        "text": (a.get("title", "") + " " + (a.get("description") or ""))[:2000],
                        "signals": {"upvotes": a.get("public_reactions_count", 0), "comments": a.get("comments_count", 0)},
                        "licence": "n/a", "at": a.get("published_at") or now.isoformat()})
    return out, notes


READERS = {"github": github, "hn": hn, "reddit": reddit, "devto": devto, "huggingface": huggingface, "arxiv": arxiv, "reels": reels}


def scout(cfg_sources, budgets, now, get=http, env=os.environ):
    """All readers with today's budgets (learned per source). Returns (finds, notes)."""
    finds, notes = [], []
    for name, fn in READERS.items():
        c = dict(cfg_sources.get(name, {}), budget=int(budgets.get(name, cfg_sources.get(name, {}).get("budget", 10))))
        if c["budget"] <= 0:
            continue
        try:
            got, why = fn(c, now, get, env)
        except Exception as e:  # noqa: BLE001  a changed page format never stops the other readers
            got, why = [], [f"{name}: {type(e).__name__}"]
        finds += got
        notes += why
    seen, out = set(), []
    for f in finds:  # the same repo or story can come back from two queries: keep it once
        if f["url"] not in seen:
            seen.add(f["url"])
            out.append(f)
    return out, notes
