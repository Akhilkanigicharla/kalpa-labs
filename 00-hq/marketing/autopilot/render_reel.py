#!/usr/bin/env python3
"""Render Natya reel scripts (00-hq/knowledge/*-reel*.md) into 1080x1920 MP4 Reels/Shorts.

Free tools only: Pillow (slide cards) + edge-tts (optional Indian-English voiceover, silent
fallback offline) + ffmpeg (H.264/AAC MP4). No paid APIs, no manual recording.

  python3 00-hq/marketing/autopilot/render_reel.py <script.md> -o <out.mp4> [--no-tts]
"""
from __future__ import annotations

import argparse
import asyncio
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap

SCENE_RE = re.compile(
    r"^SCENE\s+(\d+)\s*\((\d+)\s*-\s*(\d+)s\)\s*:\s*SAY:\s*(.*?)\s*\|\s*SHOW:\s*(.+)$",
    re.I,
)
CAPTION_RE = re.compile(r"^CAPTION:\s*(.+)$", re.I)
ON_SCREEN_RE = re.compile(r'On-screen text:\s*"([^"]+)"|Text\s+"([^"]+)"', re.I)

BG_HEX = (15, 20, 25)
CARD_HEX = (24, 32, 42)
ACCENT_HEX = (245, 158, 11)
FG_HEX = (244, 246, 248)
MUTED_HEX = (160, 174, 192)
W, H = 1080, 1920


def parse_reel(text: str) -> tuple[list[dict], str]:
    """Parse SCENE lines and CAPTION from a Natya reel markdown script."""
    scenes: list[dict] = []
    caption = ""
    for raw in text.splitlines():
        line = raw.strip()
        m = SCENE_RE.match(line)
        if m:
            num, start, end, say, show = m.groups()
            dur = max(2, int(end) - int(start))
            om = ON_SCREEN_RE.search(show)
            headline = (om.group(1) or om.group(2)) if om else say
            scenes.append({
                "num": int(num),
                "start": int(start),
                "end": int(end),
                "dur": dur,
                "say": say.strip(),
                "show": show.strip(),
                "headline": headline.strip(),
            })
            continue
        cm = CAPTION_RE.match(line)
        if cm:
            caption = cm.group(1).strip()
    return scenes, caption


def _load_font(size: int, bold: bool = False):
    from PIL import ImageFont
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for path in candidates:
        if pathlib.Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def render_card(scene: dict, idx: int, total: int, out_png: pathlib.Path, brand: str = "Kalpa Labs") -> None:
    """Draw one 1080x1920 vertical slide card for a scene."""
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (W, H), BG_HEX)
    draw = ImageDraw.Draw(img)

    # Top brand pill + scene progress bar
    f_badge = _load_font(36, bold=True)
    f_head = _load_font(68, bold=True)
    f_body = _load_font(42, bold=False)
    f_foot = _load_font(34, bold=True)

    draw.rounded_rectangle([(80, 120), (420, 192)], radius=36, fill=ACCENT_HEX)
    draw.text((112, 134), f"{brand.upper()}  {idx}/{total}", fill=(15, 20, 25), font=f_badge)

    # Progress track
    draw.rounded_rectangle([(80, 232), (W - 80, 246)], radius=7, fill=CARD_HEX)
    prog_w = int((W - 160) * (idx / max(1, total)))
    draw.rounded_rectangle([(80, 232), (80 + prog_w, 246)], radius=7, fill=ACCENT_HEX)

    # Main card
    draw.rounded_rectangle([(64, 340), (W - 64, 1460)], radius=40, fill=CARD_HEX, outline=ACCENT_HEX, width=3)

    head_lines = textwrap.wrap(scene["headline"], width=20)[:6]
    y = 430
    for ln in head_lines:
        draw.text((120, y), ln, fill=FG_HEX, font=f_head)
        y += 92

    say_lines = textwrap.wrap(scene["say"], width=34)[:7]
    y = max(y + 60, 960)
    for ln in say_lines:
        draw.text((120, y), ln, fill=MUTED_HEX, font=f_body)
        y += 60

    # Footer CTA
    draw.rounded_rectangle([(80, 1580), (W - 80, 1710)], radius=28, fill=ACCENT_HEX)
    draw.text((140, 1622), "kalpalabs.dpdns.org  •  Free Tools", fill=(15, 20, 25), font=f_foot)
    img.save(out_png, format="PNG")


