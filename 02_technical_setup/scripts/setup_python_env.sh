#!/usr/bin/env bash
# Python environment for the labs (Linux/macOS). Python 3.10+ required; tested with 3.12 and 3.13.
set -euo pipefail
cd "$(dirname "$0")/../../06_python_labs"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
[ -f .env ] || cp .env.example .env
LLM_PROVIDER=mock python -m pytest -q tests
echo "Ready. Activate with: source 06_python_labs/.venv/bin/activate"
