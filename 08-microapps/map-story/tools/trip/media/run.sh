#!/usr/bin/env bash
# Step 1: what free music and sounds are there, and under which licence?
cd "$(dirname "$0")"; mkdir -p out; cd out
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36"
get() { curl -sL -m 40 -A "$UA" "$1" -o "$2" -w "%{http_code} $1\n" >> codes.txt; }
for p in home:"" upbeat:upbeat.php epic:epic.php scoring:scoring.php electronic:electronic.php world:world.php misc:misc.php; do get "https://freepd.com/${p#*:}" "freepd_${p%%:*}.html"; done
get "https://a.ocv.me/pub/stuff/music/freepd/" ocv.html
get "https://mixkit.co/free-stock-music/tag/travel/" mixkit_travel.html
get "https://mixkit.co/license/" mixkit_license.html
get "https://archive.org/advancedsearch.php?q=licenseurl%3A*zero*+AND+mediatype%3Aaudio+AND+(freepd+OR+%22background+music%22+OR+%22royalty+free%22)&fl%5B%5D=identifier&fl%5B%5D=title&fl%5B%5D=downloads&sort%5B%5D=downloads+desc&rows=60&output=json" ia.json
for q in train car+engine ocean+waves airplane motorcycle whoosh; do get "https://opengameart.org/art-search-advanced?keys=$q&field_art_type_tid%5B%5D=13&field_art_licenses_tid%5B%5D=4" "oga_$q.html"; done
cat codes.txt
