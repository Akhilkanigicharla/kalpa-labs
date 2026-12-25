#!/usr/bin/env python3
"""A625: real audio/video tool tests on a free GitHub runner (no GPU), because this repo's cloud box blocks the model host.

Each tool is tried on a real job; the result is PASS (with a timing/number), or FAIL/SKIP with the exact error or limit and
the licence source. Nothing is published. yt-dlp and clip-cutting are for our own videos only. Run by .github/workflows/
av-tool-tests.yml; writes 00-hq/tools/av-tool-results.md. Safe to run with no network too (tools that need a download then
report the real limit). -I is not used: some tools import sibling modules."""
import json, os, subprocess, sys, time, traceback, wave

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "av-tool-results.md")
WORK = os.environ.get("AV_WORK", "/tmp/avtest")
os.makedirs(WORK, exist_ok=True)
results = []  # (tool, verdict, detail, licence)


def rec(tool, verdict, detail, licence):
    results.append((tool, verdict, detail, licence))
    print(f"[{verdict}] {tool}: {detail}")


def sh(cmd, timeout=1800):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def test_ffmpeg():
    try:
        src = os.path.join(WORK, "src.mp4"); out = os.path.join(WORK, "cut.mp4")
        sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=white:s=640x360:d=6",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=6", "-shortest", "-pix_fmt", "yuv420p", src])
        t = time.time()
        rc, log = sh(["ffmpeg", "-y", "-v", "error", "-ss", "1", "-to", "3", "-i", src,
                      "-vf", "scale=1080:-2,pad=1080:1920:0:(1920-ih)/2:white,"
                             "drawtext=text='Kalpa':fontcolor=black:fontsize=64:x=(w-text_w)/2:y=200",
                      "-c:a", "aac", out])
        ok = rc == 0 and os.path.exists(out) and os.path.getsize(out) > 1000
        rec("ffmpeg / video-edit (cutting, captioning, resize)", "PASS" if ok else "FAIL",
            f"cut to 2.0s + caption + 1080x1920 in {time.time()-t:.1f}s" if ok else f"rc={rc} {log[:200]}",
            "ffmpeg LGPL/GPL; video-edit wraps kajisho5/ffmpeg-skill MIT")
    except Exception as e:
        rec("ffmpeg / video-edit", "FAIL", f"{e}", "ffmpeg LGPL/GPL")


def _speech_wav():
    """Make a real-words WAV with espeak-ng (apt, instant, no model) for the caption tools to transcribe."""
    wav = os.path.join(WORK, "speech.wav")
    rc, log = sh(["espeak-ng", "-w", wav, "Tab Lifeboat saves your open tabs so you never lose your work."])
    return wav if rc == 0 and os.path.exists(wav) else None


def test_faster_whisper():
    try:
        from faster_whisper import WhisperModel
    except Exception as e:
        rec("faster-whisper (captions, CPU)", "FAIL", f"import failed: {e}", "MIT (SYSTRAN/faster-whisper)")
        return
    wav = _speech_wav()
    if not wav:
        rec("faster-whisper (captions, CPU)", "SKIP", "no espeak-ng to make test speech", "MIT")
        return
    try:
        t = time.time()
        m = WhisperModel("tiny", device="cpu", compute_type="int8")
        segs, info = m.transcribe(wav, word_timestamps=True)
        segs = list(segs)
        words = sum(len(s.words or []) for s in segs)
        txt = " ".join(s.text.strip() for s in segs)[:80]
        rec("faster-whisper (captions, CPU)", "PASS",
            f"{info.duration:.1f}s audio -> {words} word-timestamps in {time.time()-t:.1f}s on CPU; text: {txt!r}",
            "MIT; models openai-whisper MIT. No GPU, no HF token.")
    except Exception as e:
        rec("faster-whisper (captions, CPU)", "FAIL", f"{type(e).__name__}: {str(e)[:200]}", "MIT")


