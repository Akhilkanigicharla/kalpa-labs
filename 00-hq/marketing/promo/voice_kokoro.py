"""Voice-over for a promo video: script JSON -> one WAV per line and voice (Kokoro-82M, Apache-2.0, CPU)."""
import json
import pathlib
import sys

import numpy as np
import soundfile as sf
from kokoro import KPipeline

script, out = json.loads(pathlib.Path(sys.argv[1]).read_text()), pathlib.Path(sys.argv[2])
for voice in sys.argv[3:]:
    pipe = KPipeline(lang_code=voice[0], repo_id="hexgrad/Kokoro-82M")
    (out / voice).mkdir(parents=True, exist_ok=True)
    for line in script["lines"]:
        audio = np.concatenate([np.asarray(r.audio) for r in pipe(line.get("say", line["text"]), voice=voice, speed=1.0)])
        sf.write(out / voice / f"{line['id']}.wav", audio, 24000)
        print(voice, line["id"], round(len(audio) / 24000, 2), "s")
