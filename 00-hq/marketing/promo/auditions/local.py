"""Voice auditions made on the runner itself. No real person is copied: each voice is designed from words or comes with the
model. usage: local.py <voxcpm|qwen> <out>"""
import pathlib
import sys
import time

import soundfile as sf
import torch

which, out = sys.argv[1], pathlib.Path(sys.argv[2])
torch.set_num_threads(4)
TEXT = [
    "So... you've got twelve tabs open, and Chrome just closes. All of it. Gone.",
    "With Tab Lifeboat, you press Restore, and... oh, there they are! Every single one.",
    "Same groups, same colours. It's been saving a copy every five minutes, so you didn't have to do a thing.",
]
WHOLE = " ".join(TEXT)
t0 = time.time()


def save(name, take, wav, rate):
    folder = out / name
    folder.mkdir(parents=True, exist_ok=True)
    sf.write(folder / f"whole-{take}.wav", wav, rate)
    print("OK", name, take, round(len(wav) / rate, 1), "s of sound after", round(time.time() - t0), "s", flush=True)


if which == "voxcpm":
    from voxcpm import VoxCPM
    m = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, optimize=False)
    rate = m.tts_model.sample_rate
    VOICES = {
        "vox-british-woman": "A British woman in her thirties, warm and relaxed, chatting to a friend across a kitchen table, a small smile in her voice, natural pauses",
        "vox-american-man": "An American man in his thirties, low and friendly, talking casually to a friend, unhurried, slightly amused",
        "vox-indian-woman": "An Indian woman in her late twenties speaking English, bright, friendly and conversational, like a voice note to a friend",
    }
    for take in range(1, 4):
        for name, who in VOICES.items():
            torch.manual_seed(take * 11)
            save(name, take, m.generate(text=f"({who}){WHOLE}", cfg_value=2.0, inference_timesteps=10), rate)
else:
    from qwen_tts import Qwen3TTSModel
    m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.float32)
    VOICES = {
        "qwen-woman": "Female, early thirties, American accent. Warm, slightly husky, close to the microphone. She talks to a good friend: relaxed, uneven pace, small pauses, a hint of a laugh when the good news comes. Never sounds like an announcer.",
        "qwen-man": "Male, mid thirties, light British accent. Easy, dry humour, low voice. He explains something to a friend over coffee, with natural pauses and stress on the words that matter. Never sounds like an announcer.",
    }
    for take in range(1, 4):
        for name, who in VOICES.items():
            torch.manual_seed(take * 7)
            wavs, rate = m.generate_voice_design(text=WHOLE, language="English", instruct=who)
            save(name, take, wavs[0], rate)
