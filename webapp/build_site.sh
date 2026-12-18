#!/usr/bin/env bash
# Build the static site into docs/ (durable, GitHub Pages / Vercel ready, relative paths).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p docs
cp webapp/index.html webapp/styles.css webapp/app.js docs/
python3 webapp/build_data.py docs
ls -la docs docs/data
