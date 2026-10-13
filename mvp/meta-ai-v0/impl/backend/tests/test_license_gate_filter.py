"""RECSYS_SPEC L54: the license gate is a pass/fail filter applied before scoring.

Only a BLOCK license state (which includes unlicensed) fails the gate. ALLOW and FLAG pass, and a
FLAG card keeps its license state so the UI can show the copyleft chip. A paper with no code
artifact passes and carries code_status NO_CODE.

Data shape: a stored Card is either LINKED (code artifact, gate decision in card.license) or
NO_CODE (no artifact, license is None). The feed serves cards plus score and slot.
"""

import json
import threading
import urllib.request
from datetime import datetime, timedelta, timezone

import pytest

from impl.backend.api import Api
from impl.backend.pipeline import Card, Feed, PaperStore
from impl.license_gate import resolve_license, summarize_for_card

NOW = datetime(2026, 1, 15, tzinfo=timezone.utc)
MIT = {"key": "mit", "name": "MIT License", "spdx_id": "MIT"}
GPL = {"key": "gpl-3.0", "name": "GNU General Public License v3.0", "spdx_id": "GPL-3.0"}
BUSL = {"key": "busl-1.1", "name": "Business Source License 1.1", "spdx_id": "BUSL-1.1"}


def card(arxiv_id, title, license_payload=None, linked=True):
    c = Card(arxiv_id, title, "Sparse attention for long sequences in transformers.", ["Ada Lovelace"],
             (NOW - timedelta(days=1)).isoformat(), ["cs.LG"], "arxiv")
    if linked:
        c.code_status = "LINKED"
        c.code_url = "https://github.com/example/" + arxiv_id
        c.repo = "example/" + arxiv_id
        c.license = summarize_for_card(resolve_license({"full_name": c.repo, "license": license_payload}))
    else:
        c.code_status = "NO_CODE"
    return c


@pytest.fixture
def feed_url(tmp_path):
    store = PaperStore(str(tmp_path / "gate.sqlite3"))
    store.upsert([
        card("2601.00001", "Permissive license", MIT),
        card("2601.00002", "Unlicensed code", None),
        card("2601.00003", "Copyleft license", GPL),
        card("2601.00004", "Ships no code", linked=False),
        card("2601.00005", "Source-available license", BUSL),
    ])
    server = Api.server(Feed(store, now=lambda: NOW), port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:{}/api/feed?user=gate-user&seed=1".format(server.server_port)
    server.shutdown()
    server.server_close()


def test_feed_filters_only_block_keeps_flag_allow_and_no_code(feed_url):
    with urllib.request.urlopen(feed_url, timeout=10) as resp:
        assert resp.status == 200
        served = {c["arxiv_id"]: c for c in json.loads(resp.read())["cards"]}

    assert "2601.00002" not in served, "a paper whose code resolves to BLOCK must be filtered out"
    assert "2601.00005" not in served, "a BLOCK paper with a real SPDX id (BUSL-1.1) must be filtered out too"
    assert set(served) == {"2601.00001", "2601.00003", "2601.00004"}

    allow = served["2601.00001"]
    assert allow["code_status"] == "LINKED" and allow["license"]["state"] == "allow"

    flag = served["2601.00003"]
    assert flag["code_status"] == "LINKED"
    assert flag["license"]["state"] == "flag" and flag["license"]["clean_room_notice_required"] is True
    assert flag["license"]["chip"]["tone"] == "warning"
    assert flag["license"]["chip"]["label"] == "Copyleft \u2014 use with care"

    no_code = served["2601.00004"]
    assert no_code["code_status"] == "NO_CODE"
    assert no_code["code_url"] == "" and no_code["license"] is None
