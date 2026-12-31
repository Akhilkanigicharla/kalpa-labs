#!/usr/bin/env python3
"""HyperFrames (heygen-com/hyperframes, Apache License 2.0) HTML-to-MP4 reel renderer for Kalpa Labs.

Generates a deterministic 1080x1920 motion-graphics HTML/CSS/JS composition from any Natya reel script
(00-hq/knowledge/*-reel*.md). When Node.js + `npx hyperframes` + FFmpeg are available, renders via
HyperFrames CLI and muxes edge-tts/gTTS voiceover; otherwise falls back cleanly to render_reel.py.

  python3 00-hq/marketing/autopilot/hyperframes_reel.py <script.md> --html-out <dir> [--out <out.mp4>]
"""
from __future__ import annotations

import argparse
import html
import json
import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import render_reel as rr  # noqa: E402

LICENSE_NOTE = "Compatible with heygen-com/hyperframes (Apache License 2.0)"


def build_composition_html(
    scenes: list[dict],
    script_path: pathlib.Path,
    root: pathlib.Path,
    brand: str = "Kalpa Labs",
    out_dir: pathlib.Path | None = None,
) -> str:
    """Build a self-contained 1080x1920 seekable HTML/CSS/JS composition for HyperFrames."""
    if not scenes:
        raise ValueError("No scenes provided for HyperFrames composition")
    total_dur = sum(max(3, int(s.get("dur", 4))) for s in scenes)
    payload = []
    t_cursor = 0
    for idx, sc in enumerate(scenes, 1):
        dur = max(3, int(sc.get("dur", 4)))
        shot = rr.pick_shot(script_path, idx, root, sc.get("show", ""))
        shot_rel = ""
        if shot and shot.exists():
            if out_dir:
                assets = out_dir / "assets"
                assets.mkdir(parents=True, exist_ok=True)
                dest = assets / f"shot-{idx:02d}{shot.suffix.lower()}"
                shutil.copy2(shot, dest)
                shot_rel = f"assets/{dest.name}"
            else:
                shot_rel = shot.name
        payload.append({
            "idx": idx, "total": len(scenes), "start": t_cursor, "end": t_cursor + dur,
            "dur": dur, "headline": sc.get("headline", ""), "say": sc.get("say", ""), "shot": shot_rel,
        })
        t_cursor += dur

    scenes_json = json.dumps(payload, ensure_ascii=False)
    safe_brand = html.escape(brand.upper())
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=1080, height=1920, initial-scale=1" />
<title>{safe_brand} Reel</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: #0b0f19;
    font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif; color: #f8fafc; }}
  .stage {{ position: relative; width: 1080px; height: 1920px; padding: 84px 68px;
    background: linear-gradient(180deg, #0b0f19 0%, #162038 55%, #0f172a 100%);
    display: flex; flex-direction: column; justify-content: space-between; }}
  .pill {{ display: inline-flex; align-items: center; gap: 14px; background: #f59e0b; color: #0b0f19;
    font-weight: 800; font-size: 30px; padding: 14px 30px; border-radius: 999px; width: fit-content; }}
  .track {{ width: 100%; height: 12px; background: #263044; border-radius: 8px; margin-top: 26px; overflow: hidden; }}
  .fill {{ height: 100%; background: #f59e0b; width: 0%; transition: width 0.25s ease; }}
  .head {{ font-size: 62px; font-weight: 800; line-height: 1.15; margin-top: 38px; min-height: 220px; }}
  .frame {{ flex: 1; margin: 24px 0; border-radius: 36px; border: 3px solid #f59e0b; background: #161e2e;
    display: flex; align-items: center; justify-content: center; overflow: hidden; position: relative; }}
  .frame img {{ max-width: 94%; max-height: 94%; border-radius: 20px; transform: scale(1.0); }}
  .sub {{ background: rgba(17,24,39,0.92); border: 2px solid #374151; border-radius: 28px;
    padding: 30px 34px; font-size: 38px; line-height: 1.32; color: #cbd5e1; min-height: 210px; }}
  .foot {{ font-size: 30px; font-weight: 700; color: #f59e0b; margin-top: 22px; }}
</style>
</head>
<body data-hyperframes-duration="{total_dur}" data-hyperframes-fps="30" data-hyperframes-width="1080" data-hyperframes-height="1920">
  <div class="stage">
    <div>
      <div class="pill" id="badge">{safe_brand} • 1/{len(scenes)}</div>
      <div class="track"><div class="fill" id="fill"></div></div>
      <div class="head" id="head"></div>
    </div>
    <div class="frame"><img id="shot" alt="" style="display:none" /></div>
    <div>
      <div class="sub" id="sub"></div>
      <div class="foot">kalpalabs.dpdns.org • Built in India, Live Worldwide</div>
    </div>
  </div>
<script>
  const SCENES = {scenes_json};
  const TOTAL = {total_dur};
  function seekTo(sec) {{
    const t = Math.max(0, Math.min(TOTAL - 0.001, Number(sec) || 0));
    const sc = SCENES.find(s => t >= s.start && t < s.end) || SCENES[SCENES.length - 1];
    const p = Math.min(1, Math.max(0, (t - sc.start) / Math.max(1, sc.dur)));
    document.getElementById('badge').textContent = '{safe_brand} • ' + sc.idx + '/' + sc.total;
    document.getElementById('fill').style.width = ((t / Math.max(1, TOTAL)) * 100).toFixed(2) + '%';
    document.getElementById('head').textContent = sc.headline;
    document.getElementById('sub').textContent = sc.say;
    const img = document.getElementById('shot');
    if (sc.shot) {{
      if (img.getAttribute('src') !== sc.shot) img.setAttribute('src', sc.shot);
      img.style.display = 'block';
      img.style.transform = 'scale(' + (1.0 + 0.06 * p).toFixed(4) + ')';
    }} else {{
      img.style.display = 'none';
    }}
  }}
  window.__HYPERFRAMES_SEEK__ = seekTo;
  seekTo(0);
</script>
</body>
</html>
"""


def write_composition(script_path: pathlib.Path, out_dir: pathlib.Path, brand: str = "Kalpa Labs") -> pathlib.Path:
    """Parse script_path and write a ready-to-render HyperFrames composition to out_dir/index.html."""
    scenes, _ = rr.parse_reel(script_path.read_text(encoding="utf-8"))
    if not scenes:
        raise ValueError(f"No SCENE lines found in {script_path}")
    root = script_path.resolve().parents[2] if "00-hq" in script_path.parts else pathlib.Path.cwd()
    out_dir.mkdir(parents=True, exist_ok=True)
    index_html = out_dir / "index.html"
    index_html.write_text(build_composition_html(scenes, script_path, root, brand=brand, out_dir=out_dir), encoding="utf-8")
    return index_html


def render_with_hyperframes(
    script_path: pathlib.Path,
    out_mp4: pathlib.Path,
    html_dir: pathlib.Path | None = None,
    use_tts: bool = True,
    voice: str = "en-IN-NeerjaNeural",
) -> tuple[pathlib.Path, str]:
    """Render via heygen-com/hyperframes CLI if available, else fall back to render_reel.build_video."""
    comp_dir = html_dir or out_mp4.parent / f"{out_mp4.stem}-hyperframes"
    index_html = write_composition(script_path, comp_dir)
    if shutil.which("npx") and shutil.which("ffmpeg"):
        raw_mp4 = comp_dir / "silent.mp4"
        res = subprocess.run(
            ["npx", "--yes", "hyperframes", "render", "--composition", str(index_html), "--output", str(raw_mp4)],
            capture_output=True, text=True, check=False,
        )
        if res.returncode == 0 and raw_mp4.exists() and raw_mp4.stat().st_size > 0:
            if not use_tts:
                out_mp4.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(raw_mp4, out_mp4)
                return out_mp4, "hyperframes-silent"
            scenes, _ = rr.parse_reel(script_path.read_text(encoding="utf-8"))
            narration = " ".join(sc["say"] for sc in scenes)
            audio, engine = rr.synth_audio(narration, comp_dir / "voice.mp3", voice, use_tts=True)
            if audio and audio.exists():
                out_mp4.parent.mkdir(parents=True, exist_ok=True)
                subprocess.run([
                    "ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_mp4), "-i", str(audio),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", str(out_mp4),
                ], check=True)
                return out_mp4, f"hyperframes+{engine}"
    return rr.build_video(script_path, out_mp4, use_tts=use_tts, voice=voice), "pillow-fallback"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build & render HyperFrames HTML motion-graphics reels.")
    ap.add_argument("script", type=pathlib.Path)
    ap.add_argument("--html-out", type=pathlib.Path, required=True)
    ap.add_argument("-o", "--out", type=pathlib.Path, default=None)
    ap.add_argument("--no-tts", action="store_true")
    args = ap.parse_args(argv)
    idx = write_composition(args.script, args.html_out)
    print(f"Wrote HyperFrames composition: {idx}")
    if args.out:
        mp4, mode = render_with_hyperframes(args.script, args.out, html_dir=args.html_out, use_tts=not args.no_tts)
        print(f"Rendered {mp4} ({mode})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
