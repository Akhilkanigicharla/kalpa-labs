"""Build a 9:16 Short from licensed stock clips and spoken lines, with word-by-word captions.

Usage:  python3 build_short.py plan.json voice_dir clips_dir out.mp4
plan.json:
  "lines":  [{"say": "spoken words", "text": "On-screen | caption groups"}, ...]   (voice_dir/lineNN.wav each)
  "shots":  [{"file": "a.mp4", "start": 1.5, "dur": 2.4}, ...]   cut in order, cropped to 1080x1920
  "music":  optional file in clips_dir; "music_db": its level (default -24)
  "label", "end_card", "end_seconds" as in finish_short.py
Shots are trimmed to the voice length; a short gap follows each line ("gap", default 0.25 s).
Needs ffmpeg and Pillow.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from finish_short import caption_png, end_png, groups_of, label_png, word_times

W, H, FPS = 1080, 1920, 30


def secs(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                          str(path)], capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def run(*args: str) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def main(plan_path: str, voice_dir: str, clips_dir: str, out: str) -> None:
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    tmp, vd, cd = Path(tempfile.mkdtemp()), Path(voice_dir), Path(clips_dir)
    gap = float(plan.get("gap", 0.25))
    # 1. voice track with exact line windows
    t, windows, parts = 0.3, [], []
    for i, line in enumerate(plan["lines"]):
        wav = vd / f"line{i:02d}.wav"
        d = secs(wav)
        windows.append({"start": t, "end": t + d, "text": line["text"]})
        parts.append((wav, t))
        t += d + gap
    total = t + 0.5
    mix = [x for wav, _ in parts for x in ("-i", str(wav))]
    delays = ";".join(f"[{k}:a]aresample=48000,adelay={int(s * 1000)}|{int(s * 1000)}[a{k}]"
                      for k, (_, s) in enumerate(parts))
    labels = "".join(f"[a{k}]" for k in range(len(parts)))
    voice = tmp / "voice.wav"
    run(*mix, "-filter_complex", f"{delays};{labels}amix=inputs={len(parts)}:normalize=0,apad[o]",
        "-map", "[o]", "-t", f"{total:.2f}", "-ac", "2", str(voice))
    # 2. picture: cut the shots, crop to 9:16, loop the list if it is shorter than the voice
    segs, have, k = [], 0.0, 0
    while have < total:
        s = plan["shots"][k % len(plan["shots"])]
        seg = tmp / f"s{len(segs):02d}.mp4"
        dur = min(float(s["dur"]), total - have)
        run("-ss", str(s.get("start", 0)), "-t", f"{dur:.2f}", "-i", str(cd / s["file"]), "-an",
            "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", str(seg))
        segs.append(seg)
        have, k = have + dur, k + 1
    lst = tmp / "shots.txt"
    lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in segs))
    pic = tmp / "pic.mp4"
    run("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(pic))
    # 3. captions, label, sound
    inputs, chain, last, n = ["-i", str(pic), "-i", str(voice)], [], "[0:v]", 2
    for li, wdw in enumerate(windows):
        timed = word_times(wdw, [(wdw["start"], wdw["end"])])
        words = [x for x, _, _ in timed]
        for wi, (_, a, b) in enumerate(timed):
            png = tmp / f"c{li}_{wi}.png"
            caption_png(words, wi, W, str(png), groups_of(wdw["text"]))
            inputs += ["-i", str(png)]
            chain.append(f"{last}[{n}:v]overlay=(W-w)/2:H*0.64:enable='between(t,{a:.2f},{b:.2f})'[v{n}]")
            last, n = f"[v{n}]", n + 1
    lab = tmp / "label.png"
    label_png(plan.get("label", "AI voice"), W, str(lab))
    inputs += ["-i", str(lab)]
    chain.append(f"{last}[{n}:v]overlay=W*0.04:H*0.04[vl]")
    n += 1
    audio = "[1:a]anull[aout]"
    if plan.get("music"):
        inputs += ["-stream_loop", "-1", "-i", str(cd / plan["music"])]
        db = plan.get("music_db", -24)
        audio = (f"[{n}:a]volume={db}dB,aresample=48000,afade=t=out:st={total - 1.2:.2f}:d=1.2[m];"
                 f"[1:a][m]amix=inputs=2:duration=first:normalize=0[aout]")
    body = tmp / "body.mp4"
    run(*inputs, "-filter_complex", ";".join(chain) + ";" + audio, "-map", "[vl]", "-map", "[aout]",
        "-t", f"{total:.2f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-ar", "48000", "-ac", "2", str(body))
    # 4. end card
    es = float(plan.get("end_seconds", 3))
    end = tmp / "end.png"
    end_png(plan.get("end_card", []), W, H, str(end))
    tail = tmp / "end.mp4"
    run("-loop", "1", "-t", str(es), "-i", str(end), "-f", "lavfi", "-t", str(es), "-i",
        "anullsrc=r=48000:cl=stereo", "-vf", "fade=in:0:8", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-r", str(FPS), "-c:a", "aac", "-shortest", str(tail))
    (tmp / "all.txt").write_text(f"file '{body.as_posix()}'\nfile '{tail.as_posix()}'\n")
    run("-f", "concat", "-safe", "0", "-i", str(tmp / "all.txt"), "-c", "copy", "-movflags", "+faststart", out)
    print(json.dumps({"out": out, "seconds": round(total + es, 2), "lines": len(windows)}))


if __name__ == "__main__":
    main(*sys.argv[1:5])
