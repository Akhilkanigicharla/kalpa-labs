import soundfile as sf, numpy as np, time, json, re
from kokoro import KPipeline
LINE = "Type where you start, where you end, and every stop in between. Map Story draws the real road and turns it into a trip video you can share."
out = {}
for v, lang in (("af_heart", "a"), ("am_michael", "a"), ("bf_emma", "b"), ("bm_george", "b"), ("am_puck", "a")):
    t = time.time(); a = np.concatenate([x.audio.numpy() for x in KPipeline(lang_code=lang)(LINE, voice=v, speed=1.0)]); sf.write(f"out/voice/{v}.wav", a, 24000)
    out[v] = {"seconds": round(len(a)/24000, 2), "peak": round(float(abs(a).max()), 3), "made_in": round(time.time()-t, 1)}
from faster_whisper import WhisperModel
m = WhisperModel("small.en", device="cpu", compute_type="int8"); norm = lambda s: re.sub(r"[^a-z ]", "", s.lower()).split()
for v in out:
    w = [x for s in m.transcribe(f"out/voice/{v}.wav", word_timestamps=True)[0] for x in s.words]; heard = norm(" ".join(x.word.strip() for x in w))
    out[v]["heard_right"] = f"{sum(a == b for a, b in zip(heard, norm(LINE)))}/{len(norm(LINE))}"; out[v]["last_word_ends"] = round(w[-1].end, 2); out[v]["words"] = [[x.word.strip(), round(float(x.start), 2), round(float(x.end), 2)] for x in w][:8]
print(json.dumps(out, indent=0)); json.dump(out, open("out/voice/result.json", "w"), indent=1)
