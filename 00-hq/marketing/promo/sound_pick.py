"""Fetches candidate tracks and sounds from Mixkit and scores the music with CLAP, so the pick rests on more than a title.

Licences read at mixkit.co/license on 25 Dec 2026: Stock Music Free License (social posts, online ads, YouTube; not TV,
radio, games or a music-only release) and Sound Effects Free License. Raw files may not be passed on alone, so the
workflow encrypts them before they leave the runner.
"""
import json
import pathlib
import sys
import urllib.request

import librosa
import numpy as np
import torch
from transformers import ClapModel, ClapProcessor

MUSIC = {"1167": "Close Up", "33": "Motivating Mornings", "34": "Raising Me Higher", "440": "Infinity", "801": "Happy Home",
         "963": "Just Keep Walking", "729": "Pop Track 03", "480": "Curiosity", "834": "It's Love", "1154": "Reaching Out",
         "724": "PlaceIt World 01", "102": "Stylz", "175": "Digital Clouds", "31": "Dreaming Big", "726": "Uplifting Bass"}
SOUNDS = ["1109", "2568", "1113", "1124", "3124", "2578", "3005", "1489", "1490", "1491", "1120", "2582", "221"]
WANT = ["bright modern upbeat instrumental music for a technology product video", "warm light optimistic background music with piano and claps",
        "clean professional corporate explainer video music"]
AVOID = ["a person singing vocals", "dark heavy aggressive music", "cheap video game midi music", "sad slow music"]
out = pathlib.Path(sys.argv[1])
(out / "music").mkdir(parents=True, exist_ok=True)
(out / "sfx").mkdir(exist_ok=True)


def fetch(url: str, to: pathlib.Path) -> bool:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        to.write_bytes(urllib.request.urlopen(req, timeout=60).read())
        return to.stat().st_size > 2000
    except OSError as err:
        print("missed", url, err)
        return False


for s in SOUNDS:
    base = f"https://assets.mixkit.co/active_storage/sfx/{s}/{s}"
    if not fetch(base + ".wav", out / "sfx" / f"{s}.wav"):
        fetch(base + "-preview.mp3", out / "sfx" / f"{s}.mp3")
model, proc = ClapModel.from_pretrained("laion/clap-htsat-unfused").eval(), ClapProcessor.from_pretrained("laion/clap-htsat-unfused")
report = {}
for k, name in MUSIC.items():
    f = out / "music" / f"{k}.mp3"
    if not fetch(f"https://assets.mixkit.co/music/{k}/{k}.mp3", f):
        continue
    y, sr = librosa.load(f, sr=48000, mono=True)
    clips = [y[i * sr:(i + 10) * sr] for i in (0, 20, 45, 70) if (i + 10) * sr <= len(y)]
    with torch.no_grad():
        sims = model(**proc(text=WANT + AVOID, audio=clips, sampling_rate=sr, return_tensors="pt", padding=True)).logits_per_audio / model.logit_scale_a.exp()
    sims = sims.numpy()
    tempo = float(np.atleast_1d(librosa.beat.beat_track(y=y[: 60 * sr], sr=sr)[0])[0])
    rms = [round(float(20 * np.log10(np.sqrt((y[i * sr:(i + 5) * sr] ** 2).mean()) + 1e-6)), 1) for i in range(0, min(90, len(y) // sr - 5), 5)]
    report[k] = {"name": name, "want": round(float(sims[:, :3].mean()), 3), "avoid": [round(float(v), 3) for v in sims[:, 3:].mean(0)],
                 "net": round(float(sims[:, :3].mean() - sims[:, 3:].max(1).mean()), 3), "tempo": round(tempo, 1), "seconds": round(len(y) / sr), "level_per_5s": rms}
    print("TRACK", k, json.dumps(report[k]), flush=True)
(out / "report.json").write_text(json.dumps(report, indent=1))
