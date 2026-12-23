#!/bin/bash
set -eu
cd "$(dirname "$0")/studio"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if [[ ! -x node_modules/.bin/electron || ! -x node_modules/.bin/esbuild ]]; then
    npm ci --no-audit --no-fund
fi
if [[ ! -f web/viewer.bundle.js || desktop/viewer.js -nt web/viewer.bundle.js || desktop/volume.js -nt web/viewer.bundle.js || desktop/workshop-view.js -nt web/viewer.bundle.js || desktop/classroom-view.js -nt web/viewer.bundle.js || desktop/camera-desk.js -nt web/viewer.bundle.js || desktop/camera-render.js -nt web/viewer.bundle.js || desktop/whisper.js -nt web/viewer.bundle.js || desktop/volume-stage.js -nt web/viewer.bundle.js || desktop/asset-viewer.js -nt web/viewer.bundle.js || desktop/scene-editor.js -nt web/viewer.bundle.js || desktop/scene-tools.mjs -nt web/viewer.bundle.js || desktop/asset-viewer.js -nt web/window-snow/player.js || desktop/scene-tools.mjs -nt web/window-snow/player.js || web/window-snow/felt.js -nt web/viewer.bundle.js || web/window-snow/felt.js -nt web/window-snow/player.js || web/model-styles.js -nt web/viewer.bundle.js || web/model-styles.js -nt web/window-snow/player.js || web/hand-preview.js -nt web/viewer.bundle.js || web/hand-preview.js -nt web/window-snow/player.js || desktop/frame.mjs -nt web/viewer.bundle.js || desktop/reader.js -nt web/viewer.bundle.js || desktop/panorama.js -nt web/viewer.bundle.js || ! -f web/night-road/player.js || ! -f web/four-scenes/player.js || ! -f web/window-snow/player.js || web/window-snow/reader.js -nt web/window-snow/player.js || web/window-snow/snow.js -nt web/window-snow/player.js || web/window-snow/stage.js -nt web/window-snow/player.js || web/window-snow/placement.js -nt web/window-snow/player.js ]]; then
    npm run build
fi
if [[ "$(uname -s)" = Darwin ]]; then
    if [[ ! -d dist/入卷.app ]]; then
        node -e 'require("electron")'
        python3 desktop/package-mac.py
    fi
    if [[ "${1:-}" == "--snow-assets" || "${1:-}" == "--snow-volume" || "${1:-}" == "--snow-whisper" ]]; then
        if /usr/bin/open -n "$PWD/dist/入卷.app" --args "$1"; then exit 0; fi
    elif /usr/bin/open "$PWD/dist/入卷.app"; then exit 0; fi
    exec "$PWD/dist/入卷.app/Contents/MacOS/Electron" "$@"
fi
exec node_modules/.bin/electron . "$@"
