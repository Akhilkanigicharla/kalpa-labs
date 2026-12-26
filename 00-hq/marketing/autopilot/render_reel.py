#!/usr/bin/env python3
"""Render Natya reel scripts (00-hq/knowledge/*-reel*.md) into 1080x1920 MP4 Reels/Shorts.

Free tools only: Pillow (gradient studio cards + real product screenshots) + edge-tts
(Indian-English voiceover) + ffmpeg (Ken Burns motion, fades, H.264/AAC MP4).

  python3 00-hq/marketing/autopilot/render_reel.py <script.md> -o <out.mp4> [--no-tts]
"""
from __future__ import annotations

import argparse, asyncio, pathlib, re, shutil, subprocess, sys, tempfile, textwrap

SCENE_RE = re.compile(r"^SCENE\s+(\d+)\s*\((\d+)\s*-\s*(\d+)s\)\s*:\s*SAY:\s*(.*?)\s*\|\s*SHOW:\s*(.+)$", re.I)
CAPTION_RE = re.compile(r"^CAPTION:\s*(.+)$", re.I)
ON_SCREEN_RE = re.compile(r'On-screen text:\s*"([^"]+)"|Text\s+"([^"]+)"', re.I)

W, H = 1080, 1920
ACCENT, FG, MUTED, CARD_BG = (245, 158, 11), (248, 250, 252), (203, 213, 225), (22, 30, 46)

PRODUCT_SHOTS = {
    "b4-tab-lifeboat": [
        "04-extensions/store/screenshot-1-save-dark.png",
        "04-extensions/store/screenshot-2-proof-dark.png",
        "04-extensions/store/screenshot-3-import-dark.png",
        "04-extensions/store/screenshot-4-notes-dark.png",
        "04-extensions/store/screenshot-5-private-dark.png",
    ],
    "b3-tracker": [
        "03-kits/tracker-app/screens/welcome-dark.png",
        "03-kits/tracker-app/screens/today-dark.png",
        "03-kits/tracker-app/screens/progress-dark.png",
        "03-kits/tracker-app/screens/mocks-dark.png",
        "03-kits/tracker-app/screens/settings-dark.png",
    ],
    "b8-": [
        "00-hq/design/unslop/site/after-dark.jpg",
        "00-hq/design/unslop/ceoroom/home-after-dark.jpg",
    ],
}


def parse_reel(text: str) -> tuple[list[dict], str]:
    """Parse SCENE lines and CAPTION from a Natya reel markdown script."""
    scenes: list[dict] = []
    caption = ""
    for raw in text.splitlines():
        line = raw.strip()
        m = SCENE_RE.match(line)
        if m:
            num, start, end, say, show = m.groups()
            dur = max(3, int(end) - int(start))
            om = ON_SCREEN_RE.search(show)
            headline = (om.group(1) or om.group(2)) if om else say
            scenes.append({
                "num": int(num), "start": int(start), "end": int(end),
                "dur": dur, "say": say.strip(), "show": show.strip(),
                "headline": headline.strip(),
            })
            continue
        cm = CAPTION_RE.match(line)
        if cm:
            caption = cm.group(1).strip()
    return scenes, caption


def pick_shot(script_path: pathlib.Path, idx: int, root: pathlib.Path, show: str = "") -> pathlib.Path | None:
    """Pick an explicit screenshot path from SHOW if present, else match by product slug."""
    m = re.search(r"((?:03-kits|04-extensions|00-hq|08-microapps)/[^\s\"']+\.(?:png|jpg|jpeg))", show, re.I)
    if m and (root / m.group(1)).exists():
        return root / m.group(1)
    name = script_path.name.lower()
    for key, rels in PRODUCT_SHOTS.items():
        if key in name:
            cand = [root / r for r in rels if (root / r).exists()]
            if cand:
                return cand[(idx - 1) % len(cand)]
    return None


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


def _gradient_bg():
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (W, H), (11, 15, 25))
    draw = ImageDraw.Draw(img)
    for y in range(0, H, 4):
        t = y / H
        r = int(11 + 14 * t)
        g = int(15 + 18 * t)
        b = int(25 + 32 * t)
        draw.line([(0, y), (W, y)], fill=(r, g, b), width=4)
    return img


