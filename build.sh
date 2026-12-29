#!/bin/bash
# Build the AF TTS NVDA add-on from src/addon.
set -e
cd "$(dirname "$0")"
find src/addon -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
find src/addon -name "*.pyc" -delete 2>/dev/null || true
mkdir -p dist
rm -f "dist/AF TTS 1.0.nvda-addon"
( cd src/addon && zip -qr "../../dist/AF TTS 1.0.nvda-addon" . -x "*__pycache__*" "*.pyc" )
ls -la "dist/AF TTS 1.0.nvda-addon"
