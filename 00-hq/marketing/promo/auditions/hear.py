"""Listens back to every audition: what was said, when, and how lively the pitch is. usage: hear.py <folder with takes>"""
import json
import pathlib
import subprocess
import sys

import librosa
import numpy as np
from faster_whisper import WhisperModel

root = pathlib.Path(sys.argv[1])
m = WhisperModel("small.en", device="cpu", compute_type="int8")
rows = {}
for f in sorted(root.rglob("*.wav")):
    tmp = "/tmp/a.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(f), "-ac", "1", "-ar", "16000", tmp], check=True)
    seg, _ = m.transcribe(tmp, language="en", word_timestamps=True, beam_size=5, condition_on_previous_text=False)
    words = [dict(w=w.word.strip(), s=round(w.start, 2), e=round(w.end, 2), p=round(w.probability, 2)) for s in seg for w in s.words]
    y, sr = librosa.load(tmp, sr=16000)
    f0, voiced, _ = librosa.pyin(y, fmin=65, fmax=420, sr=sr, frame_length=1024)
    f0 = f0[voiced & ~np.isnan(f0)]
    st = 12 * np.log2(f0 / np.median(f0)) if len(f0) else np.zeros(1)
    rows[str(f.relative_to(root))] = dict(seconds=round(len(y) / sr, 2), said=" ".join(w["w"] for w in words), pitch=round(float(np.median(f0)) if len(f0) else 0),
                                          range_semitones=round(float(np.percentile(st, 95) - np.percentile(st, 5)), 1), words=words)
    print(f.relative_to(root), rows[str(f.relative_to(root))]["said"], flush=True)
(root / "heard.json").write_text(json.dumps(rows, indent=1))
