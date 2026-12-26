"""Finish a vertical Short: big word-by-word captions, an AI label and an end card.

Usage:
    python3 finish_short.py plan.json clip.mp4 out.mp4

plan.json:
    {"lines": [{"start": 0, "end": 3, "text": "Price up 20%, then down 20%."}, ...],
     "label": "AI-generated video",
     "end_card": ["Save this for your next mock", "Kalpa Labs"], "end_seconds": 3}

Each line's words are placed on the speech inside its window: ffmpeg's silencedetect
finds where the voice is, and the words share that span by length. Needs ffmpeg and Pillow.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONT = str(HERE.parents[1] / "design" / "fonts" / "anek-latin-latin-700-normal.woff")


def probe(path: str) -> tuple[int, int, float]:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:format=duration", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    s = j["streams"][0]
    return int(s["width"]), int(s["height"]), float(j["format"]["duration"])


def speech_spans(path: str) -> list[tuple[float, float]]:
    """Spans with sound above -32 dB, from ffmpeg silencedetect (voice sits over a quiet bed)."""
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af",
                          "silencedetect=noise=-32dB:d=0.25", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    _, _, dur = probe(path)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    spans, t = [], 0.0
    for s, e in zip(starts, ends + [dur] * (len(starts) - len(ends))):
        if s > t:
            spans.append((t, s))
        t = e
    if t < dur:
        spans.append((t, dur))
    return spans


def word_times(line: dict, spans: list[tuple[float, float]]) -> list[tuple[str, float, float]]:
    words = line["text"].replace("|", " ").split()
    a, b = line["start"], line["end"]
    inside = [(max(s, a), min(e, b)) for s, e in spans if e > a and s < b]
    lo = min((s for s, _ in inside), default=a)
    hi = max((e for _, e in inside), default=b)
    if hi - lo < 0.6:                      # no clear voice found: use the window
        lo, hi = a, b
    weights = [max(len(re.sub(r"\W", "", w)), 2) for w in words]
    total, t, out = sum(weights), lo, []
    for w, k in zip(words, weights):
        d = (hi - lo) * k / total
        out.append((w, t, t + d))
        t += d
    out[-1] = (out[-1][0], out[-1][1], max(out[-1][2], min(b, hi + 0.4)))
    return out


def groups_of(text: str) -> list[int]:
    """Group number of each word: groups are split by '|' in the plan, else 3 words each."""
    parts = [p.split() for p in text.split("|")] if "|" in text else None
    if not parts:
        n = len(text.split())
        return [i // 3 for i in range(n)]
    return [g for g, p in enumerate(parts) for _ in p]


def caption_png(words: list[str], hot: int, w: int, path: str, grp: list[int] | None = None) -> None:
    size = int(w * 0.10)
    font = ImageFont.truetype(FONT, size)
    img = Image.new("RGBA", (w, int(size * 3.4)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    grp = grp or [i // 3 for i in range(len(words))]
    group = [(i, x) for i, x in enumerate(words) if grp[i] == grp[hot]]  # the group being spoken
    rows, row = [], []
    for i, word in group:                 # wrap to the frame width
        trial = " ".join(x for _, x in row + [(i, word)])
        if row and d.textlength(trial, font=font) > w * 0.86:
            rows.append(row)
            row = []
        row.append((i, word))
    rows.append(row)
    y = 0
    for r in rows:
        line = " ".join(x for _, x in r)
        x = (w - d.textlength(line, font=font)) / 2
        for i, word in r:
            fill = (255, 214, 0, 255) if i == hot else (255, 255, 255, 255)
            d.text((x, y), word, font=font, fill=fill, stroke_width=max(3, size // 12),
                   stroke_fill=(0, 0, 0, 255))
            x += d.textlength(word + " ", font=font)
        y += int(size * 1.25)
    img.save(path)


def label_png(text: str, w: int, path: str) -> None:
    font = ImageFont.truetype(FONT, int(w * 0.03))
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    tw = int(d.textlength(text, font=font)) + 24
    img = Image.new("RGBA", (tw, int(w * 0.05)), (0, 0, 0, 140))
    ImageDraw.Draw(img).text((12, int(w * 0.008)), text, font=font, fill=(255, 255, 255, 235))
    img.save(path)


def end_png(lines: list[str], w: int, h: int, path: str) -> None:
    img = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(img)
    y = h * 0.40
    for i, text in enumerate(lines):
        font = ImageFont.truetype(FONT, int(w * (0.075 if i == 0 else 0.05)))
        tw = d.textlength(text, font=font)
        d.text(((w - tw) / 2, y), text, font=font, fill=(20, 32, 64) if i == 0 else (37, 99, 235))
        y += w * 0.12
    img.save(path)


def main(plan_path: str, clip: str, out: str) -> None:
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    w, h, dur = probe(clip)
    spans = speech_spans(clip)
    tmp = Path(tempfile.mkdtemp())
    inputs, chain, last, n = ["-i", clip], [], "[0:v]", 1
    for li, line in enumerate(plan["lines"]):
        timed = word_times(line, spans)
        words = [x for x, _, _ in timed]
        for wi, (_, a, b) in enumerate(timed):
            png = tmp / f"c{li}_{wi}.png"
            caption_png(words, wi, w, str(png), groups_of(line["text"]))
            inputs += ["-i", str(png)]
            nxt = f"[v{n}]"
            chain.append(f"{last}[{n}:v]overlay=(W-w)/2:H*0.64:enable='between(t,{a:.2f},{b:.2f})'{nxt}")
            last, n = nxt, n + 1
    label = tmp / "label.png"
    label_png(plan.get("label", "AI-generated video"), w, str(label))
    inputs += ["-i", str(label)]
    chain.append(f"{last}[{n}:v]overlay=W*0.04:H*0.04[vl]")
    end = tmp / "end.png"
    end_png(plan.get("end_card", []), w, h, str(end))
    es = float(plan.get("end_seconds", 3))
    body = tmp / "body.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(chain),
                    "-map", "[vl]", "-map", "0:a?", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
                    "-c:a", "aac", "-ar", "48000", "-ac", "2", str(body)], check=True)
    tail = tmp / "end.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", str(es), "-i", str(end),
                    "-f", "lavfi", "-t", str(es), "-i", "anullsrc=r=48000:cl=stereo",
                    "-vf", f"scale={w}:{h},fade=in:0:8", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
                    "-c:a", "aac", "-shortest", str(tail)], check=True)
    lst = tmp / "list.txt"
    lst.write_text(f"file '{body.as_posix()}'\nfile '{tail.as_posix()}'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", "-movflags", "+faststart", out], check=True)
    print(json.dumps({"out": out, "seconds": round(dur + es, 2), "lines": len(plan["lines"])}))


if __name__ == "__main__":
    main(*sys.argv[1:4])
