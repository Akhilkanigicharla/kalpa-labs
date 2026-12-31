#!/usr/bin/env python3
"""Assemble a vertical Short from a long video, free and offline with ffmpeg only (A622, 24 Dec 2026).

The pieces we already had were the eyes (reel_frames.py: frames, OCR, transcript) and the picking rules
(vendor/youtube-agent/skills/yt-shorts: find a 20-55 s span that survives on its own). The missing piece
was the cut itself. This takes a chosen span and makes a 1080x1920 MP4: it trims [start, end], crops a
16:9 frame to vertical (or pads a portrait one), burns the transcript as captions within the span, and
can lay an on-screen hook over the first seconds. No paid tool, no upload - ffmpeg and the standard
library only. Picking and the new first line stay a human/LLM step (the yt-shorts gate: nothing here
publishes).

    python3 shorts.py in.mp4 --start 12 --end 42 --out short.mp4 --report frames/report.json --hook "Watch this"
"""
import argparse
import json
import os
import re
import subprocess
import sys


def ffprobe_dims(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,duration", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True).stdout
    s = json.loads(out)["streams"][0]
    return int(s["width"]), int(s["height"]), float(s.get("duration", 0) or 0)


def vertical_vf(w, h, tw=1080, th=1920):
    """Filter to make a tw x th vertical frame: crop the centre of a wide source, pad a tall one."""
    if w * th >= h * tw:   # wider than 9:16 -> scale to height, crop width
        return f"scale=-2:{th},crop={tw}:{th}"
    return f"scale={tw}:-2,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2:black"   # taller -> scale to width, pad


def _ts(sec):
    sec = max(0.0, sec)
    h = int(sec // 3600); m = int((sec % 3600) // 60); s = sec % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")


def srt_from_segments(segments, start, end):
    """Transcript segments ({start,end,text}) within [start,end], rebased to 0, as SRT text."""
    lines, n = [], 0
    for seg in segments or []:
        a, b = float(seg.get("start", 0)), float(seg.get("end", 0))
        if b <= start or a >= end:
            continue
        text = (seg.get("text") or "").strip()
        if not text:
            continue
        n += 1
        lines.append(f"{n}\n{_ts(max(a, start) - start)} --> {_ts(min(b, end) - start)}\n{text}\n")
    return "\n".join(lines)


def _esc(text):
    return re.sub(r"([:'\\])", r"\\\1", text).replace(",", r"\,")


def build_short(video, start, end, out, segments=None, hook=None, run=True):
    """Trim [start,end], crop/pad to 1080x1920, burn captions from segments, overlay hook for 2.5 s.
    Returns the ffmpeg command (list). With run=True it runs it and writes `out`."""
    if end <= start:
        raise ValueError("end must be after start")
    w, h, _ = ffprobe_dims(video)
    vf = [vertical_vf(w, h)]
    srt = srt_from_segments(segments, start, end) if segments else ""
    srt_path = None
    if srt:
        srt_path = str(out) + ".srt"
        open(srt_path, "w", encoding="utf-8").write(srt)
        style = "FontSize=16,Outline=2,Alignment=2,MarginV=90,PrimaryColour=&H00FFFFFF&"
        vf.append(f"subtitles='{srt_path}':force_style='{style}'")
    if hook:
        vf.append(f"drawtext=text='{_esc(hook)}':fontcolor=white:fontsize=64:box=1:boxcolor=black@0.5:"
                  f"boxborderw=14:x=(w-text_w)/2:y=h*0.12:enable='between(t,0,2.5)'")
    cmd = ["ffmpeg", "-y", "-ss", str(start), "-to", str(end), "-i", str(video),
           "-vf", ",".join(vf), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
           "-c:a", "aac", "-movflags", "+faststart", str(out)]
    if run:
        subprocess.run(cmd, capture_output=True, text=True, check=True)
    return cmd


def candidates(segments, lo=20.0, hi=55.0):
    """yt-shorts-style spans: start on a segment that begins a sentence, end on one that ends a line,
    total 20-55 s. A lightweight helper; the final pick and the new first line are still a human step."""
    segs = [s for s in (segments or []) if (s.get("text") or "").strip()]
    out = []
    for i, a in enumerate(segs):
        for b in segs[i:]:
            dur = float(b.get("end", 0)) - float(a.get("start", 0))
            if dur < lo:
                continue
            if dur > hi:
                break
            if re.search(r"[.!?\u0964]\s*$", (b.get("text") or "").strip()):
                out.append({"start": round(float(a["start"]), 2), "end": round(float(b["end"]), 2),
                            "dur": round(dur, 1), "first_line": (a.get("text") or "").strip()[:80]})
                break
    return out[:5]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--start", type=float, required=True)
    ap.add_argument("--end", type=float, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--report", help="reel_frames report.json for captions (uses its transcript segments)")
    ap.add_argument("--hook", help="on-screen text for the first 2.5 s")
    a = ap.parse_args()
    segments = None
    if a.report and os.path.exists(a.report):
        rep = json.load(open(a.report, encoding="utf-8"))
        segments = rep.get("segments") or rep.get("transcript") or []
    build_short(a.video, a.start, a.end, a.out, segments, a.hook)
    w, h, d = ffprobe_dims(a.out)
    print(f"{a.out}: {w}x{h}, {d:.1f}s")


if __name__ == "__main__":
    sys.exit(main())
