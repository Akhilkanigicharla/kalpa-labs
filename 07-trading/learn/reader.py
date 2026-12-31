"""A630: the reader. Finds and reads new papers, old open books, GitHub projects and Hugging Face pages about trading.

Free public doors only, at the pace each asks for: arXiv API (one request in 3 s), Internet Archive (books printed before
1929 only, so free to copy), GitHub search API (MIT, Apache or BSD projects only) and the Hugging Face API. No Amazon, no
pirate copies, no leaderboards that forbid robots. Text is only read: nothing downloaded is run, and the text itself is
not kept or published, only its title, link, licence and the rules a free model drew from it.
Books and searches continue where the last run stopped (state "cursor")."""
from __future__ import annotations

import base64
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ATOM = "{http://www.w3.org/2005/Atom}"
MAX_TEXT = 14000
UA = {"User-Agent": "gold-research-reader/1.0"}
ARXIV = ["cat:q-fin.TR AND abs:gold", "abs:%22gold price%22 AND abs:trading", "cat:q-fin.TR AND abs:%22technical analysis%22", "cat:q-fin.PM AND abs:%22trend following%22",
         "cat:q-fin.TR AND abs:intraday AND abs:momentum", "cat:q-fin.ST AND abs:%22mean reversion%22", "abs:%22trading strategy%22 AND abs:commodity",
         "cat:q-fin.TR AND abs:breakout", "cat:q-fin.ST AND abs:seasonality", "abs:%22time series momentum%22", "cat:q-fin.TR AND abs:%22stop loss%22", "abs:%22foreign exchange%22 AND abs:%22trading rules%22"]
GITHUB = ["xauusd strategy", "gold trading strategy", "quantitative trading strategies", "breakout strategy backtest", "mean reversion strategy", "intraday momentum strategy", "trend following futures", "forex strategy backtest"]
HUGGING = [("datasets", "xauusd"), ("datasets", "trading strategy"), ("models", "gold price"), ("models", "xauusd"), ("datasets", "quantitative finance"), ("models", "trading")]
BOOKS = ["Studies in Tape Reading", "The Psychology of the Stock Market Selden", "Reminiscences of a Stock Operator", "The Stock Market Barometer", "The A B C of Stock Speculation",
         "Truth of the Stock Tape", "The Art of Speculation", "Cycles of Speculation", "The Pitfalls of Speculation"]
OPEN = {"mit", "apache-2.0", "bsd-2-clause", "bsd-3-clause", "isc", "unlicense", "cc0-1.0", "cc-by-4.0", "cc-by-sa-4.0", "cc-by-3.0", "odc-by", "openmdw-1.1"}


def get(url: str, headers=None, limit=6_000_000) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **(headers or {})}), timeout=60) as r:
        return r.read(limit)


def jget(url, headers=None):
    return json.loads(get(url, headers))


def plain(x: str) -> str:
    x = re.sub(r"(?is)<(script|style|math|svg|head)\b.*?</\1>", " ", x); return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", x))).strip()


