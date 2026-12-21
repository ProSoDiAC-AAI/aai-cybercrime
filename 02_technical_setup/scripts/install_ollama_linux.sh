#!/usr/bin/env bash
# Install Ollama on Ubuntu/Debian and load the course models.
# Tested on the build machine with Ollama 0.40.22 (Dec 2026).
set -euo pipefail
# The official installer downloads a .tar.zst archive, so zstd must be present first.
sudo apt-get update && sudo apt-get install -y zstd curl
curl -fsSL https://ollama.com/install.sh | sh
ollama -v
# Serve on the LAN with a larger context window (default is 4k on machines with < 24 GiB VRAM).
# For the systemd service:  sudo systemctl edit ollama   and add:
#   [Service]
#   Environment="OLLAMA_HOST=0.0.0.0:11434"
#   Environment="OLLAMA_CONTEXT_LENGTH=8192"
#   Environment="OLLAMA_NUM_PARALLEL=2"
#   Environment="OLLAMA_KEEP_ALIVE=2h"
# then: sudo systemctl daemon-reload && sudo systemctl restart ollama
if ollama pull qwen2.5:3b && ollama pull nomic-embed-text; then
  echo "Models pulled from the Ollama registry."
else
  echo "Registry pull failed - use side-loading: ./download_models_gguf.sh then ./sideload_models.sh"
fi
ollama list
