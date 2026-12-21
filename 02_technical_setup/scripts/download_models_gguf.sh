#!/usr/bin/env bash
# Download the course models as GGUF files (about 2.3 GB) for offline side-loading / USB kits.
set -euo pipefail
DEST="$(cd "$(dirname "$0")/.." && pwd)/models"; mkdir -p "$DEST"; cd "$DEST"
curl -L -C - -o qwen2.5-3b-instruct-q4_k_m.gguf \
  https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/resolve/main/qwen2.5-3b-instruct-q4_k_m.gguf
curl -L -C - -o nomic-embed-text-v1.5.Q8_0.gguf \
  https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF/resolve/main/nomic-embed-text-v1.5.Q8_0.gguf
echo "FROM ./qwen2.5-3b-instruct-q4_k_m.gguf" > Modelfile.qwen
echo "FROM ./nomic-embed-text-v1.5.Q8_0.gguf" > Modelfile.nomic
sha256sum *.gguf | tee SHA256SUMS.txt
