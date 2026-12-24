#!/usr/bin/env bash
# The brain's no-quota fallback: a small open model on the CPU through llama.cpp (MIT, ggml-org/llama.cpp).
# Model: Qwen3-4B-Instruct-2507, Q4_K_M GGUF (Apache-2.0; unsloth/Qwen3-4B-Instruct-2507-GGUF), about 2.5 GB.
# Why this one: among sub-7B open models it scores at the top for tool/function calling (BFCL v4 high 80s, ertas.ai
# on-device tool calling 2026, approximate) and it is text-only, so it loads faster than multimodal 4B models on 2 CPUs.
# Needs a box with RAM: the free Oracle Ampere A1 (2 OCPU, 12 GB). It does NOT fit the 1 GB n8n box; there the brain
# simply skips this step (KL_LOCAL_URL unset) and falls back to plain rules.
#
#   sudo bash local_model.sh install   # A1 server: llama-server as systemd "kalpa-llm" on 127.0.0.1:8088 (no public port)
#   bash local_model.sh ci             # GitHub runner: start it in the background for the brain's local-model test
set -euo pipefail
MODEL="${KL_LOCAL_MODEL:-unsloth/Qwen3-4B-Instruct-2507-GGUF:Q4_K_M}"
PORT=8088
MODE="${1:-}"
mem_mb=$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)
[ "$mem_mb" -ge 6000 ] || { echo "only ${mem_mb} MB RAM: the local model needs 6 GB+ (use the Ampere A1 box). Nothing changed."; exit 3; }

