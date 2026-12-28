#!/usr/bin/env python3
"""Kalpa Marketing Real-Video Clipping Pipeline (28 Dec 2026).

Replaces static Pillow slop with real video clips using permissive open-source tools only:
  - yt-dlp (Unlicense / Public Domain): fetch Kalpa Labs' own demos or authorized raw clips
  - ClipsAI (MIT License, github.com/ClipsAI/clipsai): find high-retention 12-22s moments & 9:16 vertical crop
  - FFmpeg + reel_quality_gate.py: enforce 8-25s pacing, non-silent audio, and zero AI-slop captions

Postiz (AGPL-3.0) is intentionally NOT used: Kalpa's own promo-autopilot.yml handles multi-channel posting.
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys
from typing import Any

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import reel_quality_gate as RG  # noqa: E402

LICENSE_AUDIT = {
    "yt-dlp": "Unlicense (adopted)",
    "clipsai": "MIT (adopted)",
    "hyperframes": "Apache-2.0 (adopted)",
    "postiz-app": "AGPL-3.0 (skipped — replaced by promo-autopilot.yml)",
    "twring-server": "AGPL-3.0 (skipped — replaced by our original /call/ voice-call.mjs)",
    "twring-client": "Apache-2.0 (optional internal CEO Brain bridge only)",
}


def plan_clips(duration_sec: float, target_sec: float = 18.0, max_clips: int = 3) -> list[dict[str, float]]:
    """Slice a real product demo video into tight 12-22s vertical reel segments."""
    dur = max(0.0, float(duration_sec))
    if dur < RG.MIN_SEC:
        return []
    win = max(RG.MIN_SEC, min(RG.MAX_SEC, float(target_sec)))
    if dur <= RG.MAX_SEC:
        return [{"start": 0.0, "end": round(dur, 2), "duration": round(dur, 2)}]
    step = max(win, dur / max(1, max_clips))
    out: list[dict[str, float]] = []
    t = 0.0
    while t + RG.MIN_SEC <= dur and len(out) < max_clips:
        end = min(dur, t + win)
        out.append({"start": round(t, 2), "end": round(end, 2), "duration": round(end - t, 2)})
        t += step
    return out


def validate_clip_for_publish(
    duration_sec: float,
    has_audio: bool,
    voice_engine: str,
    caption: str,
    renderer: str = "screen-capture",
) -> dict[str, Any]:
    """Run every clipped reel through Kalpa's anti-slop quality gate before queueing."""
    return RG.evaluate_reel({
        "renderer": renderer,
        "duration_sec": duration_sec,
        "has_audio": has_audio,
        "voice_engine": voice_engine,
        "caption": caption,
    })


def cut_vertical_9x16(src_mp4: pathlib.Path, out_mp4: pathlib.Path, start: float, duration: float) -> pathlib.Path:
    """Cut a crisp 1080x1920 vertical segment from a real demo video using FFmpeg."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg not found on PATH")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-ss", f"{start:.2f}", "-t", f"{duration:.2f}", "-i", str(src_mp4),
        "-vf", vf, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
        str(out_mp4),
    ], check=True)
    return out_mp4
