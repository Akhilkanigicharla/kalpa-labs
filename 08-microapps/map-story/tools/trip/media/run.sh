#!/usr/bin/env bash
# Step 2: file lists and licence fields of the CC0 collections on archive.org, and Mixkit's own licence text.
cd "$(dirname "$0")"; mkdir -p out; cd out
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36"
: > ids.txt
for i in abook-music-freepd-cc0 freepd audionautix-music-collection winaaa-bgm-cc0 Techism-Music public-domain-background-tracks Designers-Choice-Collection-Vehicles designers-choice-complete Designers-Choice-Collection-Water Designers-Choice-Collection-Ambiences Designers-Choice-Collection-Trains Designers-Choice-Collection-Transportation Designers-Choice-Collection-Aircraft; do
  curl -sL -m 60 -A "$UA" "https://archive.org/metadata/$i" -o /tmp/m.json
  python3 - "$i" <<'P' >> ids.txt
import json,sys
d=json.load(open('/tmp/m.json')); m=d.get('metadata',{}); f=d.get('files',[])
print('##',sys.argv[1],'|',m.get('title'),'|',m.get('licenseurl'),'|',m.get('creator'),'| files',len(f)); print('  desc:',str(m.get('description'))[:500].replace('\n',' '))
for x in f:
    if x['name'].lower().endswith(('.mp3','.wav','.flac','.ogg')) and x.get('source')=='original' or (x.get('format')=='VBR MP3' and len(f)<400): print('  ',x['name'],x.get('length'),x.get('size'))
P
done
for u in "https://mixkit.co/license/#musicFree" "https://mixkit.co/license/#sfxFree"; do curl -sL -m 40 -A "$UA" "$u" | grep -o 'musicFree[^"]\{0,80\}\|licenses/[^" ]*' | sort -u | head; done > mixkit_paths.txt
wc -c ids.txt
