"""YouTube helper for the Social Team: rule checks from the MIT youtube-agent-skill (00-hq/vendor/youtube-agent).

The writing (script, title ideas, SEO text, comment replies) goes to free models through n8n (DELEGATE.md);
this file does the parts that must be exact and cost nothing: chapter lists YouTube will accept, title length
checks, and a description with chapters, the business CTA and an ad disclosure when needed.

    python3 -m social.youtube chapters segments.json     # [{"start": 0.0, "text": "..."}...] from faster-whisper
    python3 -m social.youtube title "3 BHK walkthrough in Kondapur | price, parking, sunlight"
    python3 -m social.youtube shorts segments.json price parking   # best 15-58 s windows + ffmpeg 9:16 commands
    python3 -m social.youtube retention studio.csv 120             # biggest drops in a Studio retention export
    python3 -m social.youtube upload tour.mp4 meta.json [--live]   # dry run unless --live and KL_YT_GO=go
"""
from __future__ import annotations

import csv
import io
import json
import os
import pathlib
import sys
import urllib.parse
import urllib.request

TITLE_MAX, DESKTOP_CUT, MOBILE_CUT = 100, 60, 40  # YouTube hard limit; search and home-feed truncation (yt-package)
DESC_MAX, TAGS_MAX = 5000, 500  # YouTube limits for description and all tags together
MIN_CHAPTERS, MIN_CHAPTER_S = 3, 10  # YouTube rules (yt-chapters): >= 3 chapters, first at 00:00, each >= 10 s


def stamp(sec: float) -> str:
    s = int(sec)
    h, m, s = s // 3600, s % 3600 // 60, s % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def validate_chapters(chapters: list[tuple[float, str]], duration: float) -> list[str]:
    """Problems that would make YouTube ignore the chapters. Empty list = valid."""
    errs = []
    if len(chapters) < MIN_CHAPTERS:
        errs.append(f"need at least {MIN_CHAPTERS} chapters, have {len(chapters)}")
    if chapters and chapters[0][0] != 0:
        errs.append("first chapter must start at 00:00")
    ends = [c[0] for c in chapters[1:]] + [duration]
    for (start, title), end in zip(chapters, ends):
        if end - start < MIN_CHAPTER_S:
            errs.append(f"'{title}' at {stamp(start)} is shorter than {MIN_CHAPTER_S} s")
        if not title.strip():
            errs.append(f"chapter at {stamp(start)} has no title")
    return errs


def chapters_from(segments: list[dict], duration: float, every: float = 60.0) -> list[tuple[float, str]]:
    """Rough chapters from transcript segments: a new chapter at the first segment after each `every` seconds,
    titled with its first words. A person (or the n8n writer) renames them; the timing is already valid."""
    out: list[tuple[float, str]] = []
    for seg in sorted(segments, key=lambda s: s["start"]):
        start = 0.0 if not out else float(seg["start"])
        if out and (start - out[-1][0] < every or duration - start < MIN_CHAPTER_S):
            continue
        words = " ".join(str(seg.get("text", "")).split()[:6]).strip(" .,") or "Part"
        out.append((start, words[:1].upper() + words[1:]))
    return out


def chapter_text(chapters: list[tuple[float, str]]) -> str:
    return "\n".join(f"{stamp(s)} {t}" for s, t in chapters)


def title_check(title: str) -> dict:
    t = title.strip()
    return {"chars": len(t), "ok": 0 < len(t) <= TITLE_MAX,
            "desktop_cut": t[:DESKTOP_CUT] if len(t) > DESKTOP_CUT else "",
            "mobile_cut": t[:MOBILE_CUT] if len(t) > MOBILE_CUT else ""}


def tags_fit(tags: list[str]) -> list[str]:
    """Keep tags in order until the 500-character total is reached (YouTube counts commas between them)."""
    kept, total = [], 0
    for tag in (t.strip() for t in tags):
        if not tag:
            continue
        extra = len(tag) + (2 if " " in tag else 0) + (1 if kept else 0)  # multi-word tags are counted with quotes
        if total + extra > TAGS_MAX:
            break
        kept.append(tag)
        total += extra
    return kept


def description(cfg: dict, summary: str, chapters: list[tuple[float, str]] | None = None,
                paid: bool = False, affiliate: bool = False) -> str:
    """Description: summary, chapters, how to reach the business, and ASCI disclosure when paid/affiliate."""
    parts = []
    if paid or affiliate:  # ASCI: disclosure up front, where it is seen before "show more"
        parts.append("#ad · Paid partnership" if paid else "Affiliate links below: we may earn a commission.")
    parts.append(summary.strip())
    if chapters:
        parts.append(chapter_text(chapters))
    reach = cfg["cta"]["url"] if cfg.get("cta") else f"WhatsApp {cfg.get('phone', '')}"
    parts.append(f"{cfg.get('business', '')} · {reach}".strip(" ·"))
    return "\n\n".join(p for p in parts if p)[:DESC_MAX]


