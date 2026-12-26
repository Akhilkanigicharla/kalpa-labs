"""Kalpa Studio: turns the marketing swarm's legal-cleared carousel and reel scripts into real files.

Akhil, 22 Dec 2026: agents should "create videos and posts and run campaigns ... using different open source options".
The swarm (00-hq/marketing/swarm) already writes the words: Chitra's carousel script (SLIDE lines) and Natya's reel script
(SCENE lines), and legal reads them in the pack. Until now nothing turned them into pictures or a video. Studio does that
with free, open-source tools only, and never changes a word that legal read:

  carousel  SLIDE lines  -> 1080x1350 PNG slides (Pillow, Noto fonts OFL) + alt.json with each slide's alt text
  reel      SCENE lines  -> 1080x1920 MP4 (Pillow cards, FFmpeg slow zoom) with an English voice from Kokoro-82M
                            (hexgrad, Apache-2.0, CPU) when it is installed, else a silent track; captions are drawn in
  check     ffprobe: size, length, audio stream, every slide present

Why these tools (stars and licences checked with GitHub's API on 22 Dec 2026, see README): MoneyPrinterTurbo (150k, MIT) and
HyperFrames (112k, Apache-2.0) are the best known generators, but MoneyPrinterTurbo pulls stock clips from Pexels (a key, and
footage that does not show our product) and HyperFrames is already used for BotBhai's own templates. For a script that is only
words, Pillow + FFmpeg is the smallest thing that gives the same frames on every run with no key and no network.

    python3 00-hq/studio/studio.py carousel --pack PACK.md --out out/carousel
    python3 00-hq/studio/studio.py reel --pack PACK.md --out out/reel.mp4 [--voice kokoro|none]
    python3 00-hq/studio/studio.py check --path out/reel.mp4
Nothing here posts anything. Files go to the approve-or-skip queue; a post needs Akhil's tap.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import wave

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FONT_DIR = os.path.join(ROOT, "08-microapps", "chart-story", "skill", "chart-story", "assets", "fonts")  # Noto, OFL
FONTS = {"latin": "NotoSans-Bold.ttf", "te": "NotoSansTelugu-Bold.ttf", "hi": "NotoSansDevanagari-Bold.ttf"}
# Kalpa site palette (00-hq/site CSS: --bg #F2EEE3, --accent #2F6A3A, dark #0F1912)
CREAM, GREEN, DARK, WHITE = (242, 238, 227), (47, 106, 58), (15, 25, 18), (255, 255, 255)
FEED, STORY = (1080, 1350), (1080, 1920)
URL = re.compile(r"https?://\S+|\b[a-z0-9-]+(?:\.[a-z0-9-]+)+/\S*", re.I)
FPS = 30


# ---------- reading the pack ----------
def section(md: str, name: str) -> str:
    """Text of one '## NAME (Agent)' section of a marketing pack."""
    m = re.search(rf"^## {name}\b.*?$(.*?)(?=^## |\Z)", md, re.M | re.S)
    return m.group(1) if m else ""


def slides(md: str) -> list[dict]:
    out = []
    for n, text, alt in re.findall(r"^SLIDE (\d+):\s*(.*?)\s*(?:\|\s*ALT:\s*(.*))?$", section(md, "CAROUSEL"), re.M):
        out.append({"n": int(n), "text": text.strip(), "alt": (alt or text).strip()})
    return sorted(out, key=lambda s: s["n"])


def scenes(md: str) -> list[dict]:
    out = []
    pat = r"^SCENE (\d+)\s*\((\d+)-(\d+)s\):\s*SAY:\s*(.*?)\s*\|\s*SHOW:\s*(.*)$"
    for n, a, b, say, show in re.findall(pat, section(md, "REEL"), re.M):
        out.append({"n": int(n), "start": int(a), "end": int(b), "say": say.strip(), "show": show.strip()})
    return sorted(out, key=lambda s: s["n"])


def caption(md: str, name: str) -> str:
    m = re.search(r"^CAPTION:\s*(.*?)(?=^\s*$|\Z)", section(md, name), re.M | re.S)
    return m.group(1).strip() if m else ""


# ---------- drawing ----------
def script_of(text: str) -> str:
    if re.search(r"[\u0C00-\u0C7F]", text):
        return "te"
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    return "latin"


def font(text: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(os.path.join(FONT_DIR, FONTS[script_of(text)]), size)


def wrap(draw, text, f, box_w):
    """Greedy wrap by real pixel width (works for Latin, Telugu and Devanagari)."""
    lines = []
    for para in text.split("\n"):
        line = ""
        for word in para.split():
            trial = f"{line} {word}".strip()
            if draw.textlength(trial, font=f) <= box_w or not line:
                line = trial
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return lines


def fit(draw, text, box_w, box_h, big, small):
    """Largest font size (big..small) whose wrapped text fits the box; returns (font, lines, line_height)."""
    for size in range(big, small - 1, -4):
        f = font(text, size)
        lines, lh = wrap(draw, text, f, box_w), int(size * 1.28)
        if len(lines) * lh <= box_h and all(draw.textlength(l, font=f) <= box_w for l in lines):
            return f, lines, lh
    f = font(text, small)
    return f, wrap(draw, text, f, box_w), int(small * 1.28)


def card(size, text, *, kicker="", footer="", link="", dark=False, step=None) -> Image.Image:
    """One slide or reel frame. step=(i, n) draws progress dots; the first slide says Swipe."""
    w, h = size
    bg, ink, acc = (DARK, WHITE, (143, 203, 140)) if dark else (CREAM, DARK, GREEN)
    im = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(im)
    pad = 96
    d.ellipse([w - 420, -260, w + 260, 420], fill=tuple((a + b) // 2 for a, b in zip(bg, acc)))  # soft corner shape
    d.rectangle([pad, 150, pad + 120, 162], fill=acc)
    if kicker:
        d.text((pad, 76), kicker, font=font(kicker, 42), fill=acc)
    top, bottom = 210, h - (360 if link else 240)
    f, lines, lh = fit(d, text, w - 2 * pad, bottom - top, 104 if h > 1500 else 88, 44)
    y = top + max(0, (bottom - top - len(lines) * lh) // 2)
    for line in lines:
        d.text((pad, y), line, font=f, fill=ink)
        y += lh
    if link:
        lf, ll, llh = fit(d, link, w - 2 * pad - 40, 120, 46, 28)
        box_w = max(d.textlength(l, font=lf) for l in ll) + 60
        d.rounded_rectangle([pad - 4, h - 350, pad - 4 + box_w, h - 350 + len(ll) * llh + 44], 28, fill=acc)
        yy = h - 328
        for line in ll:
            d.text((pad + 26, yy), line, font=lf, fill=bg)
            yy += llh
    d.text((pad, h - 120), footer or "Kalpa Labs", font=font("Kalpa Labs", 38), fill=acc)
    if step:
        i, n = step
        x0 = w - pad - n * 34
        for k in range(n):
            r = 9 if k == i else 6
            cx = x0 + k * 34
            d.ellipse([cx - r, h - 98 - r, cx + r, h - 98 + r], fill=acc if k == i else tuple((a * 2 + b) // 3 for a, b in zip(bg, ink)))
        if i == 0 and n > 1:
            sw = "Swipe »"
            d.text((x0 - d.textlength(sw, font=font(sw, 34)) - 30, h - 120), sw, font=font(sw, 34), fill=acc)
    return im


def split_link(text: str) -> tuple[str, str]:
    m = URL.search(text)
    if not m:
        return text, ""
    rest = (text[:m.start()] + text[m.end():]).strip(" .:")
    return rest or text, m.group(0).rstrip(".,)")


# ---------- carousel ----------
def make_carousel(md: str, out: str) -> dict:
    items = slides(md)
    if not items:
        raise SystemExit("no SLIDE lines in the pack's CAROUSEL section")
    os.makedirs(out, exist_ok=True)
    files = []
    for i, s in enumerate(items):
        body, link = split_link(s["text"])
        im = card(FEED, body, kicker=f"{i + 1}/{len(items)}", link=link, dark=(i == 0), step=(i, len(items)))
        path = os.path.join(out, f"slide-{i + 1:02d}.png")
        im.save(path, optimize=True)
        files.append({"file": os.path.basename(path), "alt": s["alt"], "text": s["text"]})
    meta = {"kind": "carousel", "slides": files, "caption": caption(md, "CAROUSEL")}
    with open(os.path.join(out, "alt.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    return meta


# ---------- reel ----------
def run(cmd: list[str], timeout=600):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if p.returncode:
        raise RuntimeError(f"{cmd[0]} failed: {p.stderr[-600:]}")
    return p.stdout


def wav_seconds(path: str) -> float:
    with wave.open(path) as w:
        return w.getnframes() / float(w.getframerate())


def voice_kokoro(text: str, path: str, voice="af_heart") -> bool:
    """English voice with Kokoro-82M (Apache-2.0). Returns False when Kokoro is not installed (tests, offline)."""
    try:
        import numpy as np
        import soundfile as sf
        from kokoro import KPipeline
    except ImportError:
        return False
    global _PIPE
    if "_PIPE" not in globals():
        _PIPE = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
    parts = [a for _, _, a in _PIPE(text, voice=voice, speed=1.0)]
    if not parts:
        return False
    sf.write(path, np.concatenate([p.numpy() if hasattr(p, "numpy") else p for p in parts]), 24000)
    return True


def silence(path: str, seconds: float):
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{seconds:.2f}", path])


def make_reel(md: str, out: str, voice="kokoro") -> dict:
    items = scenes(md)
    if not items:
        raise SystemExit("no SCENE lines in the pack's REEL section")
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is needed for the reel")
    tmp = tempfile.mkdtemp(prefix="reel-")
    parts, voiced = [], 0
    for i, s in enumerate(items):
        body, link = split_link(s["say"])
        png = os.path.join(tmp, f"s{i}.png")
        card(STORY, body, kicker="Kalpa Labs" if i == 0 else "", link=link, dark=(i % 2 == 0)).save(png)
        wav = os.path.join(tmp, f"s{i}.wav")
        spoken = URL.sub(lambda m: m.group(0).split("/")[0].replace(".", " dot "), s["say"])
        has_voice = voice == "kokoro" and script_of(s["say"]) == "latin" and voice_kokoro(spoken, wav)
        voiced += has_voice
        window = max(2.0, float(s["end"] - s["start"]))
        secs = max(2.5, (wav_seconds(wav) + 0.6) if has_voice else min(window, 6.0))
        if not has_voice:
            silence(wav, secs)
        mp4 = os.path.join(tmp, f"s{i}.mp4")
        frames = int(secs * FPS)
        run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", png, "-i", wav,
             "-filter_complex", f"[0:v]scale=1188:2112,zoompan=z='min(1+0.0006*on,1.08)':d={frames}:s=1080x1920:fps={FPS},"
                                f"fade=t=in:st=0:d=0.25,format=yuv420p[v];[1:a]apad,atrim=0:{secs:.2f}[a]",
             "-map", "[v]", "-map", "[a]", "-t", f"{secs:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
             "-c:a", "aac", "-b:a", "128k", "-ar", "44100", mp4])
        parts.append(mp4)
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{p}'\n" for p in parts)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
         "-movflags", "+faststart", out])
    shutil.rmtree(tmp, ignore_errors=True)
    meta = {"kind": "reel", "file": os.path.basename(out), "scenes": len(items), "voiced_scenes": voiced,
            "voice": "Kokoro-82M af_heart" if voiced else "none (captions only)", "caption": caption(md, "REEL")}
    with open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    return meta


# ---------- checks ----------
def probe(path: str) -> dict:
    out = run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration",
               "-of", "json", path])
    return json.loads(out)


def check(path: str) -> list[str]:
    """Problems with a made file (empty list = fine)."""
    bad = []
    if os.path.isdir(path):
        meta = json.load(open(os.path.join(path, "alt.json"), encoding="utf-8"))
        for s in meta["slides"]:
            p = os.path.join(path, s["file"])
            if not os.path.exists(p):
                bad.append(f"missing {s['file']}")
                continue
            if Image.open(p).size != FEED:
                bad.append(f"{s['file']} is not 1080x1350")
            if not s["alt"]:
                bad.append(f"{s['file']} has no alt text")
        return bad
    info = probe(path)
    v = [s for s in info["streams"] if s["codec_type"] == "video"]
    a = [s for s in info["streams"] if s["codec_type"] == "audio"]
    dur = float(info["format"].get("duration", 0))
    if not v or (v[0]["width"], v[0]["height"]) != STORY:
        bad.append("video is not 1080x1920")
    if not a:
        bad.append("no audio track (YouTube Shorts and Reels expect one)")
    if not 5 <= dur <= 90:
        bad.append(f"length {dur:.1f}s is outside 5-90s")
    return bad


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("carousel"); c.add_argument("--pack", required=True); c.add_argument("--out", required=True)
    r = sub.add_parser("reel"); r.add_argument("--pack", required=True); r.add_argument("--out", required=True)
    r.add_argument("--voice", choices=["kokoro", "none"], default="kokoro")
    k = sub.add_parser("check"); k.add_argument("--path", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "check":
        bad = check(a.path)
        print("\n".join(bad) or "ok")
        return 1 if bad else 0
    md = open(a.pack, encoding="utf-8").read()
    meta = make_carousel(md, a.out) if a.cmd == "carousel" else make_reel(md, a.out, a.voice)
    print(json.dumps(meta, ensure_ascii=False)[:600])
    return 0


if __name__ == "__main__":
    sys.exit(main())
