"""Voice-over lines with free open TTS, run in its own virtual env per engine (their pins clash).

Engines (licences checked on the Hugging Face Hub, 22 Dec 2026):
  chatterbox  ResembleAI/chatterbox, MIT (code and weights), English; expressive, our default for English reels
  kokoro      hexgrad/Kokoro-82M, Apache-2.0, English; fast, flatter delivery (the first reel used it)
Left out: F5-TTS and Fish Speech (weights are non-commercial), ChatTTS (AGPL code, non-commercial weights).
Telugu/Hindi stay on ai4bharat Indic Parler-TTS (Apache-2.0) in 01-botbhai/botbhai/social/voiceover.py.

    python voice.py --engine chatterbox --lines lines.json --out vo/        -> vo/<id>.wav + vo/voice.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys


def kokoro(lines: dict, out: str, voice: str = "af_heart") -> dict:
    import numpy as np
    import soundfile as sf
    from kokoro import KPipeline
    pipe = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
    res = {}
    for k, text in lines.items():
        parts = [a for _, _, a in pipe(text, voice=voice, speed=0.95)]
        audio = np.concatenate([p.numpy() if hasattr(p, "numpy") else p for p in parts])
        path = os.path.join(out, f"{k}.wav")
        sf.write(path, audio, 24000)
        res[k] = {"file": os.path.basename(path), "seconds": round(len(audio) / 24000, 2)}
    return {"engine": f"Kokoro-82M {voice}", "lines": res}


def chatterbox(lines: dict, out: str, exaggeration: float = 0.5, cfg: float = 0.45) -> dict:
    import torch
    import torchaudio as ta
    from chatterbox.tts import ChatterboxTTS
    torch.manual_seed(7)  # same take every run
    model = ChatterboxTTS.from_pretrained(device="cpu")
    res = {}
    for k, text in lines.items():
        wav = model.generate(text, exaggeration=exaggeration, cfg_weight=cfg)
        path = os.path.join(out, f"{k}.wav")
        ta.save(path, wav, model.sr)
        res[k] = {"file": os.path.basename(path), "seconds": round(wav.shape[-1] / model.sr, 2)}
    return {"engine": f"Chatterbox (ResembleAI, MIT) exaggeration {exaggeration}", "lines": res}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--engine", choices=["kokoro", "chatterbox"], required=True)
    ap.add_argument("--lines", required=True, help='JSON {"id": "text"}')
    ap.add_argument("--out", required=True)
    ap.add_argument("--voice", default="af_heart", help="kokoro voice")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    lines = json.load(open(a.lines, encoding="utf-8"))
    meta = kokoro(lines, a.out, a.voice) if a.engine == "kokoro" else chatterbox(lines, a.out)
    json.dump(meta, open(os.path.join(a.out, "voice.json"), "w"), indent=1)
    print(json.dumps(meta))
    return 0


if __name__ == "__main__":
    sys.exit(main())
