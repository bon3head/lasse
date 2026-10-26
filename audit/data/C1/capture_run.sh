#!/usr/bin/env bash
# Regenerates audit/data/C1/screens/ from a real running app. Run from anywhere; needs google-chrome, node, python3.
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
MVP="$REPO/mvp/meta-ai-v0"
UI="$MVP/impl/swipe-ui"
OUT="$REPO/audit/data/C1/screens"
WORK="$(mktemp -d)"
trap 'kill $(jobs -p) 2>/dev/null || true; rm -rf "$WORK"' EXIT

rm -f "$OUT"/*.png "$OUT"/*.b64 "$OUT"/SHA256SUMS "$OUT/manifest.json"
mkdir -p "$OUT"

(cd "$MVP" && python3 -c "
import sys
from impl.backend.tests.test_api_profile import seeded_store
seeded_store(sys.argv[1])" "$WORK/v2.sqlite3")

(cd "$UI" && exec python3 -m http.server 5173 --bind 127.0.0.1 >/dev/null 2>&1) &
sleep 1

cap() { (cd "$UI" && node qa/capture.mjs --b64 --manifest "$OUT/manifest.json" "$@"); }

# ui_v2 on: onboarding in three states at both viewports. LASSE_QA=1 enables the _fault hooks.
(cd "$MVP" && LASSE_QA=1 LASSE_FLAGS=ui_v2 exec python3 -m impl.backend.api_v2 --db "$WORK/v2.sqlite3" --port 8001 >/dev/null 2>&1) &
V2PID=$!
sleep 2
for vp in 390x844 1280x800; do
  for state in normal empty error; do
    cap --url "http://127.0.0.1:5173/index.html?api2=http://127.0.0.1:8001#/onboarding" \
        --screen onboarding --state "$state" --viewport "$vp" --out "$OUT/onboarding-${state}__${vp}.png"
  done
done
kill "$V2PID"; wait "$V2PID" 2>/dev/null || true

# ui_v2 off: the v1 page must render as before (flags all off, v1 API on 8000).
(cd "$MVP" && exec python3 -m impl.backend.api_v2 --db "$WORK/v2.sqlite3" --port 8001 >/dev/null 2>&1) &
(cd "$UI" && exec python3 qa/u5-fixture-api.py "$WORK/v1.sqlite3" 8000 >/dev/null 2>&1) &
sleep 3
cap --url "http://127.0.0.1:5173/index.html?api=http://127.0.0.1:8000&user=c1_evidence&api2=http://127.0.0.1:8001" \
    --screen v1-feed-ui_v2-off --state normal --viewport 390x844 --out "$OUT/v1-feed-ui_v2-off-normal__390x844.png"
