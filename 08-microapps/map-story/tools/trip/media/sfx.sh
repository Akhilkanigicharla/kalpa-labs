#!/usr/bin/env bash
# Trip sounds, all CC0: The Designer's Choice (Nicholas A. Judy, archive.org) and OpenGameArt CC0 pages. Also keeps the licence words read at the source.
cd "$(dirname "$0")"; mkdir -p out/sfx; cd out/sfx
UA="Mozilla/5.0 (X11; Linux x86_64) Chrome/126"
python3 - <<'P'
import json,re,urllib.parse,urllib.request
U={"User-Agent":"Mozilla/5.0 Chrome/126"}
for l in ("Designers-Choice-Collection-Vehicles","Designers-Choice-Collection-Trains","Designers-Choice-Collection-Aircraft","Designers-Choice-Collection-Water","designers-choice-complete"):
    d=json.load(urllib.request.urlopen(urllib.request.Request("https://archive.org/metadata/"+l,headers=U)))
    for f in d["files"]:
        n=f["name"]
        if n.endswith(".mp3") and re.search(r"VEHCar-Tascam|VEHBy-|VEHInt-|VEHMoto|TRNDiesl|WATRSurf|WATRWave|AEROJet|AEROProp|AEROInt|AEROMil-CU_Wild|WHSH|SWSH|FEETHmn.*(Walk|Gravel)|BOATMotor|BIKE|Bicycle",n) and float(f.get("size",0))<9e6 and (l!="designers-choice-complete" or re.search(r"AERO|BOAT|FEET|SWSH|WHSH|Bicycle|WATRWave|WATRSurf",n)):
            o=re.sub(r"[^\w-]+","_",n.split("/")[-1][:-4])[:90]+".mp3"
            try: open(o,"wb").write(urllib.request.urlopen(urllib.request.Request(f"https://archive.org/download/{l}/"+urllib.parse.quote(n),headers=U),timeout=60).read())
            except Exception as e: print(n,e)
P
for p in car-engine-start-01 car-engine-start-up-02 racing-car-engine-sound-loops motor-sound-effect beach-ocean-waves water-waves air-whoosh swishes-sound-pack; do
  curl -sL -m 40 -A "$UA" "https://opengameart.org/content/$p" > /tmp/$p.html; echo "$p | $(grep -o "field-name-field-art-licenses.\{0,900\}" /tmp/$p.html | tr '\n' ' ' | grep -o 'license-name[^<]*<\|CC0\|CC-BY[^<]\{0,8\}\|GPL[^<]\{0,6\}' | sort -u | tr '\n' ' ') $(tr '\n' ' ' < /tmp/$p.html | grep -o "license-name'>[^<]*" | sort -u | tr '\n' ' ')" >> ../oga_licences.txt
  for f in $(grep -o 'https://opengameart.org/sites/default/files/[^"]*\.\(wav\|ogg\|mp3\|flac\|zip\)' /tmp/$p.html | sort -u | head -4); do curl -sL -m 60 -A "$UA" "$f" -o "oga_${p}_$(basename "$f")"; done
done
for f in *.wav *.flac; do [ -s "$f" ] && ffmpeg -v error -y -i "$f" -b:a 192k "${f%.*}.mp3" && rm "$f"; done
find . -size +9M -delete; ls -la > ../sfx_list.txt
cd ..; curl -sL -m 60 -A "$UA" "https://web.archive.org/web/2023/https://freepd.com/" | sed 's/<[^>]*>/ /g' | tr -s ' \n' ' ' | grep -oiE '.{0,160}(public domain|CC0|creative commons).{0,160}' | head -4 > freepd_2023.txt
curl -sL -m 60 -A "$UA" "https://creativecommons.org/publicdomain/zero/1.0/" | sed 's/<[^>]*>/ /g' | tr -s ' \n' | grep -i "commercial\|copy, modify" | head -4 > cc0.txt
