#!/usr/bin/env bash
# Checks the free voice (Kokoro, Apache-2.0) and the free word timing (faster-whisper, MIT) on one real line, and writes what each one really did.
cd "$(dirname "$0")"; mkdir -p out/voice; sudo apt-get -qq install -y ffmpeg espeak-ng >/dev/null 2>&1
pip -q install torch --index-url https://download.pytorch.org/whl/cpu; pip -q install "kokoro>=0.9.4" soundfile faster-whisper 2>&1 | tail -2
python3 voice_test.py 2>&1 | grep -v Warning | tail -30 | tee out/voice/log.txt
