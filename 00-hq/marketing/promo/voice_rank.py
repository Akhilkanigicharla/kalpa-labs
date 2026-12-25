"""How natural does each voice sound? UTMOS22 (MIT) guesses the score people would give, 1 to 5. A guess, not ears."""
import pathlib
import statistics
import sys

import librosa
import torch

judge = torch.hub.load("tarepan/SpeechMOS:v1.2.0", "utmos22_strong", trust_repo=True)
for folder in sorted(p for p in pathlib.Path(sys.argv[1]).iterdir() if p.is_dir()):
    marks = []
    for wav in sorted(folder.glob("*.wav")):
        audio, rate = librosa.load(wav, sr=None, mono=True)
        marks.append(judge(torch.from_numpy(audio).unsqueeze(0), rate).item())
    (folder / "naturalness.txt").write_text(f"{statistics.mean(marks):.3f} {[round(m, 2) for m in marks]}")
    print("NATURAL", folder.name, round(statistics.mean(marks), 3), "lowest", round(min(marks), 2))
