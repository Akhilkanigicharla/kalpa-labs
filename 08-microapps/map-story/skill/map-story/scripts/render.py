#!/usr/bin/env python3
"""map-story command line.

  python3 scripts/render.py check   story.json              # check names, timings, fonts
  python3 scripts/render.py stills  story.json -o sheet.png # contact sheet: one frame per scene
  python3 scripts/render.py video   story.json -o out.mp4   # full video (resumable)
  python3 scripts/render.py find    "hyderabad"             # look up place/region names

Only needs Pillow. MP4 needs ffmpeg; without it the video command writes an
animated GIF instead. `--max-seconds` stops cleanly between scenes so a run can be
continued with the same command (finished scenes are cached).
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageChops, ImageDraw  # noqa: E402

from mapstory import VERSION  # noqa: E402
from mapstory.geo import World, _norm  # noqa: E402
from mapstory.scene import SceneRenderer, texture  # noqa: E402
from mapstory.story import ASPECTS, StoryError, load, normalise  # noqa: E402
from mapstory.text import draw_text, shaping_ok  # noqa: E402


def size_of(story, draft):
    W, H = ASPECTS[story["aspect"]]
    if draft:
        W, H = W // 2, H // 2
    return W - W % 2, H - H % 2  # H.264 needs even sizes


def scene_key(story, sc, W, H, crf=20):
    keep = {k: v for k, v in sc.items() if not k.startswith("_")}
    blob = json.dumps([VERSION, keep, story["style"], story["fps"], story.get("credit"), W, H, sc["_from"], sc["_to"], crf],
                      sort_keys=True, ensure_ascii=False)
    return hashlib.sha1(blob.encode()).hexdigest()[:12]


def cmd_check(args, world):
    story, warns = normalise(load(args.story), world)
    print(f"OK: {len(story['scenes'])} scenes, {story['_total']:.1f} s, aspect {story['aspect']}, style {story['style']}")
    print(f"ffmpeg: {'yes' if shutil.which('ffmpeg') else 'NO (video command will write a GIF)'}; "
          f"Indian-script shaping: {'yes' if shaping_ok() else 'NO'}")
    for w in warns:
        print("WARN:", w)


def cmd_find(args, world):
    q = _norm(args.query)
    hits = []
    for c in world.countries:
        if any(q in _norm(n) for n in [c["iso"], c["name"], *c["alt"]]):
            hits.append(f"region  {c['name']} ({c['iso']})")
    for s in world.states:
        if q in _norm(s["name"]):
            hits.append(f"region  {s['name']} (Indian state)")
    for p in sorted(world.places, key=lambda p: -p["pop"]):
        if q in _norm(p["n"]):
            hits.append(f"place   {p['n']}, {p['c']}  [{p['x']}, {p['y']}]")
    print("\n".join(hits[:25]) or "No match. Use [longitude, latitude] for any spot.")


def cmd_stills(args, world):
    story, warns = normalise(load(args.story), world)
    for w in warns:
        print("WARN:", w)
    W, H = size_of(story, True)
    tex = texture(W, H, story["style"])
    thumbs = []
    for i, sc in enumerate(story["scenes"]):
        r = SceneRenderer(world, story, sc, i, W, H)
        t = sc["duration"] * 0.82
        thumbs.append(ImageChops.multiply(r.frame(t), tex))
        print(f"scene {i + 1}/{len(story['scenes'])} ok", flush=True)
    cols = min(4, len(thumbs))
    rows = (len(thumbs) + cols - 1) // cols
    tw = 360 if H >= W else 480
    th = int(tw * H / W)
    sheet = Image.new("RGB", (cols * (tw + 16) + 16, rows * (th + 44) + 16), (34, 32, 30))
    d = ImageDraw.Draw(sheet)
    for i, im in enumerate(thumbs):
        x, y = 16 + (i % cols) * (tw + 16), 16 + (i // cols) * (th + 44)
        sheet.paste(im.resize((tw, th), Image.LANCZOS), (x, y + 28))
        draw_text(d, (x, y + 20), f"Scene {i + 1}  ·  {story['scenes'][i]['duration']:.1f} s", "sans-bold", 18,
                  (240, 236, 226))
    sheet.save(args.out)
    print(f"Wrote {args.out}")


class Encoder:
    def __init__(self, path, W, H, fps, crf=20):
        self.path, self.W, self.H, self.fps = path, W, H, fps
        self.proc = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
             "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(int(crf)),
             "-pix_fmt", "yuv420p", "-movflags", "+faststart", path], stdin=subprocess.PIPE)

    def write(self, im):
        try:
            self.proc.stdin.write(im.tobytes())
        except BrokenPipeError:
            raise RuntimeError(f"ffmpeg stopped while writing {self.path}; its message is above") from None

    def close(self):
        self.proc.stdin.close()
        if self.proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed writing {self.path}")


def render_frames(world, story, sc, i, W, H, tex, prev_last, sink):
    r = SceneRenderer(world, story, sc, i, W, H)
    fps = story["fps"]
    n = max(1, round(sc["duration"] * fps))
    fade = min(n, round(0.3 * fps)) if prev_last is not None else 0
    last = None
    for f in range(n):
        im = ImageChops.multiply(r.frame(f / fps), tex)
        if f < fade:
            im = Image.blend(prev_last, im, (f + 1) / (fade + 1))
        sink(im)
        last = im
    return last


def cmd_video(args, world):
    story, warns = normalise(load(args.story), world)
    for w in warns:
        print("WARN:", w)
    W, H = size_of(story, args.draft)
    fps = story["fps"]
    tex = texture(W, H, story["style"])
    t_start = time.time()
    has_ffmpeg = shutil.which("ffmpeg") is not None
    out = args.out
    work = args.work or (os.path.splitext(out)[0] + "_parts")
    os.makedirs(work, exist_ok=True)
    if not has_ffmpeg:
        return gif_fallback(world, story, W, H, tex, out)
    prev_last = None
    parts = []
    for i, sc in enumerate(story["scenes"]):
        key = scene_key(story, sc, W, H, args.crf)
        part = os.path.join(work, f"scene{i + 1:02d}_{key}.mp4")
        tail = os.path.join(work, f"scene{i + 1:02d}_{key}_last.png")
        parts.append(part)
        if os.path.exists(part) and os.path.exists(tail):
            prev_last = Image.open(tail).convert("RGB")
            print(f"scene {i + 1}: cached", flush=True)
            continue
        if args.max_seconds and time.time() - t_start > args.max_seconds:
            print(f"PARTIAL: {i} of {len(story['scenes'])} scenes done. Run the same command again to continue.")
            return 3
        enc = Encoder(part + ".tmp.mp4", W, H, fps, args.crf)
        last = render_frames(world, story, sc, i, W, H, tex, prev_last, enc.write)
        enc.close()
        os.replace(part + ".tmp.mp4", part)
        last.save(tail)
        prev_last = last
        print(f"scene {i + 1}/{len(story['scenes'])} rendered ({time.time() - t_start:.0f} s so far)", flush=True)
    lst = os.path.join(work, "concat.txt")
    with open(lst, "w", encoding="utf-8") as fh:
        fh.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst]
    if args.audio:
        cmd += ["-i", args.audio, "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest"]
    else:
        cmd += ["-c", "copy"]
    subprocess.run(cmd + ["-movflags", "+faststart", out], check=True)
    print(f"Wrote {out} ({story['_total']:.1f} s, {W}x{H}, {fps} fps)")
    return 0


def gif_fallback(world, story, W, H, tex, out):
    """No ffmpeg: small animated GIF (half size, 12 fps)."""
    gw, gh = W // 2, H // 2
    frames = []
    step = max(1, round(story["fps"] / 12))
    prev = None
    for i, sc in enumerate(story["scenes"]):
        buf = []
        prev = render_frames(world, story, sc, i, W, H, tex, prev, buf.append)
        frames += [im.resize((gw, gh), Image.LANCZOS).quantize(colors=128) for im in buf[::step]]
        print(f"scene {i + 1}/{len(story['scenes'])} rendered", flush=True)
    if not out.lower().endswith(".gif"):
        out = os.path.splitext(out)[0] + ".gif"
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=int(1000 * step / story["fps"]), loop=0)
    print(f"Wrote {out} (no ffmpeg here, so a GIF instead of MP4)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Animated vintage-atlas map videos from a story file.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("check", "stills", "video"):
        p = sub.add_parser(name)
        p.add_argument("story")
        if name != "check":
            p.add_argument("-o", "--out", required=True)
    v = sub.choices["video"]
    v.add_argument("--draft", action="store_true", help="half resolution, for a quick look")
    v.add_argument("--audio", help="voice-over or music file to add (mp3/m4a/wav)")
    v.add_argument("--max-seconds", type=float, default=0, help="stop between scenes after this many seconds")
    v.add_argument("--work", help="folder for cached scene parts")
    v.add_argument("--crf", type=int, default=20, choices=range(14, 36), metavar="14-35",
                   help="H.264 quality: lower is sharper and bigger (default 20)")
    f = sub.add_parser("find")
    f.add_argument("query")
    args = ap.parse_args(argv)
    world = World()
    try:
        rc = {"check": cmd_check, "stills": cmd_stills, "video": cmd_video, "find": cmd_find}[args.cmd](args, world)
    except StoryError as e:
        print(e, file=sys.stderr)
        return 2
    except RuntimeError as e:
        print("ERROR:", e, file=sys.stderr)
        return 1
    return rc or 0


if __name__ == "__main__":
    sys.exit(main())
