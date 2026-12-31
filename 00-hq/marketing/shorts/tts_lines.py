"""Speak each line of a short's plan with Indic Parler-TTS (Apache-2.0, AI4Bharat), Indian-English voices.

Usage:  python3 tts_lines.py plan.json out_dir
Writes out_dir/line00.wav, line01.wav ... one per plan["lines"][i]["say"].
Install once:  pip install git+https://github.com/huggingface/parler-tts.git soundfile
The model card lists Thoma and Mary as the recommended English voices; the plan's "voice" names one.
Runs on a CPU (slow but fine for a 25-second script); a GPU is used when there is one.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import soundfile as sf
import torch
from parler_tts import ParlerTTSForConditionalGeneration
from transformers import AutoTokenizer

MODEL = "ai4bharat/indic-parler-tts"


def main(plan_path: str, out_dir: str) -> None:
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    dev = "cuda:0" if torch.cuda.is_available() else "cpu"
    model = ParlerTTSForConditionalGeneration.from_pretrained(MODEL).to(dev)
    tok = AutoTokenizer.from_pretrained(MODEL)
    dtok = AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path)
    desc = plan.get("voice_description") or (
        f"{plan.get('voice', 'Thoma')} speaks in a warm, friendly and slightly expressive tone at a moderate pace, "
        "like a senior explaining to a junior. Very clear audio, close up, no background noise.")
    d = dtok(desc, return_tensors="pt").to(dev)
    for i, line in enumerate(plan["lines"]):
        torch.manual_seed(int(plan.get("seed", 7)))   # same seed each line keeps the voice steady
        p = tok(line["say"], return_tensors="pt").to(dev)
        wav = model.generate(input_ids=d.input_ids, attention_mask=d.attention_mask,
                             prompt_input_ids=p.input_ids, prompt_attention_mask=p.attention_mask)
        path = out / f"line{i:02d}.wav"
        sf.write(path, wav.cpu().numpy().squeeze(), model.config.sampling_rate)
        print(path, flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
