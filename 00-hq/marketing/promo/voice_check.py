"""Listens back: whisperX (BSD-2) writes what it hears in each line plus word times; a wrong word is printed."""
import json
import pathlib
import re
import sys

import whisperx

script, out = json.loads(pathlib.Path(sys.argv[1]).read_text()), pathlib.Path(sys.argv[2])
model = whisperx.load_model("small.en", "cpu", compute_type="int8")
align, meta = whisperx.load_align_model(language_code="en", device="cpu")
plain = lambda s: re.sub(r"[^a-z' ]", "", s.lower().replace("-", " ")).split()  # noqa: E731
for folder in sorted(p for p in out.iterdir() if p.is_dir()):
    words, wrong = {}, 0
    for line in script["lines"]:
        audio = whisperx.load_audio(str(folder / f"{line['id']}.wav"))
        heard = " ".join(s["text"].strip() for s in model.transcribe(audio, language="en")["segments"])
        dur = len(audio) / 16000
        res = whisperx.align([{"text": line["text"], "start": 0, "end": dur}], align, meta, audio, "cpu")
        words[line["id"]] = {"duration": dur, "heard": heard,
                             "words": [{k: w.get(k) for k in ("word", "start", "end", "score")} for w in res["word_segments"]]}
        if plain(heard) != plain(line["text"]):
            wrong += 1
            print("DIFFERENT", folder.name, line["id"], "| script:", line["text"], "| heard:", heard)
    (folder / "words.json").write_text(json.dumps(words, indent=1))
    print(folder.name, "lines that differ:", wrong, "of", len(script["lines"]))
