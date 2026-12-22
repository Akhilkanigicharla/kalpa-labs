"""A second pair of eyes on a made reel: a free vision model (Gemini, OpenAI-compatible endpoint) looks at a contact
sheet of frames and lists visual defects (cut-off or overlapping text, blank or broken screens, unreadable captions,
off-brand or amateur look). Only product footage and our own titles are sent. Advisory: the gate and Akhil decide.

    python3 00-hq/studio/look.py --video out/kits-demo-v2.mp4 --sheet out/sheet.png
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import urllib.request

from PIL import Image

URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
MODELS = ("gemini-3.5-flash", "gemini-3.8-flash", "gemini-flash-lite-latest")
ASK = ("You are a strict creative director reviewing a 9:16 product promo reel for a paid audience. The image is a "
       "contact sheet of frames left to right in time order. For each frame, say what is on screen in one line. Then list "
       "every visual defect you can see (text cut off or overlapping, empty or broken app screens, unreadable captions, "
       "awkward spacing, anything that looks cheap or amateur). End with a score from 1 to 10 for how professional it looks "
       "and the three changes that would raise it most.")


def sheet(video: str, out: str, times=(1.0, 5.0, 10.0, 15.0, 21.0, 27.0)) -> str:
    shots = []
    for t in times:
        p = f"{out}.{t}.png"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(t), "-i", video, "-frames:v", "1", p], check=False)
        if os.path.exists(p):
            shots.append(Image.open(p).convert("RGB").resize((360, 640)))
    im = Image.new("RGB", (360 * len(shots), 640))
    for i, s in enumerate(shots):
        im.paste(s, (i * 360, 0))
    im.save(out)
    return out


def look(path: str, key: str) -> str:
    img = base64.b64encode(open(path, "rb").read()).decode()
    for m in MODELS:
        body = {"model": m, "messages": [{"role": "user", "content": [
            {"type": "text", "text": ASK}, {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img}"}}]}]}
        req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={
            "Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "kalpa-studio"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return f"[{m}]\n" + json.load(r)["choices"][0]["message"]["content"]
        except Exception as e:  # noqa: BLE001
            last = f"{m}: {str(e)[:120]}"
    return f"no vision model answered ({last})"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--video", required=True)
    ap.add_argument("--sheet", required=True)
    a = ap.parse_args(argv)
    sheet(a.video, a.sheet)
    key = os.environ.get("GEMINI_API_KEY", "")
    text = look(a.sheet, key) if key else "GEMINI_API_KEY missing: no visual review"
    print(text)
    nums = re.findall(r"score[^0-9]{0,40}?(\d+(?:\.\d+)?)\s*/\s*10", text, re.I | re.S) or re.findall(r"(\d+(?:\.\d+)?)\s*/\s*10", text)
    res = {"score": float(nums[-1]) if nums else None, "model_text": text[:6000]}
    json.dump(res, open(os.path.splitext(a.sheet)[0] + "-look.json", "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
