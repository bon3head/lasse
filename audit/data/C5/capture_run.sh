#!/usr/bin/env bash
# Regenerates audit/data/C5/screens/ from a real running app. Needs google-chrome, node, python3 with the backend requirements.
# Every API server gets a temp LASSE_HOME; nothing reads or writes the real ~/.lasse.
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
MVP="$REPO/mvp/meta-ai-v0"
OUT="$REPO/audit/data/C5/screens"
WORK="$(mktemp -d)"
trap 'kill $(jobs -p) 2>/dev/null || true; rm -rf "$WORK"' EXIT

rm -f "$OUT"/*.png "$OUT"/*.b64 "$OUT"/SHA256SUMS "$OUT/manifest.json"
mkdir -p "$OUT"

(cd "$MVP" && export PYTHONPATH="$MVP" \
  && python3 "$REPO/audit/data/C5/seed_fixture.py" "$WORK/normal.sqlite3" "$WORK/home-normal" normal \
  && python3 "$REPO/audit/data/C5/seed_fixture.py" "$WORK/empty.sqlite3" "$WORK/home-empty" empty)

(cd "$REPO" && exec python3 -m http.server 5175 --bind 127.0.0.1 >/dev/null 2>&1) &
(cd "$MVP" && LASSE_HOME="$WORK/home-normal" LASSE_QA=1 exec python3 -m impl.backend.api_v2 --db "$WORK/normal.sqlite3" --port 8011 >/dev/null 2>&1) &
(cd "$MVP" && LASSE_HOME="$WORK/home-empty" LASSE_QA=1 exec python3 -m impl.backend.api_v2 --db "$WORK/empty.sqlite3" --port 8012 >/dev/null 2>&1) &
sleep 3

PAGE="http://127.0.0.1:5175/audit/data/C5/harness.html"
node "$REPO/audit/data/C5/capture.mjs" "$OUT" "$PAGE?api2=http://127.0.0.1:8011" "$PAGE?api2=http://127.0.0.1:8012"