def core(text: str, n=MAX_TEXT) -> str:
    """The part of a long text that talks about rules: the opening, then the paragraphs with most trading words."""
    if len(text) <= n:
        return text
    head, rest = text[: n // 3], text[n // 3:]; parts = [rest[i:i + 1200] for i in range(0, len(rest), 1200)]
    hot = re.compile(r"(?i)\b(buy|sell|long|short|entry|exit|stop|signal|breakout|momentum|reversal|moving average|session|lookback|holding period|volatility)\b")
    best = sorted(sorted(range(len(parts)), key=lambda i: -len(hot.findall(parts[i])))[: max(1, (n - len(head)) // 1200)]); return head + " ... " + " ... ".join(parts[i] for i in best)


def title(x) -> str:
    return re.sub(r"[\x00-\x1f\x7f`\[\]()<>|*_#]+", " ", str(x or "")).strip()[:140]


def arxiv(state, seen, want):
    q = state.setdefault("arxiv", {"q": 0, "start": {}}); out = []
    for _ in range(4):
        i = q["q"] % len(ARXIV); q["q"] += 1; start = q["start"].get(str(i), 0); order = "submittedDate" if start == 0 else "relevance"
        xml = get(f"https://export.arxiv.org/api/query?search_query={ARXIV[i].replace(' ', '+')}&start={start}&max_results=10&sortBy={order}&sortOrder=descending").decode("utf-8", "replace"); time.sleep(3.2)
        rows = ET.fromstring(xml).findall(ATOM + "entry"); q["start"][str(i)] = start + 10 if len(rows) == 10 else 0
        for e in rows:
            link = (e.findtext(ATOM + "id") or "").replace("http://", "https://"); pid = re.sub(r"v\d+$", "", link)
            if not link.startswith("https://arxiv.org/abs/") or pid in seen or len(out) >= want:
                continue
            text = plain(e.findtext(ATOM + "summary") or ""); full = False
            try:
                page = plain(get(pid.replace("https://arxiv.org/abs/", "https://export.arxiv.org/html/")).decode("utf-8", "replace")); full = len(page) > 8000; text = text + " " + page if full else text
            except Exception:                             # no HTML version: the summary only, and the page says so
                pass
            time.sleep(3.2); seen.add(pid); out.append(dict(id=pid, kind="paper", title=title(e.findtext(ATOM + "title")), url=pid, licence="arXiv, read only", read="full text" if full else "summary only", text=core(text)))
        if len(out) >= want:
            break
    return out


def books(state, seen, want):
    """Goes through one old book after another, a stretch a time."""
    b = state.setdefault("books", {"i": 0, "at": 0}); out = []
    while len(out) < want and b["i"] < len(BOOKS):
        name = BOOKS[b["i"]]
        if not b.get("file"):
            q = urllib.parse.quote(f'title:({name}) AND mediatype:texts AND date:[1850-01-01 TO 1928-12-31]')
            docs = jget(f"https://archive.org/advancedsearch.php?q={q}&fl[]=identifier&fl[]=title&fl[]=date&rows=5&output=json&sort[]=downloads+desc")["response"]["docs"]
            for d in docs:
                files = jget(f"https://archive.org/metadata/{urllib.parse.quote(d['identifier'])}/files").get("result", []); f = next((x["name"] for x in files if x["name"].endswith("_djvu.txt")), None)
                if f:
                    b.update(file=f"https://archive.org/download/{d['identifier']}/{urllib.parse.quote(f)}", title=title(d.get("title")), year=str(d.get("date", ""))[:4], url=f"https://archive.org/details/{d['identifier']}"); break
            else:
                b.update(i=b["i"] + 1, at=0); continue
        text = re.sub(r"\s+", " ", get(b["file"]).decode("utf-8", "replace")); piece = text[b["at"]: b["at"] + MAX_TEXT]; at = b["at"]; b["at"] += MAX_TEXT
        if len(piece) > 1500:
            out.append(dict(id=f"{b['url']}#{at}", kind="book", title=f"{b['title']} ({b['year']}), {min(100, round(100 * b['at'] / max(1, len(text))))}% read", url=b["url"], licence="public domain", read="full text, in parts", text=piece))
        if b["at"] >= len(text):
            i = b["i"] + 1; b.clear(); b.update(i=i, at=0)
    return out


def github(state, seen, want):
    tok = os.environ.get("GITHUB_TOKEN"); hd = {"Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {tok}"} if tok else {})}; g = state.setdefault("github", {"q": 0, "page": {}}); out = []
    for _ in range(3):
        i = g["q"] % len(GITHUB); g["q"] += 1; page = g["page"].get(str(i), 1)
        rows = jget(f"https://api.github.com/search/repositories?q={urllib.parse.quote(GITHUB[i] + ' stars:>20')}&sort=stars&per_page=20&page={page}", hd).get("items", []); g["page"][str(i)] = page + 1 if len(rows) == 20 and page < 10 else 1
        for r in rows:
            lic = ((r.get("license") or {}).get("spdx_id") or "none").lower()
            if r["html_url"] in seen or lic not in OPEN or len(out) >= want:
                continue
            seen.add(r["html_url"]); name = r["full_name"]
            try:
                text = base64.b64decode(jget(f"https://api.github.com/repos/{name}/readme", hd)["content"]).decode("utf-8", "replace")
                tree = jget(f"https://api.github.com/repos/{name}/git/trees/{urllib.parse.quote(r['default_branch'])}?recursive=1", hd).get("tree", [])
                code = [x for x in tree if re.search(r"(?i)(strateg|signal|breakout|momentum|reversion|xau|gold)[^/]*\.(py|mq5|mqh|pine|md)$", x["path"]) and 400 < x.get("size", 0) < 40000][:3]
                for x in code:                            # read as text, never run
                    text += f"\n\nFILE {x['path']}\n" + base64.b64decode(jget(f"https://api.github.com/repos/{name}/git/blobs/{x['sha']}", hd)["content"]).decode("utf-8", "replace")[:6000]
            except Exception:
                continue
            out.append(dict(id=r["html_url"], kind="GitHub project", title=title(f"{name} ({r['stargazers_count']} stars)"), url=r["html_url"], licence=lic, read=f"readme and {len(code)} strategy files", text=core(text)))
        if len(out) >= want:
            break
    return out


def hugging(state, seen, want):
    g = state.setdefault("hugging", {"q": 0}); out = []
    for _ in range(3):
        kind, q = HUGGING[g["q"] % len(HUGGING)]; g["q"] += 1
        for r in jget(f"https://huggingface.co/api/{kind}?search={urllib.parse.quote(q)}&sort=downloads&direction=-1&limit=40&full=true"):
            url = f"https://huggingface.co/{'datasets/' if kind == 'datasets' else ''}{r['id']}"; lic = next((t[8:] for t in r.get("tags", []) if t.startswith("license:")), "none").lower()
            if url in seen or lic not in OPEN or len(out) >= want:
                continue
            seen.add(url)
            try:
                text = get(f"{url}/raw/main/README.md").decode("utf-8", "replace")
            except Exception:
                continue
            if len(text) > 400:
                out.append(dict(id=url, kind="Hugging Face page", title=title(r["id"]), url=url, licence=lic, read="its page", text=core(text)))
        if len(out) >= want:
            break
    return out


def read_all(state: dict, seen: set, want: dict) -> tuple:
    """-> (items with text, problems). One source failing never stops the others."""
    out, bad = [], []
    for name, fn in (("arxiv", arxiv), ("books", books), ("github", github), ("hugging", hugging)):
        try:
            out += fn(state, seen, want.get(name, 0)) if want.get(name) else []
        except Exception as e:
            bad.append(f"{name}: {type(e).__name__} {str(e)[:120]}")
    return out, bad
