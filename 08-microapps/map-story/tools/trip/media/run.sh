#!/usr/bin/env bash
# Step 3: fetch candidate tracks (CC0 ones and Mixkit's), score each against plain descriptions with an open audio model, keep the best CC0 files.
cd "$(dirname "$0")"; mkdir -p out/top out/sfx
sudo apt-get -qq install -y ffmpeg >/dev/null 2>&1 &
pip -q install torch torchaudio --index-url https://download.pytorch.org/whl/cpu; pip -q install transformers librosa soundfile; wait
python3 score.py 2>&1 | tail -40
