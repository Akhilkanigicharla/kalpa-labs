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
if [ ! -x "$DIR/llama-server" ]; then
  if [ -z "$TAG" ]; then TAG=$(gh release view -R ggml-org/llama.cpp --json tagName -q .tagName); fi
  echo "llama.cpp release: $TAG"
  # the plain CPU build for 64-bit Linux; asset names change between releases, so pick by name parts
  ASSET=$(gh release view "$TAG" -R ggml-org/llama.cpp --json assets -q '.assets[].name' \
    | grep -iE '(ubuntu|linux)' | grep -iE '(x64|x86_64|amd64)' | grep -viE '(vulkan|cuda|rocm|hip|sycl|openvino|kompute|arm|aarch64)' \
    | grep -iE '\.(zip|tar\.gz)$' | head -1)
  [ -n "$ASSET" ] || { echo "no CPU Linux build in $TAG:"; gh release view "$TAG" -R ggml-org/llama.cpp --json assets -q '.assets[].name'; exit 1; }
  echo "asset: $ASSET"
  gh release download "$TAG" -R ggml-org/llama.cpp -p "$ASSET" -D "$DIR" --clobber
  mkdir -p "$DIR/x"
  case "$ASSET" in *.zip) unzip -q -o "$DIR/$ASSET" -d "$DIR/x" ;; *) tar -xzf "$DIR/$ASSET" -C "$DIR/x" ;; esac
  BIN=$(find "$DIR/x" -name llama-server -type f | head -1)
  cp "$(dirname "$BIN")"/* "$DIR/" 2>/dev/null || true
  chmod +x "$DIR/llama-server"
fi
cd "$DIR"
LD_LIBRARY_PATH="$DIR" nohup ./llama-server -hf "$MODEL" --host 127.0.0.1 --port 8088 -c 16384 -t "$(nproc)" \
  --api-key local > "$DIR/server.log" 2>&1 &
for _ in $(seq 1 180); do  # first run downloads ~3 GB; later runs read the cache
  if curl -sf http://127.0.0.1:8088/health >/dev/null; then echo "local model ready"; exit 0; fi
  sleep 5
done
echo "local model did not start"; tail -20 "$DIR/server.log"; exit 1