async def _tts_async(text: str, out_mp3: pathlib.Path, voice: str) -> None:
    import edge_tts
    comm = edge_tts.Communicate(text, voice)
    await comm.save(str(out_mp3))


def synth_audio(text: str, out_mp3: pathlib.Path, dur: int, voice: str, use_tts: bool) -> pathlib.Path | None:
    """Create scene voiceover via edge-tts, returning None on offline/missing edge-tts."""
    if not use_tts:
        return None
    try:
        asyncio.run(_tts_async(text, out_mp3, voice))
        return out_mp3 if out_mp3.exists() and out_mp3.stat().st_size > 0 else None
    except Exception:
        return None


def _probe_duration(media: pathlib.Path) -> float:
    if not shutil.which("ffprobe"):
        return 0.0
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(media)],
        capture_output=True, text=True, check=False,
    )
    try:
        return float(res.stdout.strip())
    except ValueError:
        return 0.0


def build_video(script_path: pathlib.Path, out_mp4: pathlib.Path, use_tts: bool = True, voice: str = "en-IN-NeerjaNeural") -> pathlib.Path:
    """Render a Natya reel markdown script into a 1080x1920 MP4."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg not found on PATH")
    text = script_path.read_text(encoding="utf-8")
    scenes, _ = parse_reel(text)
    if not scenes:
        raise ValueError(f"No SCENE lines found in {script_path}")

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        td = pathlib.Path(tmp)
        clips: list[pathlib.Path] = []
        for idx, sc in enumerate(scenes, 1):
            png = td / f"s{idx:02d}.png"
            mp3 = td / f"s{idx:02d}.mp3"
            clip = td / f"s{idx:02d}.mp4"
            render_card(sc, idx, len(scenes), png)
            audio = synth_audio(sc["say"], mp3, sc["dur"], voice, use_tts)
            dur = max(float(sc["dur"]), _probe_duration(audio) + 0.4) if audio else float(sc["dur"])
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", f"{dur:.2f}", "-i", str(png)]
            if audio:
                cmd += ["-i", str(audio)]
            else:
                cmd += ["-f", "lavfi", "-t", f"{dur:.2f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
            cmd += [
                "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p",
                "-r", "30", "-c:a", "aac", "-b:a", "128k", "-shortest", str(clip),
            ]
            subprocess.run(cmd, check=True)
            clips.append(clip)

        concat_txt = td / "list.txt"
        concat_txt.write_text("\n".join(f"file '{c.as_posix()}'" for c in clips) + "\n", encoding="utf-8")
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
             "-c", "copy", "-movflags", "+faststart", str(out_mp4)],
            check=True,
        )
    return out_mp4


REEL_SCRIPTS = (
    "M-b4-tab-lifeboat-2026w52-reel.md",
    "M-b3-tracker-2026w52-reel.md",
    "M-b8-map-story-launch-reel-r3.md",
    "M-b8-pinveil-launch-reel-r3.md",
)


def render_missing_reels(root: pathlib.Path, media_dir: pathlib.Path) -> list[str]:
    """Render any missing product Reel MP4s into media_dir/reels/ using ffmpeg + Pillow."""
    if not shutil.which("ffmpeg"):
        return []
    out_dir = media_dir / "reels"
    made: list[str] = []
    for name in REEL_SCRIPTS:
        src = root / "00-hq" / "knowledge" / name
        dst = out_dir / f"{src.stem}.mp4"
        if src.exists() and not dst.exists():
            try:
                build_video(src, dst, use_tts=True)
                made.append(dst.name)
            except Exception as exc:  # noqa: BLE001
                print(f"reel render skipped {name}: {type(exc).__name__}: {exc}")
    return made


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Render Natya reel script to 1080x1920 MP4.")
    ap.add_argument("script", type=pathlib.Path)
    ap.add_argument("-o", "--out", type=pathlib.Path, required=True)
    ap.add_argument("--no-tts", action="store_true", help="Use silent audio track instead of edge-tts")
    ap.add_argument("--voice", default="en-IN-NeerjaNeural")
    args = ap.parse_args(argv)
    build_video(args.script, args.out, use_tts=not args.no_tts, voice=args.voice)
    print(f"Rendered {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
