"""Print one small still per scene of a self-test video into the run's log, so the pictures can be looked at without the
artifact download (that host is closed to our sessions). Made-up briefs only: the log of a run is public.
Usage: python3 stills.py <folder with story.json and the final .mp4>
Each still: a line "STILL <folder> scene <n> at <t>s" and then the JPEG in base64 on one line, then "END STILL".
"""
import base64
import glob
import json
import os
import subprocess
import sys
import tempfile


def stills(folder, width=360):
    with open(os.path.join(folder, "story.json"), encoding="utf-8") as fh:
        story = json.load(fh)
    mp4 = [p for p in glob.glob(os.path.join(folder, "*.mp4"))]
    if not mp4:
        return 0
    t, n = 0.0, 0
    with tempfile.TemporaryDirectory() as tmp:
        for i, sc in enumerate(story.get("scenes", []), 1):
            d = float(sc.get("duration") or 0)
            at = t + d * 0.7   # late in the scene: the camera has settled and the pins are in
            t += d
            out = os.path.join(tmp, f"{i}.jpg")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.2f}", "-i", mp4[0], "-frames:v", "1",
                            "-vf", f"scale={width}:-2", "-q:v", "7", out], check=True)
            with open(out, "rb") as fh:
                print(f"STILL {folder} scene {i} at {at:.1f}s")
                print(base64.b64encode(fh.read()).decode())
                print("END STILL")
            n += 1
    return n


if __name__ == "__main__":
    print(f"{stills(sys.argv[1])} stills", file=sys.stderr)
