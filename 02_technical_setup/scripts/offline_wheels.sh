#!/usr/bin/env bash
# Build an offline wheel folder for the USB kit (run on a machine with internet, same OS/Python as the laptops).
# Install later with:  pip install --no-index --find-links wheels -r requirements.txt
set -euo pipefail
cd "$(dirname "$0")/../../06_python_labs"
python3 -m pip download -r requirements.txt -d wheels