fetch_llama() {  # $1 = install dir. Prebuilt CPU binary for this CPU if the release has one, else build from source.
  local dst="$1" arch tag asset tmp
  mkdir -p "$dst"; tmp=$(mktemp -d)
  case "$(uname -m)" in x86_64) arch='(x64|x86_64|amd64)';; aarch64) arch='(arm64|aarch64)';; *) echo "unsupported CPU"; exit 1;; esac
  # GitHub's API allows 60 calls an hour without a token (shared runner IPs hit that), so send one when there is one,
  # and if the API still refuses, build the newest source instead of stopping.
  gh_api() { if [ -n "${GH_TOKEN:-}" ]; then curl -fsSL -H "Authorization: Bearer $GH_TOKEN" "$1"; else curl -fsSL "$1"; fi; }
  tag=$(gh_api https://api.github.com/repos/ggml-org/llama.cpp/releases/latest 2>/dev/null \
        | python3 -c 'import json,sys; print(json.load(sys.stdin)["tag_name"])' 2>/dev/null) || tag=""
  asset=""
  [ -n "$tag" ] && asset=$(gh_api "https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/$tag" 2>/dev/null | python3 -c '
import json, re, sys
arch = sys.argv[1]
for a in json.load(sys.stdin)["assets"]:
    n = a["name"].lower()
    if re.search(r"(ubuntu|linux)", n) and re.search(arch, n) and re.search(r"\.(zip|tar\.gz)$", n) \
       and not re.search(r"vulkan|cuda|rocm|hip|sycl|openvino|kompute|musa", n):
        print(a["browser_download_url"]); break' "$arch" 2>/dev/null) || asset=""
  if [ -n "$asset" ]; then
    echo "llama.cpp $tag prebuilt: $(basename "$asset")"
    curl -fsSL "$asset" -o "$tmp/pkg"
    mkdir -p "$tmp/x"; if [[ "$asset" == *.zip ]]; then (cd "$tmp/x" && python3 -m zipfile -e ../pkg .); else tar -xzf "$tmp/pkg" -C "$tmp/x"; fi
    bin=$(find "$tmp/x" -name llama-server -type f | head -1)
    cp -f "$(dirname "$bin")"/* "$dst/"
  else
    echo "llama.cpp ${tag:-newest}: no prebuilt CPU binary for $(uname -m); building from source (10-20 min on 2 CPUs)"
    command -v cmake >/dev/null || DEBIAN_FRONTEND=noninteractive apt-get -y -qq -o DPkg::Lock::Timeout=600 install cmake build-essential git libcurl4-openssl-dev >/dev/null
    git clone -q --depth 1 ${tag:+--branch "$tag"} https://github.com/ggml-org/llama.cpp "$tmp/src"
    cmake -S "$tmp/src" -B "$tmp/build" -DGGML_NATIVE=ON -DLLAMA_CURL=ON -DCMAKE_BUILD_TYPE=Release >/dev/null
    cmake --build "$tmp/build" --target llama-server -j "$(nproc)" >/dev/null
    cp -f "$tmp/build/bin/"* "$dst/"
  fi
  chmod +x "$dst/llama-server"; rm -rf "$tmp"
}

wait_ready() {
  for _ in $(seq 1 240); do  # first start downloads ~2.5 GB from Hugging Face
    curl -sf "http://127.0.0.1:$PORT/health" >/dev/null && { echo "local model ready on 127.0.0.1:$PORT"; return 0; }
    sleep 5
  done
  echo "local model did not start"; return 1
}

case "$MODE" in
  install)
    [ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
    if pgrep -f terminal64.exe >/dev/null 2>&1; then echo "STOP: gold-bot server. Nothing changed."; exit 3; fi
    id kalpallm >/dev/null 2>&1 || useradd --system --create-home --home-dir /var/lib/kalpa-llm --shell /usr/sbin/nologin kalpallm
    fetch_llama /opt/kalpa-llm
    install -d -m 700 /etc/kalpa
    [ -s /etc/kalpa/llm_key ] || { umask 077; python3 -c 'import secrets; print(secrets.token_hex(24))' > /etc/kalpa/llm_key; }
    cat > /etc/systemd/system/kalpa-llm.service <<UNIT
[Unit]
Description=Kalpa local model for the brain (llama.cpp, 127.0.0.1:$PORT only)
After=network-online.target
[Service]
User=kalpallm
WorkingDirectory=/var/lib/kalpa-llm
Environment=LD_LIBRARY_PATH=/opt/kalpa-llm HOME=/var/lib/kalpa-llm
LoadCredential=llm_key:/etc/kalpa/llm_key
ExecStart=/bin/sh -c 'exec /opt/kalpa-llm/llama-server -hf $MODEL --host 127.0.0.1 --port $PORT -c 8192 -t \$(nproc) --api-key-file \$CREDENTIALS_DIRECTORY/llm_key'
Restart=always
RestartSec=30
MemoryMax=7G
NoNewPrivileges=yes
ProtectSystem=strict
ReadWritePaths=/var/lib/kalpa-llm
[Install]
WantedBy=multi-user.target
UNIT
    systemctl daemon-reload && systemctl enable --now kalpa-llm.service
    wait_ready
    # point the brain at it (same box): URL + key into brain.env, never printed
    touch /etc/kalpa/brain.env && chmod 600 /etc/kalpa/brain.env
    sed -i '/^KL_LOCAL_URL=/d;/^KL_LOCAL_KEY=/d' /etc/kalpa/brain.env
    { echo "KL_LOCAL_URL=http://127.0.0.1:$PORT"; echo "KL_LOCAL_KEY=$(cat /etc/kalpa/llm_key)"; } >> /etc/kalpa/brain.env
    systemctl try-restart kalpa-brain.service || true
    ;;
  ci)
    D="${RUNNER_TEMP:-/tmp}/llama"; fetch_llama "$D"
    (cd "$D" && LD_LIBRARY_PATH="$D" nohup ./llama-server -hf "$MODEL" --host 127.0.0.1 --port $PORT -c 8192 -t "${KL_LOCAL_THREADS:-$(nproc)}" \
      --api-key local > "$D/server.log" 2>&1 &)
    wait_ready || { tail -20 "$D/server.log"; exit 1; }
    ;;
  *) echo "usage: local_model.sh install|ci"; exit 2;;
esac
