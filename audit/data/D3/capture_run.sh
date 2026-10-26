#!/usr/bin/env bash
# Regenerates audit/data/D3/screens/ from a real running app. Needs google-chrome, node, python3 with the backend requirements.
# The API server is serve_fixture.py: D1's fixture paper, fake fetchers, a temp SQLite file and a temp LASSE_HOME. No network, no real ~/.lasse.
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
MVP="$REPO/mvp/meta-ai-v0"
WORK="$(mktemp -d)"
trap 'kill $(jobs -p) 2>/dev/null || true; rm -rf "$WORK"' EXIT

(cd "$REPO" && exec python3 -m http.server 5185 --bind 127.0.0.1 >/dev/null 2>&1) &
(cd "$MVP" && PYTHONPATH="$MVP" LASSE_HOME="$WORK/home" LASSE_QA=1 LASSE_FLAGS=handoff,ui_v2 exec python3 "$REPO/audit/data/D3/serve_fixture.py" \
  --db "$WORK/d3.sqlite3" --port 8021 --agent generic --calls "$WORK/calls.txt" >/dev/null 2>&1) &
sleep 3
node "$REPO/audit/data/D3/capture_d3.mjs" "$REPO/audit/data/D3/screens" "http://127.0.0.1:5185/audit/data/D3/harness.html" "http://127.0.0.1:8021"
