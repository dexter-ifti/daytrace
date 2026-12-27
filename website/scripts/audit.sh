#!/usr/bin/env bash
set -eu
export CHROME_PATH="$(node -p "require('playwright').chromium.executablePath()")"
mkdir -p artifacts
for device in mobile desktop; do
  options=()
  if [ "$device" = desktop ]; then options+=(--preset=desktop); fi
  npx lighthouse "${TEST_URL:-http://127.0.0.1:4321}/" "${options[@]}" --chrome-flags="--headless --no-sandbox --disable-dev-shm-usage" --only-categories=performance,accessibility,best-practices,seo --output=json --output-path="artifacts/$device.json" --quiet
  node -e "let r=require('./artifacts/$device.json'); console.log('$device',Object.values(r.categories).map(c=>[c.title,c.score]),r.audits['largest-contentful-paint'].displayValue)"
done
