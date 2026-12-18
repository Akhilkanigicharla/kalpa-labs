#!/usr/bin/env python3
"""Nadi, the trend radar: what Indian learners are reading right now, ranked for Kalpa's content pillars (no model calls).

Signals (free, official, allowed; research in ../swarm/research/team-v3-2026-12-18.md):
- Wikimedia pageviews REST API, daily top articles of English, Telugu and Hindi Wikipedia (CC0 data; a descriptive
  User-Agent is required; one request per wiki per day).
- Kalpa's own fact-checked exam calendar (03-kits/engine/dist/exam-dates.json): confirmed dates only.
Not used: Google News RSS (terms: personal, non-commercial), Reddit (commercial use needs a contract), any scraping.

Score = 0.4 x growth (z-score of log views today vs the last 14 days) + 0.4 x pillar relevance + 0.2 x exam nearness
(exp(-days/30) for the nearest confirmed exam event of a pillar topic). Relevance uses the multilingual-e5-small embedding
model (MIT, Telugu + Hindi) when the workflow installed it, else character 3-gram cosine (stdlib).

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


def rank(history: dict, day: dt.date, pil: dict | None = None, use_embed: bool = True, exams_path: str = EXAMS,
         embed=None) -> dict:
    pil = pil or pillars()
    dates = sorted(history)
    if not dates:
        return {"date": day.isoformat(), "topics": [], "exams": exam_nearness(day, exams_path), "relevance": "none"}
    last, prev = dates[-1], dates[:-1][-14:]
    rows = []
    for wiki, arts in history[last].items():
        for title, views in arts:
            if blocked(title, pil.get("blocklist", [])):
                continue
            past = [dict(history[d].get(wiki, [])).get(title, 0) for d in prev]
            base = sum(math.log1p(v) for v in past) / len(past) if past else 0.0
            rows.append({"topic": title.replace("_", " "), "wiki": wiki, "views": views,
                         "growth": math.log1p(views) - base})
    if not rows:
        return {"date": last, "topics": [], "exams": exam_nearness(day, exams_path), "relevance": "none"}
    mu = sum(r["growth"] for r in rows) / len(rows)
    sd = math.sqrt(sum((r["growth"] - mu) ** 2 for r in rows) / len(rows)) or 1.0
    titles = [r["topic"] for r in rows]
    off = pil.get("off_topic", [])
    rel = relevance_embed(titles, pil["pillars"], off, embed) if use_embed else None
    method = "multilingual-e5-small" if rel else "char-3gram"
    rel = rel or relevance_ngrams(titles, pil["pillars"], off)
    exams = exam_nearness(day, exams_path)
    near = exams[0]["nearness"] if exams else 0.0
    for r, (sim, p, neg) in zip(rows, rel):
        r["growth_z"] = round((r["growth"] - mu) / sd, 3)
        r["relevance"], r["pillar"], r["off_topic"] = round(sim, 3), p, round(neg, 3)
        r["score"] = round(0.4 * max(-2, min(3, r["growth_z"])) / 3 + 0.4 * sim + 0.2 * (near if p == "exam-prep" else 0), 4)
        del r["growth"]
    # On-pillar = similar enough to a pillar AND closer to it than to every off-topic anchor.
    floor, margin = (0.84, 0.03) if method != "char-3gram" else (0.35, 0.0)  # tuned on the 18 Dec Wikimedia lists
    on = [r for r in rows if r["relevance"] >= floor and r["relevance"] > r["off_topic"] + margin]
    on.sort(key=lambda r: -r["score"])
    near = sorted((r for r in rows if r not in on), key=lambda r: r["off_topic"] - r["relevance"])[:15]
    return {"date": last, "ranked_on": day.isoformat(), "relevance": method, "topics": on[:10], "exams": exams[:5],
            "near_misses": [{k: r[k] for k in ("topic", "relevance", "off_topic")} for r in near],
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
        print(f"trends: fetched {', '.join(f'{k}={len(v)}' for k, v in got.items()) or 'nothing'}")
        hist = add_day(hist, today - dt.timedelta(days=1), got)
        if not a.dry_run:
            os.makedirs(OUT_DIR, exist_ok=True)
            with open(HISTORY, "w", encoding="utf-8") as f:
                json.dump(hist, f, ensure_ascii=False, separators=(",", ":"))
    res = rank(hist, today, use_embed=not a.no_embed)
    print(f"trends: {len(res['topics'])} on-pillar topics ({res['relevance']}); top: " +
          "; ".join(f"{t['topic']} (score {t['score']}, pillar {t['relevance']} vs off-topic {t['off_topic']})" for t in res["topics"][:10]))
    if a.dry_run:
        print("trends: near misses (tuning aid): " + "; ".join(f"{t['topic']} ({t['relevance']} vs {t['off_topic']})" for t in res.get("near_misses", [])))
    else:
        with open(os.path.join(OUT_DIR, "trends.json"), "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
            f.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
