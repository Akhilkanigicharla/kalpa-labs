#!/usr/bin/env bash
# A529: start a no-quota fallback model on this GitHub runner (CPU), for when every hosted free pool is used up.
# Model: ggml-org/gemma-4-E4B-it-GGUF (Apache-2.0); server: llama.cpp (MIT, ggml-org/llama.cpp release binary).
# Usage (in a workflow step): bash 00-hq/agents/local_llm.sh && echo "KL_LOCAL_URL=http://127.0.0.1:8088" >> "$GITHUB_ENV"
# Listens on 127.0.0.1 only (nothing public). The model file is kept in ~/.cache/llama.cpp (actions/cache) between runs.
set -euo pipefail
TAG="${LLAMA_CPP_TAG:-}"           # pin a release tag here once a run has logged one that works
MODEL="${KL_LOCAL_MODEL:-ggml-org/gemma-4-E4B-it-GGUF}"
DIR="${RUNNER_TEMP:-/tmp}/llama"
mkdir -p "$DIR"
CACHE="${HOME}/.cache/llama.cpp"; mkdir -p "$CACHE"
started=""
# Way 1: the official llama.cpp server image (no guessing of release file names)
if command -v docker >/dev/null 2>&1; then
  if docker run -d --name kl-llm -p 127.0.0.1:8088:8080 -v "$CACHE:/cache" -e LLAMA_CACHE=/cache \
       ghcr.io/ggml-org/llama.cpp:server -hf "$MODEL" --host 0.0.0.0 --port 8080 -c 16384 -t "$(nproc)" \
       --api-key local >/dev/null 2>&1; then started="docker"; echo "llama.cpp: docker image"; fi
fi
# Way 2: a release binary; look through recent releases for a plain CPU Linux x64 build
if [ -z "$started" ]; then
  if [ ! -x "$DIR/llama-server" ]; then
    ASSET=""
    for T in ${TAG:-$(gh api "repos/ggml-org/llama.cpp/releases?per_page=10" --jq '.[].tag_name')}; do
      ASSET=$(gh api "repos/ggml-org/llama.cpp/releases/tags/$T" --jq '.assets[].name' \
        | grep -iE '(ubuntu|linux)' | grep -iE '(x64|x86_64|amd64)' \
        | grep -viE '(vulkan|cuda|rocm|hip|sycl|openvino|kompute|arm|aarch64|s390)' \
        | grep -iE '\.(zip|tar\.gz)$' | head -1 || true)
      if [ -n "$ASSET" ]; then TAG="$T"; break; fi
      echo "release $T has no CPU Linux build"
    done
    [ -n "$ASSET" ] || { echo "no CPU Linux build in recent llama.cpp releases"; exit 1; }
    echo "llama.cpp release: $TAG, asset: $ASSET"
    gh release download "$TAG" -R ggml-org/llama.cpp -p "$ASSET" -D "$DIR" --clobber
    mkdir -p "$DIR/x"
    case "$ASSET" in *.zip) unzip -q -o "$DIR/$ASSET" -d "$DIR/x" ;; *) tar -xzf "$DIR/$ASSET" -C "$DIR/x" ;; esac
    BIN=$(find "$DIR/x" -name llama-server -type f | head -1)
    cp "$(dirname "$BIN")"/* "$DIR/" 2>/dev/null || true
    chmod +x "$DIR/llama-server"
  fi
  cd "$DIR"
  LLAMA_CACHE="$CACHE" LD_LIBRARY_PATH="$DIR" nohup ./llama-server -hf "$MODEL" --host 127.0.0.1 --port 8088 -c 16384 \
    -t "$(nproc)" --api-key local > "$DIR/server.log" 2>&1 &
  started="binary"
fi
for _ in $(seq 1 180); do  # first run downloads ~3 GB; later runs read the cache
  if curl -sf http://127.0.0.1:8088/health >/dev/null; then echo "local model ready"; exit 0; fi
  sleep 5
done
echo "local model did not start ($started)"
[ "$started" = docker ] && docker logs --tail 30 kl-llm || tail -20 "$DIR/server.log" 2>/dev/null
exit 1