# --- A102: upload (dry run by default), Shorts cut by transcript, Studio retention CSV ---
# Facts checked 4 Dec 2026 (developers.google.com videos/insert + determine_quota_cost; socialync.io 2026 guide):
# videos.insert = 1 unit in its own "Video Uploads" bucket of 100 calls/day; privacyStatus defaults to PUBLIC
# when unset, so we always send it; unverified projects are not forced to private.
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
TOKEN_URL = "https://oauth2.googleapis.com/token"
TIMEOUT_S, CHUNK_TIMEOUT_S = 20, 600
SHORT_MIN, SHORT_MAX = 15, 58


def video_body(title: str, desc: str, tags: list[str], privacy: str = "private", lang: str = "en",
               category: str = "22", allow_public: bool = False) -> dict:
    """videos.insert body. Private unless told; 'public' needs allow_public (Akhil's go for that video)."""
    t = (title or "").strip()
    if not 0 < len(t) <= TITLE_MAX or "<" in t or ">" in t:
        raise ValueError("title must be 1-100 characters with no < or >")
    if privacy not in ("private", "unlisted", "public") or (privacy == "public" and not allow_public):
        raise ValueError("privacy must be private or unlisted ('public' needs allow_public)")
    d = (desc or "").replace("<", "‹").replace(">", "›")[:DESC_MAX]
    return {"snippet": {"title": t, "description": d, "tags": tags_fit(tags), "categoryId": category,
                        "defaultLanguage": lang, "defaultAudioLanguage": lang},
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}}


def _token(opener) -> str:
    try:
        sec = json.loads(os.environ.get("YT_OAUTH_JSON", ""))
        form = {"client_id": sec["client_id"], "client_secret": sec["client_secret"],
                "refresh_token": sec["refresh_token"], "grant_type": "refresh_token"}
    except (ValueError, KeyError, TypeError):
        raise ValueError("YT_OAUTH_JSON secret missing or not JSON with client_id, client_secret, refresh_token") from None
    req = urllib.request.Request(TOKEN_URL, urllib.parse.urlencode(form).encode(), method="POST")
    with opener(req, timeout=TIMEOUT_S) as r:
        return json.loads(r.read())["access_token"]


def upload(path, body: dict, live: bool = False, opener=None) -> dict:
    """Dry run (default): returns the plan, no network. live=True also needs env KL_YT_GO=go (Akhil's go)."""
    p = pathlib.Path(path)
    if not p.is_file():
        raise FileNotFoundError(str(p))
    size = p.stat().st_size
    if not live:
        return {"dry_run": True, "file": p.name, "bytes": size, "body": body,
                "quota": "1 call of 100/day (Video Uploads bucket)"}
    if os.environ.get("KL_YT_GO") != "go":
        raise PermissionError("live upload needs Akhil's go (KL_YT_GO=go)")
    opener = opener or urllib.request.urlopen
    auth = {"Authorization": "Bearer " + _token(opener)}
    q = urllib.parse.urlencode({"uploadType": "resumable", "part": "snippet,status"})
    start = urllib.request.Request(f"{UPLOAD_URL}?{q}", json.dumps(body).encode(), method="POST", headers={
        **auth, "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Type": "video/*", "X-Upload-Content-Length": str(size)})
    with opener(start, timeout=TIMEOUT_S) as r:
        session = r.headers.get("Location")
    if not session:
        raise RuntimeError("YouTube gave no upload session")
    put = urllib.request.Request(session, p.read_bytes(), method="PUT",
                                 headers={**auth, "Content-Type": "video/*"})
    with opener(put, timeout=CHUNK_TIMEOUT_S) as r:
        out = json.loads(r.read())
    return {"id": out["id"], "privacy": out.get("status", {}).get("privacyStatus", ""),
            "url": f"https://youtu.be/{out['id']}"}


