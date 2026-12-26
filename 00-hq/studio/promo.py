"""Promo reel v2: real app footage in a phone, motion titles, word-timed captions, a natural voice and a music bed.

Akhil, 22 Dec 2026, on the first reel: robotic voice, "nothing to view just text". This builds the reel the way good
product reels are made: a hook card, then the real app (Playwright footage from record.py) inside a phone on Kalpa's
brand background, a bold headline per scene that slides in, captions timed to the voice, a CC0 music bed that ducks
under the voice, a call to action with the link, and loudness set for phones (-14 LUFS). FFmpeg + Pillow only.

    python3 00-hq/studio/promo.py --promo promos/b3-tracker.json --footage out/footage --voice out/vo \
        [--music bed.mp3] --out out/promo.mp4          -> out/promo.mp4 + out/promo.json (manifest for gate.py)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio import CREAM, DARK, GREEN, font, wrap  # noqa: E402

W, H, FPS = 1080, 1920, 30
# The app is shown as a big rounded "screen card": a 390x540 CSS-px window of the phone screen at 2.56x, so app text is
# about 36 px tall on the video (a design review scored full-phone shots 3/10 for unreadable micro-text, 22 Dec 2026).
CROP_W, CROP_H = 390, 540                # CSS px of the app shown per scene
SCREEN_W, SCREEN_H = 1000, 1385          # on the video
PHONE_X, PHONE_Y = (W - SCREEN_W) // 2, 500
LIGHT = (143, 203, 140)
XF = 0.3                                 # cross-fade between scenes (s)
LEAD, TAIL = 0.35, 0.55                  # silence before and after each voice line


def run(cmd, timeout=900):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if p.returncode:
        raise RuntimeError(f"{cmd[0]} failed: {p.stderr[-900:]}")
    return p.stdout


# ---------- still assets ----------
def background(path):
    im = Image.new("RGB", (W, H), DARK)
    d = ImageDraw.Draw(im)
    for y in range(H):  # deep green to near-black
        k = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(a * (1 - k) + b * k) for a, b in zip((22, 46, 30), (9, 15, 11))))
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse([W // 2 - 520, 520, W // 2 + 520, 1560], fill=120)
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    im = Image.composite(Image.new("RGB", (W, H), (47, 106, 58)), im, glow)
    im.save(path)


def app_still(footage_dir, footage, path):
    """A crisp still of the app (Today screen) used as a card on the hook and call-to-action scenes."""
    c = footage["clips"].get("today") or next(iter(footage["clips"].values()))
    frame = path + ".raw.png"
    run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "0.6", "-i", os.path.join(footage_dir, c["file"]), "-frames:v", "1", frame])
    im = Image.open(frame).convert("RGB").crop((0, 0, CROP_W * 2, CROP_H * 2)).resize((SCREEN_W, SCREEN_H), Image.LANCZOS)
    im.save(path)


def phone_parts(mask_path, bezel_path):
    """Mask and frame for the screen card: rounded corners, a hairline edge and a soft drop shadow."""
    r = 44
    m = Image.new("L", (SCREEN_W, SCREEN_H), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, SCREEN_W - 1, SCREEN_H - 1], r, fill=255)
    m.save(mask_path)
    pad = 50
    b = Image.new("RGBA", (SCREEN_W + 2 * pad, SCREEN_H + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("L", b.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 26, b.width - pad, b.height - pad + 26], r, fill=140)
    b.paste(Image.new("RGBA", b.size, (0, 0, 0, 255)), (0, 0), sh.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(b)
    d.rounded_rectangle([pad - 2, pad - 2, b.width - pad + 1, b.height - pad + 1], r + 2, outline=(255, 255, 255, 70), width=2)
    hole = Image.new("L", b.size, 0)
    ImageDraw.Draw(hole).rounded_rectangle([pad, pad, pad + SCREEN_W - 1, pad + SCREEN_H - 1], r, fill=255)
    b.putalpha(Image.composite(Image.new("L", b.size, 0), b.getchannel("A"), hole))
    fade = Image.new("RGBA", b.size, (0, 0, 0, 0))   # the card's lower edge fades out instead of slicing text
    fd = ImageDraw.Draw(fade)
    top = pad + SCREEN_H - 170
    for k in range(170):
        fd.line([(pad, top + k), (pad + SCREEN_W, top + k)], fill=(250, 247, 240, int(255 * (k / 170) ** 1.6)))
    fade.putalpha(Image.composite(fade.getchannel("A"), Image.new("L", b.size, 0), hole))
    b = Image.alpha_composite(b, fade)
    b.save(bezel_path)
    return pad


def title_pngs(text, prefix, big=88):
    """One transparent PNG per headline line (they come in one after another); the last carries the accent bar."""
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    lines = []
    for part in text.split("\n"):
        lines += wrap(d, part, font(part, big), 940)
    f, lh, paths = font(text, big), int(big * 1.22), []
    for k, line in enumerate(lines):
        im = Image.new("RGBA", (W, lh + 50), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        x = (W - dd.textlength(line, font=f)) / 2
        dd.text((x + 3, 5), line, font=f, fill=(0, 0, 0, 120))
        dd.text((x, 0), line, font=f, fill=(255, 255, 255, 255))
        p = f"{prefix}-{k}.png"
        im.save(p)
        paths.append(p)
    return paths, lh


def ripple_png(path):
    im = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([10, 10, 110, 110], fill=(255, 255, 255, 90), outline=(47, 106, 58, 230), width=6)
    d.ellipse([46, 46, 74, 74], fill=(255, 255, 255, 200))
    im.save(path)


def caption_png(text, path):
    f = font(text, 50)
    while ImageDraw.Draw(Image.new("RGBA", (10, 10))).textlength(text, font=f) > 960 and f.size > 34:
        f = font(text, f.size - 4)
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tw = d.textlength(text, font=f)
    im = Image.new("RGBA", (int(tw) + 64, 92), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], 26, fill=(10, 16, 12, 215))
    d.text((32, 14), text, font=f, fill=(255, 255, 255, 255))
    im.save(path)
    return im.width


def cta_png(link, path):
    im = Image.new("RGBA", (W, 520), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = font(link, 50)
    tw = d.textlength(link, font=f)
    d.rounded_rectangle([(W - tw) / 2 - 50, 40, (W + tw) / 2 + 50, 150], 55, fill=(47, 106, 58, 255))
    d.text(((W - tw) / 2, 66), link, font=f, fill=(255, 255, 255, 255))
    sub = "Free · No sign-up · Telugu, English, Hindi"
    sf = font(sub, 36)
    d.text(((W - d.textlength(sub, font=sf)) / 2, 190), sub, font=sf, fill=(225, 232, 226, 255))
    b = font("Kalpa Labs", 64)
    d.text(((W - d.textlength("Kalpa Labs", font=b)) / 2, 380), "Kalpa Labs", font=b, fill=(255, 255, 255, 255))
    im.save(path)


# ---------- timing ----------
def chunks(text, max_words=7):
    words, out, cur = text.split(), [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or re.search(r"[,.?!:;]$", w):
            out.append(" ".join(cur))
            cur = []
    if cur:
        out.append(" ".join(cur))
    return out


def caption_times(text, start, seconds):
    parts = chunks(text)
    total = sum(len(p) + 3 for p in parts)
    t, res, new_sentence = start, [], True
    for p in parts:
        d = seconds * (len(p) + 3) / total
        c = p.strip(",;:.")
        res.append(((c[:1].upper() + c[1:]) if new_sentence else c, round(t, 2), round(t + d, 2)))
        new_sentence = p.rstrip().endswith((".", "?", "!"))
        t += d
    return res


def plan(promo, voice, footage):
    t, out = 0.0, []
    for i, s in enumerate(promo["scenes"]):
        vo = voice["lines"][s["id"]]["seconds"]
        dur = max(LEAD + vo + TAIL, 2.6 if s["kind"] != "footage" else 3.2)
        out.append({**s, "vo": vo, "dur": round(dur, 2), "start": round(t, 2)})
        t += dur - XF
    return out, round(t + XF, 2)


# ---------- scene render ----------
def scene_video(s, tmp, footage_dir, footage, promo):
    i, dur = s["id"], s["dur"]
    bg, mask, bezel = (os.path.join(tmp, n) for n in ("bg.png", "mask.png", "bezel.png"))
    big = 112 if s["kind"] != "footage" else 70
    tps, lh = title_pngs(s["title"], os.path.join(tmp, f"t-{i}"), big)
    inputs = ["-loop", "1", "-t", f"{dur}", "-i", bg]
    fc, last, n = [f"[0:v]scale={W * 1.06:.0f}:-2,zoompan=z='1+0.0004*on':d=1:s={W}x{H}:fps={FPS},setsar=1,format=rgba[base]"], "base", 1
    ty = 112 if s["kind"] == "footage" else 330
    if s["kind"] != "footage":   # hook and CTA: the app card rises from the bottom, half visible, under the words
        still = os.path.join(tmp, "app-still.png")
        inputs += ["-loop", "1", "-i", still, "-loop", "1", "-i", mask, "-loop", "1", "-i", bezel]
        y0 = 1150
        fc += [f"[1:v]format=rgba,trim=0:{dur},setpts=PTS-STARTPTS[f]", f"[2:v]format=gray,trim=0:{dur},setpts=PTS-STARTPTS[m]",
               "[f][m]alphamerge[scr]", f"[3:v]trim=0:{dur},setpts=PTS-STARTPTS[bz]",
               f"[{last}][scr]overlay=x={PHONE_X}:y='{y0}+160*pow(max(0,1-t/0.7),2)'[s1]",
               f"[s1][bz]overlay=x={PHONE_X}-{s['_bzoff']}:y='{y0}-{s['_bzoff']}+160*pow(max(0,1-t/0.7),2)'[s2]"]
        last, n = "s2", 4
    if s["kind"] == "footage":
        c = footage["clips"][s["footage"]]
        inputs += ["-ss", f"{c['start']}", "-i", os.path.join(footage_dir, c["file"]), "-loop", "1", "-i", mask,
                   "-loop", "1", "-i", bezel]
        fy = int(s.get("focus_y", 60)) * 2   # footage is 2x
        fc += [f"[1:v]fps={FPS},crop={CROP_W * 2}:{CROP_H * 2}:0:{fy},scale={SCREEN_W}:{SCREEN_H}:flags=lanczos,tpad=stop_mode=clone:stop_duration={dur},trim=0:{dur},"
               f"setpts=PTS-STARTPTS,format=rgba[f]",
               f"[2:v]format=gray,trim=0:{dur},setpts=PTS-STARTPTS[m]", "[f][m]alphamerge[scr]",
               f"[3:v]trim=0:{dur},setpts=PTS-STARTPTS[bz]",
               f"[{last}][scr]overlay=x={PHONE_X}:y='{PHONE_Y}+70*pow(max(0,1-t/0.5),2)':shortest=1[s1]",
               f"[s1][bz]overlay=x={PHONE_X}-{s['_bzoff']}:y='{PHONE_Y}-{s['_bzoff']}+70*pow(max(0,1-t/0.5),2)'[s2]"]
        last, n = "s2", 4
        sx, sy = SCREEN_W / CROP_W, SCREEN_H / CROP_H
        for k, tp_ in enumerate(c.get("taps", [])):   # touch ripple where the finger tapped, if it is inside the card
            x = PHONE_X + tp_["x"] * sx - 60
            y = PHONE_Y + (tp_["y"] - fy / 2) * sy - 60
            if not (PHONE_X - 60 <= x <= PHONE_X + SCREEN_W - 60 and PHONE_Y - 60 <= y <= PHONE_Y + SCREEN_H - 60):
                continue
            t0 = max(0.0, tp_["t"] - 0.15)
            inputs += ["-loop", "1", "-i", os.path.join(tmp, "ripple.png")]
            fc += [f"[{n}:v]format=rgba,trim=0:{dur},setpts=PTS-STARTPTS,fade=t=in:st={t0:.2f}:d=0.12:alpha=1,"
                   f"fade=t=out:st={t0 + 0.35:.2f}:d=0.3:alpha=1[rp{k}]",
                   f"[{last}][rp{k}]overlay=x={x:.0f}:y={y:.0f}:enable='between(t,{t0:.2f},{t0 + 0.7:.2f})'[r{k}]"]
            last, n = f"r{k}", n + 1
    for k, tp in enumerate(tps):
        st = 0.1 + 0.3 * k
        inputs += ["-loop", "1", "-i", tp]
        fc += [f"[{n}:v]format=rgba,fade=t=in:st={st}:d=0.35:alpha=1,trim=0:{dur},setpts=PTS-STARTPTS[tt{k}]",
               f"[{last}][tt{k}]overlay=x=0:y='{ty + k * lh}+36*pow(max(0,1-(t-{st})/0.4),2)'[h{k}]"]
        last, n = f"h{k}", n + 1
    if s["kind"] == "cta":
        cp = os.path.join(tmp, "cta.png")
        cta_png(promo["link"], cp)
        inputs += ["-loop", "1", "-i", cp]
        fc += [f"[{n}:v]format=rgba,fade=t=in:st=0.5:d=0.4:alpha=1,trim=0:{dur},setpts=PTS-STARTPTS[ct]",
               f"[{last}][ct]overlay=x=0:y=600[s4]"]
        last, n = "s4", n + 1
    caps = []
    for k, (txt, a, b) in enumerate(caption_times(s["say"], LEAD, s["vo"]) if s["kind"] == "footage" else []):
        cpath = os.path.join(tmp, f"c-{i}-{k}.png")
        cw = caption_png(txt, cpath)
        inputs += ["-loop", "1", "-i", cpath]
        cy = 378  # under the headline, above the phone: never covers the app's buttons
        fc += [f"[{n}:v]format=rgba,trim=0:{dur},setpts=PTS-STARTPTS[c{k}]",
               f"[{last}][c{k}]overlay=x={(W - cw) // 2}:y={cy}:enable='between(t,{a},{b})'[k{k}]"]
        last, n = f"k{k}", n + 1
        caps.append({"text": txt, "at": round(s["start"] + a, 2), "to": round(s["start"] + b, 2)})
    fc.append(f"[{last}]format=yuv420p[v]")
    out = os.path.join(tmp, f"scene-{i}.mp4")
    run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(fc), "-map", "[v]", "-t", f"{dur}",
         "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", out])
    return out, caps


def join_video(parts, scenes, out):
    inputs = []
    for p in parts:
        inputs += ["-i", p]
    fc, last, off = [], "0:v", 0.0
    for k in range(1, len(parts)):
        off += scenes[k - 1]["dur"] - XF
        kind = "smoothleft" if scenes[k]["kind"] == "footage" and scenes[k - 1]["kind"] == "footage" else "fade"
        fc.append(f"[{last}][{k}:v]xfade=transition={kind}:duration={XF}:offset={off:.2f}[x{k}]")
        last = f"x{k}"
    run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(fc), "-map", f"[{last}]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", out])


def mix_audio(scenes, voice_dir, voice, music, total, out):
    inputs, fc, labels = [], [], []
    for k, s in enumerate(scenes):
        inputs += ["-i", os.path.join(voice_dir, voice["lines"][s["id"]]["file"])]
        ms = int((s["start"] + LEAD) * 1000)
        fc.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[v{k}]")
        labels.append(f"[v{k}]")
    fc.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0,apad,atrim=0:{total}[vo]")
    if music:
        m = len(scenes)
        inputs += ["-stream_loop", "-1", "-i", music]
        fc += ["[vo]asplit=2[vo1][vo2]",
               f"[{m}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{total},volume=0.28,"
               f"afade=t=in:d=1,afade=t=out:st={max(0, total - 1.5)}:d=1.5[mu]",
               "[mu][vo2]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[duck]",
               "[vo1][duck]amix=inputs=2:normalize=0[mix]"]
        src = "mix"
    else:
        src = "vo"
    fc.append(f"[{src}]loudnorm=I=-14:TP=-1.5:LRA=9[a]")
    run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(fc), "-map", "[a]",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out])


def build(promo_path, footage_dir, voice_dir, out, music=None, music_credit=None):
    promo = json.load(open(promo_path, encoding="utf-8"))
    footage = json.load(open(os.path.join(footage_dir, "footage.json"), encoding="utf-8"))
    voice = json.load(open(os.path.join(voice_dir, "voice.json"), encoding="utf-8"))
    tmp = tempfile.mkdtemp(prefix="promo-")
    background(os.path.join(tmp, "bg.png"))
    app_still(footage_dir, footage, os.path.join(tmp, "app-still.png"))
    ripple_png(os.path.join(tmp, "ripple.png"))
    bzoff = phone_parts(os.path.join(tmp, "mask.png"), os.path.join(tmp, "bezel.png"))
    scenes, total = plan(promo, voice, footage)
    parts, captions = [], []
    for s in scenes:
        s["_bzoff"] = bzoff
        p, caps = scene_video(s, tmp, footage_dir, footage, promo)
        parts.append(p)
        captions += caps
    vid, aud = os.path.join(tmp, "v.mp4"), os.path.join(tmp, "a.m4a")
    join_video(parts, scenes, vid)
    mix_audio(scenes, voice_dir, voice, music, total, aud)
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-i", aud, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "copy", "-shortest", "-movflags", "+faststart", out])
    foot = sum(s["dur"] for s in scenes if s["kind"] == "footage")
    manifest = {"file": os.path.basename(out), "seconds": total, "voice": voice["engine"],
                "music": music_credit or ("none" if not music else os.path.basename(music)),
                "footage_seconds": round(foot, 2), "scenes": [{k: s[k] for k in ("id", "kind", "start", "dur", "say", "title")}
                                                             for s in scenes],
                "captions": captions, "link": promo["link"], "product": promo["product"]}
    json.dump(manifest, open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return manifest


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--promo", required=True)
    ap.add_argument("--footage", required=True)
    ap.add_argument("--voice", required=True)
    ap.add_argument("--music")
    ap.add_argument("--music-credit")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    m = build(a.promo, a.footage, a.voice, a.out, a.music, a.music_credit)
    print(json.dumps({k: m[k] for k in ("seconds", "voice", "music", "footage_seconds")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
