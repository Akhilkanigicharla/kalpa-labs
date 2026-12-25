"""Candidate music: download, describe with CLAP, measure, rank. Mixkit files are scored but never committed (their licence bars passing files on)."""
import json, re, subprocess, urllib.parse, urllib.request, concurrent.futures as cf, os, html
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/126"}
get = lambda u, t=60: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t).read()
os.makedirs("/tmp/m", exist_ok=True); C = []
FREE = """upbeat/Inspiration|upbeat/Inventing Flight|upbeat/Happy Whistling Ukulele|upbeat/Ukulele Song|upbeat/Advertime|upbeat/And Just Like That|upbeat/City Sunshine|upbeat/Be Chillin|upbeat/Motions|upbeat/Funshine|upbeat/Screen Saver|upbeat/Limit 70|upbeat/From Page to Practice|scoring/Travelers Notebook|scoring/Slice of Life|scoring/Magic in the Garden|scoring/Novus Initium|misc/Trip Up North|misc/Energizing|misc/Adding the Sun|misc/Nomadic Sunset MMXIX|misc/Journey of Hope|misc/Finally See The Light|misc/One Destination - Two Journeys|misc/Wisdom in the Sun|epic/Adventure|epic/Heroic Adventure|epic/The Range|epic/Emotional Blockbuster 2|epic/Think About It|world/Be Jammin|world/Sunny Rasta|world/Connecting Rainbows|world/The Story|world/Bollywood Groove|featured/Study and Relax|electronic/Favorite|electronic/Hear What They Say|romantic/Horizon Flare|romantic/Romantic Inspiration|romantic/Shining Stars|romantic/Parhelion""".split("|")
for n in FREE: C.append(("freepd", n, "https://archive.org/download/freepd/" + urllib.parse.quote(n + ".mp3")))
h = get("https://mixkit.co/free-stock-music/tag/travel/").decode("utf8", "ignore")   # read in memory only: downloaded pages never go in the repo
for m in re.finditer(r'"@type":"MusicRecording","name":"(.*?)","genre":"(.*?)","byArtist":"(.*?)".*?"url":"(https://assets[^"]+mp3)"', h): C.append(("mixkit", f"{m[1]} / {m[3]} / {m[2]}", m[4]))
for who in ("Komiku", "HoliznaCC0", "Holizna"):   # artists who release under CC0
    try:
        r = json.loads(get("https://archive.org/advancedsearch.php?q=" + urllib.parse.quote(f'creator:"{who}" AND mediatype:audio') + "&fl[]=identifier&fl[]=licenseurl&fl[]=title&rows=60&output=json"))["response"]["docs"]
        ok = [d for d in r if "publicdomain/zero" in d.get("licenseurl", "")]; print(who, len(r), "CC0:", [d["identifier"] for d in ok][:40])
        for d in ok[:5]:
            for f in [f for f in json.loads(get("https://archive.org/metadata/" + d["identifier"]))["files"] if f["name"].endswith(".mp3")][:7]:
                C.append((d["identifier"], f["name"], f"https://archive.org/download/{d['identifier']}/" + urllib.parse.quote(f["name"])))
    except Exception as e: print(who, e)
def dl(i):
    p = f"/tmp/m/{i}.mp3"
    try: open(p, "wb").write(get(C[i][2], 90)); return p
    except Exception as e: print("miss", C[i][1], e); return None
with cf.ThreadPoolExecutor(10) as ex: P = list(ex.map(dl, range(len(C))))
import torch, librosa, numpy as np
from transformers import ClapModel, ClapProcessor
N = "laion/larger_clap_music_and_speech"; M = ClapModel.from_pretrained(N).eval(); pr = ClapProcessor.from_pretrained(N)
T = {"travel": ["uplifting travel vlog background music, professionally produced", "inspiring acoustic guitar folk pop, summer road trip"], "chill": ["warm chill lofi beat for a travel video, high quality"], "cinema": ["cinematic uplifting orchestral adventure music, drone footage"], "bad": ["cheap low quality MIDI music", "harsh noisy annoying sound", "sad dark scary music", "silly cartoon comedy music"]}
flat = [t for v in T.values() for t in v]; keys = [k for k, v in T.items() for _ in v]
rows = []
for i, p in enumerate(P):
    if not p: continue
    try:
        y, _ = librosa.load(p, sr=48000, mono=True, duration=150)
        seg = [y[int(s*48000):int((s+10)*48000)] for s in np.linspace(5, max(6, len(y)/48000-12), 4)]; seg = [s for s in seg if len(s) == 480000]
        with torch.no_grad(): L = M(**pr(text=flat, audio=seg, sampling_rate=48000, return_tensors="pt", padding=True)).logits_per_audio.mean(0).numpy()
        S = {k: float(np.max([L[j] for j in range(len(flat)) if keys[j] == k])) for k in T}
        sp = np.abs(librosa.stft(y[:48000*60])) ** 2; fr = librosa.fft_frequencies(sr=48000); air = float(10*np.log10(sp[fr > 10000].sum() / sp.sum() + 1e-9))
        tempo = float(np.atleast_1d(librosa.beat.beat_track(y=y[:48000*60], sr=48000)[0])[0])
        rows.append(dict(i=i, src=C[i][0], name=C[i][1], url=C[i][2], air=round(air, 1), bpm=round(tempo), sec=round(len(y)/48000), **{k: round(v, 2) for k, v in S.items()}))
    except Exception as e: print("err", C[i][1], e)
json.dump(rows, open("out/scores.json", "w"), indent=0)
keep = {i for i, c in enumerate(C) if P[i] and c[1] in ('upbeat/Inspiration', 'upbeat/Inventing Flight', 'upbeat/Be Chillin', 'epic/Adventure', 'scoring/Travelers Notebook')}
for k in ("travel", "chill", "cinema"):
    r = sorted(rows, key=lambda r: r["bad"] * .6 - r[k]); print("\n##", k)
    for x in r[:9]: print(x["src"][:14], x["name"][:60], x[k], x["bad"], x["air"], x["bpm"])
    keep |= {x["i"] for x in [x for x in r if x["src"] != "mixkit"][:5]}
for i in keep: subprocess.run(["cp", P[i], "out/top/%s.mp3" % re.sub(r"[^\w-]+", "_", C[i][1].replace(".mp3", ""))])