def shorts_from(segments: list[dict], duration: float, keywords=(), n: int = 3,
                min_len: float = SHORT_MIN, max_len: float = SHORT_MAX) -> list[dict]:
    """Best non-overlapping windows (segment boundaries, min_len..max_len s) by keyword hits, then words/s."""
    segs = sorted((s for s in segments if "start" in s), key=lambda s: s["start"])
    kws = [k.lower() for k in keywords if k]
    cands = []
    for i, first in enumerate(segs):
        st = float(first["start"])
        words = hits = 0
        for seg in segs[i:]:
            end = float(seg.get("end", seg["start"]))
            if end - st > max_len or end > duration:
                break
            text = str(seg.get("text", "")).lower()
            words += len(text.split())
            hits += sum(text.count(k) for k in kws)
            if end - st >= min_len:
                cands.append((hits, words / (end - st), st, end))
    picked: list[tuple] = []
    for c in sorted(cands, key=lambda c: (-c[0], -c[1], c[2])):
        if all(c[3] <= q[2] or c[2] >= q[3] for q in picked):
            picked.append(c)
        if len(picked) == n:
            break
    return [{"start": c[2], "end": c[3], "hits": c[0], "title_hint": stamp(c[2])} for c in sorted(picked, key=lambda c: c[2])]


def ffmpeg_cut(src, start: float, end: float, out) -> list[str]:
    """ffmpeg command for a 9:16 1080x1920 Short (centre crop) from start to end."""
    return ["ffmpeg", "-y", "-ss", f"{start:.3f}", "-i", str(src), "-t", f"{end - start:.3f}",
            "-vf", "crop=ih*9/16:ih,scale=1080:1920", "-c:v", "libx264", "-preset", "veryfast",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", str(out)]


def retention(csv_text: str, duration: float = 0.0, top: int = 3) -> dict:
    """Read a Studio audience-retention CSV export: position column + retention column (percent or 0-1)."""
    rows = list(csv.reader(io.StringIO((csv_text or "").lstrip("﻿"))))
    if len(rows) < 3 or len(rows[0]) < 2:
        return {"error": "not a retention CSV (need a header and 2+ rows)"}
    head = [h.lower() for h in rows[0]]
    pos = next((i for i, h in enumerate(head) if "position" in h), 0)
    ret = next((i for i, h in enumerate(head) if "absolute" in h), None)
    ret = ret if ret is not None else next((i for i, h in enumerate(head) if "retention" in h and i != pos), None)
    if ret is None:
        return {"error": "no audience retention column"}
    pts = []
    for r in rows[1:]:
        try:
            pts.append((float(r[pos]), float(r[ret])))
        except (ValueError, IndexError):
            continue
    if len(pts) < 2:
        return {"error": "no numeric rows"}
    if max(x for x, _ in pts) <= 1:
        pts = [(x * 100, y) for x, y in pts]
    if max(y for _, y in pts) <= 1.5:
        pts = [(x, y * 100) for x, y in pts]
    drops = sorted(({"at_pct": round(b[0]), "lost": round(a[1] - b[1], 1)} for a, b in zip(pts, pts[1:])),
                   key=lambda d: -d["lost"])[:top]
    for d in drops:
        d["at"] = stamp(duration * d["at_pct"] / 100) if duration else f"{d['at_pct']}%"
    worst = drops[0]["at"] if drops else ""
    return {"points": len(pts), "start": round(pts[0][1], 1), "end": round(pts[-1][1], 1), "drops": drops,
            "advice": f"Biggest drop at {worst}: shorten or move the strongest shot before it." if worst else ""}


def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    if a[:1] == ["chapters"] and len(a) == 2:
        segs = json.loads(open(a[1], encoding="utf-8").read())
        dur = max(float(s.get("end", s["start"])) for s in segs)
        ch = chapters_from(segs, dur)
        print(chapter_text(ch))
        for e in validate_chapters(ch, dur):
            print("!", e)
        return 0
    if a[:1] == ["title"] and len(a) == 2:
        print(json.dumps(title_check(a[1]), ensure_ascii=False))
        return 0
    if a[:1] == ["shorts"] and len(a) >= 2:
        segs = json.loads(open(a[1], encoding="utf-8").read())
        dur = max(float(s.get("end", s["start"])) for s in segs) if segs else 0
        for i, w in enumerate(shorts_from(segs, dur, a[2:]), 1):
            print(json.dumps(w), " ".join(ffmpeg_cut("in.mp4", w["start"], w["end"], f"short{i}.mp4")))
        return 0
    if a[:1] == ["retention"] and len(a) in (2, 3):
        txt = open(a[1], encoding="utf-8-sig").read()
        print(json.dumps(retention(txt, float(a[2]) if len(a) == 3 else 0), ensure_ascii=False))
        return 0
    if a[:1] == ["upload"] and len(a) >= 3:
        m = json.loads(open(a[2], encoding="utf-8").read())
        body = video_body(m["title"], m.get("description", ""), m.get("tags", []), m.get("privacy", "private"),
                          m.get("lang", "en"))
        print(json.dumps(upload(a[1], body, live="--live" in a), ensure_ascii=False))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
