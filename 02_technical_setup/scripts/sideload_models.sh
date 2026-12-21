#!/usr/bin/env bash
# Create the Ollama models from local GGUF files - no internet needed (e.g. from the USB kit).
set -euo pipefail
cd "$(cd "$(dirname "$0")/.." && pwd)/models"
ollama create qwen2.5:3b -f Modelfile.qwen
ollama create nomic-embed-text -f Modelfile.nomic
ollama list
