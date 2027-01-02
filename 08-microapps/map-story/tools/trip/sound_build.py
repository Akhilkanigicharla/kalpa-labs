"""Makes the trip maker's built-in music and trip sounds. sound_build.py <source folder> <out folder>
Every source is CC0 1.0 (read at the source on 25 and 31 Dec 2026, see SOUND.md). Needs ffmpeg and numpy."""
import glob
import os
import re
import subprocess as sp
import sys

import numpy as np

SRC, OUT = sys.argv[1:3]
SR = 48000
# name: (file, second of the last hit). The maker lines that hit up with the closing map.
MUSIC = {"upbeat": ("upbeat_Inspiration.mp3", 130.4), "relaxed": ("upbeat_City_Sunshine.mp3", 181.0), "cinematic": ("epic_Adventure.mp3", 81.3)}


def ff(args, data=None):
    return sp.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", *args], input=data, capture_output=True, check=True, timeout=300).stdout


def load(pat, start=0.0, dur=None, af="anull"):
    path = sorted(glob.glob(os.path.join(SRC, "**", pat), recursive=True))[0]
    cut = ["-t", str(dur)] if dur else []
    return np.frombuffer(ff(["-ss", str(start), *cut, "-i", path, "-af", af, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]), np.float32).reshape(-1, 2).copy()


def level(x, db):
    return x * 10 ** ((db - 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)) / 20)


def fade(x, a, b):
    e = np.ones(len(x))
    a, b = int(a * SR), int(b * SR)
    if a:
        e[:a] = np.sin(np.linspace(0, np.pi / 2, a))
    if b:
        e[-b:] = np.cos(np.linspace(0, np.pi / 2, b))
    return x * e[:, None]


def lay(seconds, *parts):
    """parts = (sound, at second, rms dB, fade in, fade out)"""
    bus = np.zeros((int(seconds * SR), 2))
    for x, at, db, a, b in parts:
        i = int(at * SR)
        n = min(len(x), len(bus) - i)
        bus[i:i + n] += fade(level(x[:n], db), a, b)
    return bus


def again(x, seconds, over=0.35):
    """Repeats a short sound with soft joins until it lasts long enough."""
    n, k = int(seconds * SR), int(over * SR)
    out = np.zeros((n + len(x), 2))
    at = 0
    while at < n:
        out[at:at + len(x)] += fade(x, over, over)
        at += len(x) - k
    return out[:n]


def save(x, name, rate, db=None):
    if db is not None:
        x = level(x, db)
    x = x * min(1, 0.89 / (np.abs(x).max() + 1e-9))
    out = os.path.join(OUT, f"{name}.mp3")
    ff(["-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-map_metadata", "-1", "-b:a", rate, out], x.astype(np.float32).tobytes())
    print(f"{name:10} {len(x) / SR:6.1f} s  {os.path.getsize(out) // 1000:5} KB  peak {np.abs(x).max():.2f}")


def music():
    for name, (f, end) in MUSIC.items():
        x = load(f, 0, end + 4.0, "highpass=f=30")
        r = sp.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "ebur128", "-f", "null", "-"], input=x.tobytes(), capture_output=True, check=True, timeout=300).stderr.decode()
        lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
        save(fade(x * 10 ** ((-16 - lufs) / 20), 0.02, 1.2), name, "128k")


def trip():
    low = "highpass=f=90,lowpass=f=6000"
    road = load("VEHInt*", 10, 40, low)
    away, truck, bike = load("VEHCar*Drive_Away*", 3, 11, low), load("VEHBy*Truck*", 1.0, 8.5, low), load("VEHMoto*", 2.2, 6.4, low)
    rail = load("TRNDiesl*", 0, 60, "highpass=f=80,lowpass=f=7500")
    waves = [load(p) for p in ("oga_beach*wave_01*flac", "oga_beach*wave_02*flac", "oga_water*wave_02*flac")]
    sea = lay(12, *[(waves[k % 3], 1.75 * k, -22, 0.7, 0.9) for k in range(6)])
    save(lay(12, (road[:12 * SR], 0, -25, 0.4, 0.8), (away, 0, -21, 0.15, 2.5)), "s-car", "96k", -20)
    save(lay(12, (road[14 * SR:], 0, -24, 0.4, 0.8), (truck, 0, -21, 0.5, 2.0)), "s-bus", "96k", -20)
    save(lay(12, (road[:12 * SR], 0, -30, 0.4, 0.8), (bike, 0, -21, 0.3, 1.0), (bike, 5.6, -22, 0.9, 0.9)), "s-bike", "96k", -20)
    save(lay(12, (rail[int(8.2 * SR):int(13.5 * SR)], 0, -20, 0.2, 1.2), (rail[30 * SR:], 0.3, -23, 0.8, 0.8)), "s-train", "96k", -20)
    save(lay(12, (load("AEROMil*", 0.6, 12, "highpass=f=70,lowpass=f=5000"), 0, -21, 0.6, 2.0)), "s-plane", "96k", -20)
    save(sea, "s-boat", "96k", -20)
    save(lay(12, (load("BELLMisc*"), 0.2, -24, 0.01, 0.3), (road[20 * SR:], 0, -38, 0.6, 0.8)), "s-bicycle", "96k", -27)
    save(lay(12, (again(load("FEETHmn*", 0, None, "highpass=f=120"), 12), 0, -22, 0.2, 0.6)), "s-walk", "96k", -22)
    save(fade(load("WHSH*", 0, None, "lowpass=f=3800"), 0.05, 0.25), "s-arrive", "96k", -22)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    music()
    trip()
