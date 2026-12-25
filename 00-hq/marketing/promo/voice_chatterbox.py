"""The same lines in Chatterbox (Resemble AI, MIT), its own built-in voice, CPU. Nobody's voice is copied."""
import json
import pathlib
import sys

import soundfile as sf
import torch
from chatterbox.tts import ChatterboxTTS

script, out = json.loads(pathlib.Path(sys.argv[1]).read_text()), pathlib.Path(sys.argv[2]) / "chatterbox"
out.mkdir(parents=True, exist_ok=True)
load = torch.load
torch.load = lambda *a, **k: load(*a, **{**k, "map_location": "cpu"})
model = ChatterboxTTS.from_pretrained(device="cpu")
for line in script["lines"]:
    torch.manual_seed(11)
    audio = model.generate(line["text"], exaggeration=0.45, cfg_weight=0.5).squeeze().numpy()
    sf.write(out / f"{line['id']}.wav", audio, model.sr)
    print("chatterbox", line["id"], round(len(audio) / model.sr, 2), "s", flush=True)