def render_card(
    scene: dict, idx: int, total: int, out_png: pathlib.Path,
    shot_path: pathlib.Path | None = None, brand: str = "Kalpa Labs",
) -> None:
    """Draw one 1080x1920 studio frame with headline, real product screenshot, and subtitle pill."""
    from PIL import Image, ImageDraw
    img = _gradient_bg()
    draw = ImageDraw.Draw(img)

    f_badge = _load_font(32, bold=True)
    f_head = _load_font(62, bold=True)
    f_sub = _load_font(38, bold=False)
    f_foot = _load_font(30, bold=True)

    # Header pill + progress track
    draw.rounded_rectangle([(72, 90), (430, 154)], radius=32, fill=ACCENT)
    draw.text((100, 104), f"{brand.upper()}  •  {idx}/{total}", fill=(11, 15, 25), font=f_badge)
    draw.rounded_rectangle([(72, 182), (W - 72, 194)], radius=6, fill=(38, 48, 68))
    prog_w = int((W - 144) * (idx / max(1, total)))
    draw.rounded_rectangle([(72, 182), (72 + prog_w, 194)], radius=6, fill=ACCENT)

    # Hook / Scene headline
    head_lines = textwrap.wrap(scene["headline"], width=22)[:4]
    y = 240
    for ln in head_lines:
        draw.text((76, y), ln, fill=FG, font=f_head)
        y += 80

    # Product screenshot showcase frame (or fallback card)
    frame_top = max(y + 30, 520)
    frame_bot = 1440
    draw.rounded_rectangle([(64, frame_top), (W - 64, frame_bot)], radius=36, fill=CARD_BG, outline=ACCENT, width=3)
    if shot_path and shot_path.exists():
        shot = Image.open(shot_path).convert("RGB")
        box_w, box_h = (W - 168), (frame_bot - frame_top - 40)
        shot.thumbnail((box_w, box_h), Image.Resampling.LANCZOS)
        sx = (W - shot.width) // 2
        sy = frame_top + (frame_bot - frame_top - shot.height) // 2
        img.paste(shot, (sx, sy))

    # Subtitle caption box
    draw.rounded_rectangle([(64, 1480), (W - 64, 1730)], radius=28, fill=(17, 24, 39), outline=(55, 65, 81), width=2)
    sub_lines = textwrap.wrap(scene["say"], width=38)[:4]
    sy = 1510
    for ln in sub_lines:
        draw.text((96, sy), ln, fill=MUTED, font=f_sub)
        sy += 52

    draw.text((76, 1775), "kalpalabs.dpdns.org  •  Free & Built in India", fill=ACCENT, font=f_foot)
    img.save(out_png, format="PNG")


async def _tts_async(text: str, out_mp3: pathlib.Path, voice: str) -> None:
    import edge_tts
    await edge_tts.Communicate(text, voice).save(str(out_mp3))


def synth_audio(text: str, out_path: pathlib.Path, voice: str, use_tts: bool) -> tuple[pathlib.Path | None, str]:
    """Create scene voiceover via edge-tts, gTTS, or espeak-ng. Raises if all fail when use_tts=True."""
    if not use_tts:
        return None, "none"
    errors: list[str] = []
    try:
        asyncio.run(_tts_async(text, out_path, voice))
        if out_path.exists() and out_path.stat().st_size > 0:
            return out_path, "edge-tts"
    except Exception as exc:  # noqa: BLE001
        errors.append(f"edge-tts: {type(exc).__name__}: {exc}")
    try:
        try:
            from gtts import gTTS  # noqa: PLC0415
        except ImportError:
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "gTTS==2.5.4"], check=True)
            from gtts import gTTS  # noqa: PLC0415
        gTTS(text=text, lang="en", tld="co.in").save(str(out_path))
        if out_path.exists() and out_path.stat().st_size > 0:
            return out_path, "gtts"
    except Exception as exc:  # noqa: BLE001
        errors.append(f"gtts: {type(exc).__name__}: {exc}")
    if shutil.which("espeak-ng"):
        wav = out_path.with_suffix(".wav")
        res = subprocess.run(["espeak-ng", "-v", "en-in", "-s", "155", "-w", str(wav), text], capture_output=True, text=True, check=False)
        if res.returncode == 0 and wav.exists() and wav.stat().st_size > 0:
            return wav, "espeak-ng"
        errors.append(f"espeak-ng rc={res.returncode}: {res.stderr.strip()}")
    raise RuntimeError("No TTS engine produced audio: " + "; ".join(errors))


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
    """Render a Natya reel markdown script into a 1080x1920 MP4 with Ken Burns motion."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg not found on PATH")
    scenes, _ = parse_reel(script_path.read_text(encoding="utf-8"))
    if not scenes:
        raise ValueError(f"No SCENE lines found in {script_path}")

    root = script_path.resolve().parents[2] if "00-hq" in script_path.parts else pathlib.Path.cwd()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        td = pathlib.Path(tmp)
        clips: list[pathlib.Path] = []
        for idx, sc in enumerate(scenes, 1):
            png = td / f"s{idx:02d}.png"
            mp3 = td / f"s{idx:02d}.mp3"
            clip = td / f"s{idx:02d}.mp4"
            render_card(sc, idx, len(scenes), png, shot_path=pick_shot(script_path, idx, root, sc["show"]))
            audio, engine = synth_audio(sc["say"], mp3, voice, use_tts)
            adur = _probe_duration(audio) if audio else 0.0
            dur = max(float(sc["dur"]), adur + 0.4) if audio else float(sc["dur"])
            print(f"  scene {idx}/{len(scenes)}: engine={engine} audio={adur:.2f}s clip={dur:.2f}s", flush=True)
            frames = max(60, int(dur * 30))
            fade_out = max(0.2, dur - 0.25)
            vf = (
                f"scale=1188:2112,zoompan=z='min(zoom+0.0010,1.08)':x='iw/2-(iw/zoom/2)':"
                f"y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps=30,"
                f"fade=t=in:st=0:d=0.25,fade=t=out:st={fade_out:.2f}:d=0.25"
            )
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(png)]
            if audio:
                cmd += ["-i", str(audio)]
            else:
                cmd += ["-f", "lavfi", "-t", f"{dur:.2f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
            cmd += [
                "-vf", vf, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-t", f"{dur:.2f}",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "128k",
                "-shortest", str(clip),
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
