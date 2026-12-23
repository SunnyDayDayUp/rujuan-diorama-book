#!/bin/bash
# Open the installed sample on the local AVD only. Never select a physical headset implicitly.
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.pico/bin:$PATH"
python3 stories/window-snow/workshop/emulator.py
