#!/usr/bin/env bash
# Regenerates audit/data/C2/screens/ from a real running app. Needs google-chrome, node, python3 with the backend requirements.
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
MVP="$REPO/mvp/meta-ai-v0"
OUT="$REPO/audit/data/C2/screens"
WORK="$(mktemp -d)"
trap 'kill $(jobs -p) 2>/dev/null || true; rm -rf "$WORK"' EXIT

rm -f "$OUT"/*.png "$OUT"/*.b64 "$OUT"/SHA256SUMS "$OUT/manifest.json"
mkdir -p "$OUT"

(cd "$MVP" && export PYTHONPATH="$MVP" && python3 "$REPO/audit/data/C2/seed_fixture.py" "$WORK/normal.sqlite3" normal \
  && python3 "$REPO/audit/data/C2/seed_fixture.py" "$WORK/empty.sqlite3" empty)

(cd "$REPO" && exec python3 -m http.server 5174 --bind 127.0.0.1 >/dev/null 2>&1) &
(cd "$MVP" && LASSE_QA=1 exec python3 -m impl.backend.api_v2 --db "$WORK/normal.sqlite3" --port 8001 >/dev/null 2>&1) &
(cd "$MVP" && LASSE_QA=1 exec python3 -m impl.backend.api_v2 --db "$WORK/empty.sqlite3" --port 8002 >/dev/null 2>&1) &
sleep 3

PAGE="http://127.0.0.1:5174/audit/data/C2/harness.html"
node "$REPO/audit/data/C2/capture.mjs" "$OUT" "$PAGE?api2=http://127.0.0.1:8001" "$PAGE?api2=http://127.0.0.1:8002"
