#!/usr/bin/env python3
"""Tests for shorts.py. Unit checks need no ffmpeg; one integration check cuts a generated clip and
confirms the output is a 1080x1920 vertical MP4. Run: python3 00-hq/tools/reel/test_shorts.py"""
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shorts  # noqa: E402

fails = 0


def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1


# vertical_vf: a wide source is cropped, a tall one is padded.
check("wide 16:9 source is cropped to width", "crop=1080:1920" in shorts.vertical_vf(1920, 1080))
check("tall source is padded, not cropped", "pad=1080:1920" in shorts.vertical_vf(1080, 1920 + 200) or "pad=1080:1920" in shorts.vertical_vf(900, 1920))

# srt_from_segments: only segments inside the span, rebased to 0.
SEG = [{"start": 0, "end": 2, "text": "before"}, {"start": 10, "end": 12, "text": "hello world"},
       {"start": 12, "end": 14, "text": "second line"}, {"start": 99, "end": 100, "text": "after"}]
srt = shorts.srt_from_segments(SEG, 10, 14)
check("srt keeps only in-span segments", "hello world" in srt and "second line" in srt and "before" not in srt and "after" not in srt)
check("srt rebases the span to 00:00:00", srt.startswith("1\n00:00:00,000 -->"))

# candidates: a 20-55 s sentence-bounded span.
TRANS = [{"start": 0, "end": 3, "text": "A claim to open on."}, {"start": 3, "end": 25, "text": "Then the turn that complicates it."},
         {"start": 25, "end": 30, "text": "And it lands on a line."}]
cands = shorts.candidates(TRANS)
check("candidates finds a 20-55s span ending on a sentence", bool(cands) and 20 <= cands[0]["dur"] <= 55)

# Integration: generate a 6s 1280x720 clip, cut [1,4] to a vertical short, confirm 1080x1920.
tmp = tempfile.mkdtemp(prefix="shorts-test-")
try:
    src = os.path.join(tmp, "src.mp4")
    gen = subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=size=1280x720:rate=24:duration=6",
                          "-f", "lavfi", "-i", "sine=frequency=440:duration=6", "-shortest",
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", src],
                         capture_output=True, text=True)
    if gen.returncode != 0:
        print("SKIP integration: ffmpeg could not generate a test clip\n" + gen.stderr[-300:])
    else:
        out = os.path.join(tmp, "short.mp4")
        shorts.build_short(src, 1.0, 4.0, out, segments=[{"start": 1.5, "end": 3.0, "text": "on screen"}], hook="Watch this")
        w, h, d = shorts.ffprobe_dims(out)
        check("the short is 1080x1920", (w, h) == (1080, 1920))
        check("the short is about 3s long", 2.5 <= d <= 3.6)
        check("the short file is non-empty", os.path.getsize(out) > 1000)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

sys.exit(1 if fails else 0)
