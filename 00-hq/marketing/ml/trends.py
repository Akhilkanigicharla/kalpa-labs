#!/usr/bin/env python3
"""Nadi, the trend radar: what Indian learners are reading right now, ranked for Kalpa's content pillars (no model calls).

Signals (free, official, allowed; research in ../swarm/research/team-v3-2026-12-18.md):
- Wikimedia pageviews REST API, daily top articles of English, Telugu and Hindi Wikipedia (CC0 data; a descriptive
  User-Agent is required; one request per wiki per day).
- Kalpa's own fact-checked exam calendar (03-kits/engine/dist/exam-dates.json): confirmed dates only.
Not used: Google News RSS (terms: personal, non-commercial), Reddit (commercial use needs a contract), any scraping.

Two signals: (1) spikes on curated syllabus articles ('watch' in pillars.json, per-article views for 15 days), and
(2) daily top-list titles that pass a strict gate: blocklist, no namespace (':'), and a pillar keyword match by characters.
The multilingual-e5-small embedding (MIT, Telugu + Hindi) only re-ranks what passed: on the 18 Dec lists an embedding-only
filter let adult sites, politicians and main pages through. Score = 0.4 x growth z-score + 0.4 x relevance + 0.2 x exam
nearness (exp(-days/30) for the nearest confirmed exam event).

  python3 00-hq/marketing/ml/trends.py fetch [--date YYYY-MM-DD]   # in the marketing-ml workflow (network)
  python3 00-hq/marketing/ml/trends.py rank  [--date YYYY-MM-DD]   # writes knowledge/marketing/ml/trends.json
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(ROOT, "00-hq", "knowledge", "marketing", "ml")
HISTORY = os.path.join(OUT_DIR, "trend-history.json")
EXAMS = os.path.join(ROOT, "03-kits", "engine", "dist", "exam-dates.json")
WIKIS = ("en.wikipedia", "te.wikipedia", "hi.wikipedia")
API = "https://wikimedia.org/api/rest_v1/metrics/pageviews/top/{wiki}/all-access/{y}/{m:02d}/{d:02d}"
PER_ARTICLE = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{wiki}/all-access/user/{art}/daily/{a}/{b}"
LEX_GATE = 0.35  # character 3-gram cosine to a pillar keyword needed to pass
UA = "KalpaLabsTrendRadar/1.0 (https://kalpalabs.dpdns.org; daily trend check for study tips)"
KEEP_DAYS, TOP_N = 15, 200


def pillars():
    with open(os.path.join(HERE, "pillars.json"), encoding="utf-8") as f:
        return json.load(f)


def blocked(title: str, block: list[str]) -> bool:
    """Whole-word match, so "war" blocks "War" but not "Warangal"; namespace prefixes like "Special:" match anywhere."""
    low = title.replace("_", " ").lower()
    for b in block:
        b = b.lower().replace("_", " ")
        if b.endswith(":") or not b.isascii():
            if b in low:
                return True
        elif re.search(rf"(?<![a-z]){re.escape(b)}(?![a-z])", low):
            return True
    return False


def fetch(day: dt.date, opener=urllib.request.urlopen) -> dict:
    """{wiki: [[title, views], ...]} for one day (Wikimedia publishes a day's top list the next day)."""
    out = {}
    for wiki in WIKIS:
        url = API.format(wiki=wiki, y=day.year, m=day.month, d=day.day)
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        try:
            with opener(req, timeout=30) as r:
                arts = json.load(r)["items"][0]["articles"]
        except (urllib.error.URLError, OSError, ValueError, KeyError, IndexError) as e:
            print(f"trends: {wiki} {day} not read ({type(e).__name__})", file=sys.stderr)
            continue
        out[wiki] = [[a["article"], int(a["views"])] for a in arts[:TOP_N]]
    return out


def add_day(history: dict, day: dt.date, data: dict) -> dict:
    if data:
        history[day.isoformat()] = data
    keep = sorted(history)[-KEEP_DAYS:]
    return {k: history[k] for k in keep}


def _grams(text: str) -> dict:
    t = re.sub(r"[_\s]+", " ", text.lower()).strip()
    g: dict = {}
    for w in t.split():
        w = f" {w} "
        for i in range(len(w) - 2):
            g[w[i:i + 3]] = g.get(w[i:i + 3], 0) + 1
    return g


def _cos(a: dict, b: dict) -> float:
    num = sum(v * b.get(k, 0) for k, v in a.items())
    den = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return num / den if den else 0.0


def relevance_ngrams(titles: list[str], pil: dict, off: list[str] = ()) -> list[tuple[float, str, float]]:
    """(best pillar similarity, pillar, best off-topic similarity) per title, by character 3-gram cosine."""
    keys = [(p, _grams(k)) for p, kws in pil.items() for k in kws]
    offs = [_grams(k) for k in off]
    out = []
    for t in titles:
        g = _grams(t)
        sim, p = max(((_cos(g, kg), p) for p, kg in keys), default=(0.0, ""))
        out.append((sim, p, max((_cos(g, o) for o in offs), default=0.0)))
    return out


def load_embedder():
    """multilingual-e5-small (MIT; Telugu and Hindi) as a function texts -> unit vectors, or None when not installed."""
    try:
        from sentence_transformers import SentenceTransformer  # type: ignore
        model = SentenceTransformer("intfloat/multilingual-e5-small", device="cpu")
    except Exception:  # not installed here: fall back to n-grams
        return None
    return lambda texts: model.encode([f"query: {t}" for t in texts], normalize_embeddings=True)


def relevance_embed(titles: list[str], pil: dict, off: list[str] = (), embed=None):
    """Same shape as relevance_ngrams, by embedding cosine (None when no embedder)."""
    embed = embed or load_embedder()
    if not embed:
        return None
    names = [(p, k) for p, kws in pil.items() for k in kws]
    kv = embed([k for _, k in names])
    tv = embed([t.replace("_", " ") for t in titles])
    sims = tv @ kv.T
    neg = (tv @ embed(list(off)).T).max(axis=1) if off else [0.0] * len(titles)
    return [(float(row.max()), names[int(row.argmax())][0], float(n)) for row, n in zip(sims, neg)]


def exam_nearness(day: dt.date, path: str = EXAMS) -> list[dict]:
    try:
        with open(path, encoding="utf-8") as f:
            rows = json.load(f)
    except (OSError, ValueError):
        return []
    out = []
    for r in rows:
        if r.get("status") != "CONFIRMED" or not r.get("date"):
            continue
        days = (dt.date.fromisoformat(r["date"]) - day).days
        if 0 <= days <= 120:
            out.append({"exam": r.get("exam"), "event": r.get("event"), "date": r["date"], "days": days,
                        "nearness": round(math.exp(-days / 30), 3), "source": r.get("source")})
    return sorted(out, key=lambda x: x["days"])


def watch_series(day: dt.date, watch: dict, opener=urllib.request.urlopen) -> dict:
    """{wiki: {article: [daily views, oldest first]}} for the curated syllabus articles, last 15 days (one call per article)."""
    start, end = day - dt.timedelta(days=14), day
    out: dict = {}
    for wiki, arts in watch.items():
        for art in arts:
            url = PER_ARTICLE.format(wiki=wiki, art=urllib.parse.quote(art, safe=""), a=f"{start:%Y%m%d}", b=f"{end:%Y%m%d}")
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            try:
                with opener(req, timeout=30) as r:
                    items = json.load(r).get("items", [])
            except (urllib.error.URLError, OSError, ValueError) as e:
                print(f"trends: {wiki}/{art} not read ({type(e).__name__})", file=sys.stderr)
                continue
            out.setdefault(wiki, {})[art] = [int(x.get("views", 0)) for x in items]
    return out


def spike(series: list[int]) -> float | None:
    """z-score of the last day's log views against the 14 days before it (None with under 7 days of history)."""
    if len(series) < 8:
        return None
    prev = [math.log1p(v) for v in series[:-1]]
    mu = sum(prev) / len(prev)
    sd = max(math.sqrt(sum((x - mu) ** 2 for x in prev) / len(prev)), 0.1)  # flat series: no false spikes
    return (math.log1p(series[-1]) - mu) / sd


def rank(history: dict, day: dt.date, pil: dict | None = None, use_embed: bool = True, exams_path: str = EXAMS,
         embed=None) -> dict:
    """Two sources: spikes on the curated syllabus articles ('_watch'), and top-list titles that pass a strict gate
    (blocklist, no namespace, a pillar keyword match by characters). The embedding model only re-ranks what passed."""
    pil = pil or pillars()
    block = pil.get("blocklist", [])
    exams = exam_nearness(day, exams_path)
    near = exams[0]["nearness"] if exams else 0.0
    dates = sorted(history)
    if not dates:
        return {"date": day.isoformat(), "topics": [], "exams": exams, "relevance": "none"}
    last, prev = dates[-1], dates[:-1][-14:]
    rows = []
    for wiki, arts in history[last].items():
        if wiki.startswith("_"):
            continue
        for title, views in arts:
            if ":" in title or blocked(title, block):
                continue
            past = [dict(history[d].get(wiki, [])).get(title, 0) for d in prev]
            base = sum(math.log1p(v) for v in past) / len(past) if past else 0.0
            rows.append({"topic": title.replace("_", " "), "wiki": wiki, "views": views, "source": "top list",
                         "growth": math.log1p(views) - base})
    if rows:
        mu = sum(r["growth"] for r in rows) / len(rows)
        sd = math.sqrt(sum((r["growth"] - mu) ** 2 for r in rows) / len(rows)) or 1.0
        lex = relevance_ngrams([r["topic"] for r in rows], pil["pillars"])
        for r, (sim, p, _) in zip(rows, lex):
            r["growth_z"], r["relevance"], r["pillar"] = round((r.pop("growth") - mu) / sd, 3), round(sim, 3), p
        rows = [r for r in rows if r["relevance"] >= LEX_GATE]
    method = "char-3gram"
    if rows and use_embed:
        rel = relevance_embed([r["topic"] for r in rows], pil["pillars"], embed=embed)
        if rel:
            method = "char-3gram gate + multilingual-e5-small rank"
            for r, (sim, p, _) in zip(rows, rel):
                r["relevance"] = round(max(r["relevance"], sim), 3)
    for wiki, arts in (history[last].get("_watch") or {}).items():
        for art, series in arts.items():
            z = spike(series)
            if z is not None and z >= 1.0 and not blocked(art, block):
                rows.append({"topic": art.replace("_", " "), "wiki": wiki, "views": series[-1], "source": "syllabus watch",
                             "growth_z": round(z, 3), "relevance": 1.0, "pillar": "exam-prep"})
    for r in rows:
        r["score"] = round(0.4 * max(-2, min(3, r["growth_z"])) / 3 + 0.4 * r["relevance"]
                           + 0.2 * (near if r["pillar"] == "exam-prep" else 0), 4)
    rows.sort(key=lambda r: -r["score"])
    return {"date": last, "ranked_on": day.isoformat(), "relevance": method, "topics": rows[:10], "exams": exams[:5],
            "note": "Data for the strategist: ideas only, never facts. A topic is used only if a study tip fits it."}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Nadi trend radar")
    ap.add_argument("cmd", choices=["fetch", "rank"])
    ap.add_argument("--date")
    ap.add_argument("--no-embed", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="print, write nothing")
    a = ap.parse_args(argv)
    today = dt.date.fromisoformat(a.date) if a.date else dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date()
    try:
        with open(HISTORY, encoding="utf-8") as f:
            hist = json.load(f)
    except (OSError, ValueError):
        hist = {}
    if a.cmd == "fetch":
        got = fetch(today - dt.timedelta(days=1))
        got["_watch"] = watch_series(today - dt.timedelta(days=1), pillars().get("watch", {}))
        print(f"trends: fetched {', '.join(f'{k}={len(v)}' for k, v in got.items()) or 'nothing'}")
        hist = add_day(hist, today - dt.timedelta(days=1), got)
        if not a.dry_run:
            os.makedirs(OUT_DIR, exist_ok=True)
            with open(HISTORY, "w", encoding="utf-8") as f:
                json.dump(hist, f, ensure_ascii=False, separators=(",", ":"))
    res = rank(hist, today, use_embed=not a.no_embed)
    print(f"trends: {len(res['topics'])} on-pillar topics ({res['relevance']}); top: " +
          "; ".join(f"{t['topic']} ({t['source']}, score {t['score']}, z {t['growth_z']}, rel {t['relevance']})" for t in res["topics"][:10]))
    if not a.dry_run:
        with open(os.path.join(OUT_DIR, "trends.json"), "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
            f.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
