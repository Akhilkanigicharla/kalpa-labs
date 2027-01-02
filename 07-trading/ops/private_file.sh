#!/usr/bin/env bash
# Keeps a file private in a public place: locked with a key made from the secret KEY that the job already holds (the gold server's SSH key). Nothing of the key is printed or saved.
# Use:  KEY=... bash private_file.sh lock plain.csv locked.enc    |    KEY=... bash private_file.sh open locked.enc plain.csv
set -euo pipefail; umask 077
[ -n "${KEY:-}" ] || { echo "no key here"; exit 1; }
P="$(printf 'kalpa private file v1\n%s' "$KEY" | sha256sum | cut -d' ' -f1)"; export P
case "$1" in
  lock) openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:P -in "$2" -out "$3";;
  open) openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -pass env:P -in "$2" -out "$3";;
  *) echo "lock or open"; exit 1;;
esac
