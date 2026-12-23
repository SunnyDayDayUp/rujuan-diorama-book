#!/bin/bash
set -eu
cd "$(dirname "$0")/studio"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if [[ ! -x node_modules/.bin/electron || ! -x node_modules/.bin/esbuild ]]; then
    npm ci --no-audit --no-fund
fi
if [[ ! -f web/viewer.bundle.js ]]; then
    npm run build
else
    npm run build:snow
fi
exec node_modules/.bin/electron . --window-snow
