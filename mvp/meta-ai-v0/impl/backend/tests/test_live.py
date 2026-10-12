"""Live E2E: real arXiv + HF Papers + GitHub -> sqlite -> recommender -> HTTP. Opt-in with LASSE_LIVE=1."""

import os
import re
from datetime import datetime, timedelta, timezone

import pytest

from impl.backend.pipeline import Feed, Ingest, PaperStore
from impl.backend.tests.test_snapshot import call, serve

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(os.environ.get("LASSE_LIVE") != "1", reason="live: set LASSE_LIVE=1 to hit arXiv, HF Papers and GitHub"),
]


def test_live_endpoint_serves_papers_fetched_in_this_run(tmp_path):
    store = PaperStore(str(tmp_path / "live.sqlite3"))
    summary = Ingest(store, token=os.environ.get("GITHUB_TOKEN")).run(arxiv_total=5, hf_limit=3)
    assert summary["by_source"]["seed"] == 10 and summary["by_source"]["arxiv"] >= 1
    qwen = store.card("2412.15115")
    assert qwen.title == "Qwen2.5 Technical Report"
    assert qwen.code_status == "LINKED" and qwen.repo == "QwenLM/Qwen3"
    assert store.card("2412.16720").code_status == "NO_CODE"

    server, base = serve(Feed(store))
    try:
        status, body, _ = call(base + "/api/feed?user=live&seed=1")
    finally:
        server.shutdown()
        server.server_close()
    assert status == 200 and body["cards"]
    newest = max(datetime.fromisoformat(c["published"].replace("Z", "+00:00")) for c in body["cards"])
    assert newest > datetime.now(timezone.utc) - timedelta(days=7)
    assert all(re.match(r"^\d{4}\.\d{4,5}$", c["arxiv_id"]) and store.card(c["arxiv_id"]) for c in body["cards"])
