"""Serve the recorded U3 snapshot store with Feed.now pinned to recorded_at (U5 screenshots only)."""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from impl.backend.api import Api
from impl.backend.pipeline import Feed, Ingest, PaperStore

MVP = Path(__file__).resolve().parents[3]
SNAPSHOT = json.loads((MVP / "impl/backend/tests/snapshots/live_ingest.json").read_text())
RECORDED_AT = datetime.fromisoformat(SNAPSHOT["recorded_at"])


def replay(url, headers=None):
    recorded = SNAPSHOT["responses"][url]
    if recorded["status"] != 200:
        raise urllib.error.HTTPError(url, recorded["status"], "recorded", {}, None)
    return recorded["body"].encode()


def main() -> None:
    db = sys.argv[1] if len(sys.argv) > 1 else "/tmp/u5-baseline.sqlite3"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8000
    empty_only = "--empty" in sys.argv[3:]
    store = PaperStore(db)
    if not empty_only and not store.cards():
        Ingest(store, fetch=replay, sleeper=lambda seconds: None).run(**SNAPSHOT["args"])
    slow_ms = int(os.environ.get("U5_SLOW_MS", "0"))

    class FixtureFeed(Feed):
        def slate(self, user_id: str, seed: int, categories=()):
            if seed >= 1 and slow_ms > 0:
                time.sleep(slow_ms / 1000)
            return super().slate(user_id, seed, categories)

    feed = FixtureFeed(store, now=lambda: RECORDED_AT)
    server = Api.server(feed, port=port)
    print(f"u5-fixture-api on http://127.0.0.1:{port} now={RECORDED_AT.isoformat()}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
