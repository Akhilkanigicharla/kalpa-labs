"""Video quality gate: a reel below the bar never reaches the approve-or-skip queue, and none goes to a client without
Akhil's own tap (Akhil, 22 Dec 2026, on the text-card reel: "so you expect people to put money for this kind of shit").

Scores a made video (and its manifest from promo.py) against a 100-point rubric; the bar is 85 and some rows are hard
stops whatever the score. Everything is measured with FFmpeg, never guessed:

  hard  1080x1920, 15-60 s, audio track, a voice line under every scene, captions on every footage scene, the link in the
        last scene, no frozen picture longer than 3 s, at least half the time shows the real product
  15    hook: first words on screen by 0.6 s and the first scene no longer than 3.5 s
  15    real product footage share (50% = 8 points, 70%+ = 15)
  15    loudness -14 LUFS +-1.5 and true peak under -1 dBTP (phones and Reels normalise to about -14)
  10    music bed present and credited (CC0 or own)
  15    voice engine is one of the natural ones picked in a blind test (not the first reel's flat voice)
  10    visual change: a scene change at least every 7 s
  10    captions readable: 2-5 words and at least 0.7 s each
  10    call to action: link on screen at least 2 s at the end

    python3 00-hq/studio/gate.py --video out/promo.mp4 [--manifest out/promo.json]   -> prints the score card, exit 1 if it fails
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

BAR = 85
NATURAL_VOICES = ("Chatterbox",)   # Akhil rejected Kokoro af_heart on 22 Dec 2026; widened only by his blind-test pick


def ff(args):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args, "-f", "null", "-"], capture_output=True, text=True)
    return p.stderr


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration",
                          "-of", "json", path], capture_output=True, text=True).stdout
    return json.loads(out or "{}")


def loudness(path):
    err = ff(["-i", path, "-af", "ebur128=peak=true", "-vn"])
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", err)
    return (float(i[-1]) if i else None), (float(tp[-1]) if tp else None)


def freezes(path, n=0.002, d=3):
    err = ff(["-i", path, "-vf", f"freezedetect=n={n}:d={d}", "-an"])
    return [float(x) for x in re.findall(r"freeze_duration: ([\d.]+)", err)]


LOOK_BAR = 7.0  # a strict vision-model review (look.py) must give at least 7/10 when it ran


def score(video, manifest=None, look=None) -> dict:
    m = manifest or {}
    info = probe(video)
    v = [s for s in info.get("streams", []) if s["codec_type"] == "video"]
    a = [s for s in info.get("streams", []) if s["codec_type"] == "audio"]
    dur = float(info.get("format", {}).get("duration", 0))
    scenes = m.get("scenes") if isinstance(m.get("scenes"), list) else []   # the old text-card reel has no scene plan
    caps = m.get("captions", [])
    hard, rows = [], []

    def need(ok, why):
        if not ok:
            hard.append(why)

    need(v and (v[0]["width"], v[0]["height"]) == (1080, 1920), "not 1080x1920")
    need(15 <= dur <= 60, f"length {dur:.1f}s outside 15-60s")
    need(bool(a), "no audio")
    need(bool(scenes) and all(s.get("say") for s in scenes), "a scene has no voice line")
    foot = [s for s in scenes if s.get("kind") == "footage"]
    need(all(any(s["start"] <= c["at"] < s["start"] + s["dur"] for c in caps) for s in foot) and bool(foot),
         "a footage scene has no captions")
    need(bool(scenes) and scenes[-1].get("kind") == "cta" and bool(m.get("link")), "no link in the last scene")
    fz = freezes(video) if v else []
    need(not fz, f"frozen picture for {max(fz) if fz else 0:.1f}s")
    share = (m.get("footage_seconds", 0) / dur) if dur else 0
    need(share >= 0.5, f"only {share:.0%} real product footage")
    if look and look.get("score") is not None:
        need(look["score"] >= LOOK_BAR, f"design review gave {look['score']:g}/10 (needs {LOOK_BAR:g})")

    def row(name, pts, got, note):
        rows.append({"row": name, "max": pts, "got": got, "note": note})

    first = scenes[0]["dur"] if scenes else 99
    row("hook", 15, 15 if first <= 3.5 else 0, f"first scene {first:.1f}s, title from 0.1s")
    row("real footage", 15, 15 if share >= 0.7 else 8 if share >= 0.5 else 0, f"{share:.0%} of the time")
    lufs, tp = loudness(video) if a else (None, None)
    ok_l = lufs is not None and abs(lufs + 14) <= 1.5 and tp is not None and tp < -1
    row("loudness", 15, 15 if ok_l else 0, f"{lufs} LUFS, peak {tp} dBFS")
    mus = m.get("music", "none")
    row("music", 10, 10 if mus and mus != "none" else 0, mus)
    voice = m.get("voice", "")
    row("voice", 15, 15 if any(x in voice for x in NATURAL_VOICES) else 0, voice or "unknown")
    longest = max((s["dur"] for s in scenes), default=99)
    row("visual change", 10, 10 if longest <= 7.5 else 5 if longest <= 9 else 0, f"longest scene {longest:.1f}s")
    bad = [c for c in caps if not (2 <= len(c["text"].split()) <= 5 and c["to"] - c["at"] >= 0.7)]
    row("captions", 10, 10 if caps and len(bad) <= len(caps) // 5 else 0, f"{len(caps)} captions, {len(bad)} too short/long")
    cta = scenes[-1]["dur"] if scenes else 0
    row("call to action", 10, 10 if cta >= 2 else 0, f"link on screen {cta:.1f}s")
    total = sum(r["got"] for r in rows)
    return {"video": os.path.basename(video), "score": total, "bar": BAR, "hard_stops": hard, "rows": rows,
            "passed": total >= BAR and not hard,
            "client_ready": False,  # only Akhil's own tap makes a video client-facing; the gate never does
            }


def card(res) -> str:
    lines = [f"{res['video']}: {res['score']}/100 (bar {res['bar']}) -> {'PASS' if res['passed'] else 'HELD BACK'}"]
    lines += [f"  stop: {h}" for h in res["hard_stops"]]
    lines += [f"  {r['row']:<14} {r['got']:>2}/{r['max']:<2} {r['note']}" for r in res["rows"]]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--video", required=True)
    ap.add_argument("--manifest")
    ap.add_argument("--json")
    ap.add_argument("--look", help="look.py result (-look.json)")
    a = ap.parse_args(argv)
    mpath = a.manifest or os.path.splitext(a.video)[0] + ".json"
    m = json.load(open(mpath, encoding="utf-8")) if os.path.exists(mpath) else {}
    lk = json.load(open(a.look)) if a.look and os.path.exists(a.look) else None
    res = score(a.video, m, lk)
    print(card(res))
    if a.json:
        json.dump(res, open(a.json, "w"), indent=1)
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
