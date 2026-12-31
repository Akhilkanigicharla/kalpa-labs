#!/usr/bin/env bash
# Locks (close) or opens (open) a file with the secret SALES_KEY: this repo is public, and so are its downloads and caches.
# AES-256, key stretched 600,000 times, plus a keyed fingerprint so a swapped or damaged box is refused (A621, 24 Dec 2026).
# Use: SALES_KEY=... box.sh close plain out.box | box.sh open in.box plain
set -euo pipefail
[ "${#SALES_KEY}" -ge 24 ] || { echo "SALES_KEY is missing or shorter than 24 characters" >&2; exit 1; }
export SALES_KEY
mark() { python3 -c 'import hashlib,hmac,os,sys;print(hmac.new(b"box"+os.environ["SALES_KEY"].encode(),open(sys.argv[1],"rb").read(),hashlib.sha256).hexdigest())' "$1"; }
tmp=$(mktemp); trap 'rm -f "$tmp"' EXIT
if [ "$1" = close ]; then
  openssl enc -aes-256-cbc -pbkdf2 -iter 600000 -salt -a -in "$2" -out "$tmp" -pass env:SALES_KEY
  { mark "$tmp"; cat "$tmp"; } > "$3"
else
  tail -n +2 "$2" > "$tmp"
  [ "$(head -n 1 "$2")" = "$(mark "$tmp")" ] || { echo "this box was made with another key, or was changed" >&2; exit 1; }
  openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -a -in "$tmp" -out "$3" -pass env:SALES_KEY
fi