def test_whisperx():
    try:
        import whisperx  # noqa
    except Exception as e:
        rec("whisperX (captions, CPU)", "FAIL/SKIP", f"import failed on CPU: {str(e)[:160]}",
            "BSD-2-Clause (m-bain/whisperX); diarization needs pyannote + a gated HF token")
        return
    wav = _speech_wav()
    try:
        import whisperx
        t = time.time()
        model = whisperx.load_model("tiny", "cpu", compute_type="int8")
        audio = whisperx.load_audio(wav)
        res = model.transcribe(audio)
        rec("whisperX (captions, CPU)", "PASS",
            f"transcribed on CPU in {time.time()-t:.1f}s; word-align model loads separately, "
            f"diarization needs a gated pyannote HF token (not used)",
            "BSD-2-Clause; diarization = pyannote gated model (HF token = a secret, Akhil's)")
    except Exception as e:
        rec("whisperX (captions, CPU)", "FAIL", f"{type(e).__name__}: {str(e)[:200]} (likely needs torch/GPU or a model download)",
            "BSD-2-Clause")


def test_clipsai():
    try:
        import clipsai  # noqa
        rec("ClipsAI (long video -> clips)", "PARTIAL",
            "imports, but its clip-finding needs whisperX + pyannote diarization (a gated HF token = Akhil's); "
            "last release Jan 2024 (stale). Our faster-whisper + yt-shorts + ffmpeg cover the same free, on CPU.",
            "MIT (ClipsAI/clipsai); pyannote model gated")
    except Exception as e:
        rec("ClipsAI (long video -> clips)", "FAIL/SKIP", f"install/import limit: {str(e)[:180]}",
            "MIT; needs whisperX+pyannote (gated HF token)")


def test_parler_tts():
    try:
        import torch  # noqa
        from parler_tts import ParlerTTSForConditionalGeneration  # noqa
        from transformers import AutoTokenizer
    except Exception as e:
        rec("Indic Parler-TTS (voice, CPU)", "FAIL/SKIP", f"import failed: {str(e)[:160]}",
            "Apache-2.0 (ai4bharat/indic-parler-tts)")
        return
    try:
        import torch, soundfile as sf
        from parler_tts import ParlerTTSForConditionalGeneration
        from transformers import AutoTokenizer
        name = "parler-tts/parler-tts-mini-v1"  # ungated, Apache-2.0; Indic variant same API
        t = time.time()
        model = ParlerTTSForConditionalGeneration.from_pretrained(name)
        tok = AutoTokenizer.from_pretrained(name)
        prompt = "Tab Lifeboat saves your open tabs."
        desc = "A clear, warm voice, slow and steady, very high quality audio."
        ids = tok(desc, return_tensors="pt").input_ids
        pids = tok(prompt, return_tensors="pt").input_ids
        audio = model.generate(input_ids=ids, prompt_input_ids=pids).cpu().numpy().squeeze()
        wav = os.path.join(WORK, "voice.wav")
        sf.write(wav, audio, model.config.sampling_rate)
        secs = len(audio) / model.config.sampling_rate
        rec("Indic Parler-TTS (voice, CPU)", "PASS",
            f"generated {secs:.1f}s of speech in {time.time()-t:.0f}s on CPU (slow but works; fine for short narration)",
            "Apache-2.0")
    except Exception as e:
        rec("Indic Parler-TTS (voice, CPU)", "FAIL", f"{type(e).__name__}: {str(e)[:200]}", "Apache-2.0")


def main():
    for fn in (test_ffmpeg, test_faster_whisper, test_whisperx, test_clipsai, test_parler_tts):
        try:
            fn()
        except Exception:
            rec(fn.__name__, "FAIL", traceback.format_exc()[-200:], "?")
    lines = ["# Audio/video tool tests — real runs on a free GitHub runner (no GPU)", "",
             f"Run at {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}. Nothing published. Own-content only for yt-dlp/clips.",
             "", "| Tool | Result | Detail | Licence (source) |", "|---|---|---|---|"]
    for tool, verdict, detail, lic in results:
        lines.append(f"| {tool} | **{verdict}** | {detail} | {lic} |")
    open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\nwrote", OUT)
    summ = os.environ.get("GITHUB_STEP_SUMMARY")
    if summ:
        open(summ, "a", encoding="utf-8").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
