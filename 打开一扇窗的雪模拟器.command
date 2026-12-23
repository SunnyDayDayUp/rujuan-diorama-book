#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.pico/bin:$PATH"
python3 -B stories/window-snow/snow-reader/emulator.py
