"""Recorded-snapshot E2E: real arXiv/HF/GitHub responses (recorded by audit/tools/u3_evidence.py record),
replayed through the real ingest, store and recommender. Any URL the code asks for that was not recorded fails."""

import json
import re
import threading
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

import pytest

from impl.backend.api import Api
from impl.backend.pipeline import META_CLAIMS, Feed, Ingest, PaperStore, SeedPapers

SNAPSHOT = json.loads((Path(__file__).parent / "snapshots" / "live_ingest.json").read_text())
RECORDED_AT = datetime.fromisoformat(SNAPSHOT["recorded_at"])
ARXIV_ID = re.compile(r"^\d{4}\.\d{4,5}$")
FIXTURE_IDS = set(re.findall(r"abs/(\d{4}\.\d{4,5})", (
    Path(__file__).resolve().parents[2] / "poller" / "fixtures" / "sample_atom.xml").read_text()))


def replay(url, headers=None):
    recorded = SNAPSHOT["responses"][url]
    if recorded["status"] != 200:
        raise urllib.error.HTTPError(url, recorded["status"], "recorded", {}, None)
    return recorded["body"].encode("utf-8")


@pytest.fixture
def store(tmp_path):
    s = PaperStore(str(tmp_path / "lasse.sqlite3"))
    Ingest(s, fetch=replay, sleeper=lambda seconds: None).run(**SNAPSHOT["args"])
    return s


@pytest.fixture
def feed(store):
    return Feed(store, now=lambda: RECORDED_AT)


def test_snapshot_seeds_are_the_meta_claims_arxiv_ids_with_arxiv_metadata(store):
    seeds = dict(SeedPapers.load())
    claims = META_CLAIMS.read_text()
    assert len(seeds) == 10
    assert all("https://arxiv.org/abs/" + i in claims for i in seeds)
    by_id = {c.arxiv_id: c for c in store.cards() if c.source == "seed"}
    assert set(by_id) == set(seeds)
    assert by_id["2412.15115"].title == "Qwen2.5 Technical Report"
    assert by_id["2312.00752"].title.startswith("Mamba: Linear-Time Sequence Modeling")
    assert by_id["2412.16720"].authors[0] == "OpenAI"
    assert all(c.abstract and c.published and c.categories for c in by_id.values())


def test_snapshot_repo_links_are_resolved_live_and_follow_redirects(store):
    qwen = store.card("2412.15115")
    assert (qwen.code_status, qwen.repo, qwen.code_url) == ("LINKED", "QwenLM/Qwen3", "https://github.com/QwenLM/Qwen3")
    swe = store.card("2310.06770")
    assert (swe.repo, swe.code_url) == ("SWE-bench/SWE-bench", "https://github.com/SWE-bench/SWE-bench")
    fa3 = store.card("2407.08608")
    assert fa3.repo == "Dao-AILab/flash-attention"


def test_snapshot_paper_without_official_code_is_no_code_and_unlinked(store):
    o1 = store.card("2412.16720")
    assert (o1.code_status, o1.code_url, o1.repo, o1.license) == ("NO_CODE", "", "", None)
    hf_without_repo = [c for c in store.cards() if c.source == "hf" and c.code_status != "LINKED"]
    assert hf_without_repo and all(c.code_status == "NO_CODE" and not c.code_url for c in hf_without_repo)
    arxiv_only = [c for c in store.cards() if c.source == "arxiv"]
    assert arxiv_only and all(c.code_status == "UNRESOLVED" and not c.code_url for c in arxiv_only)


def test_snapshot_linked_cards_carry_the_license_gate_decision(store):
    linked = [c for c in store.cards() if c.code_status == "LINKED"]
    assert len(linked) == SNAPSHOT["summary"]["by_code_status"]["LINKED"] > 0
    for card in linked:
        assert card.code_url == "https://github.com/" + card.repo
        assert card.license["state"] in {"allow", "flag", "block"}
        assert card.license["code_actions_enabled"] == (card.license["state"] == "allow")
    assert store.card("2312.00752").license["spdx_id"] == "Apache-2.0"


def test_snapshot_store_holds_only_recorded_live_papers(store):
    cards = store.cards()
    assert len(cards) == SNAPSHOT["summary"]["papers"] == 40
    assert all(ARXIV_ID.match(c.arxiv_id) and c.title for c in cards)
    assert not {c.arxiv_id for c in cards} & FIXTURE_IDS
    recorded_bodies = "".join(r["body"] for r in SNAPSHOT["responses"].values())
    assert all(c.arxiv_id in recorded_bodies for c in cards)


def test_snapshot_cold_start_slate_is_fresh_papers_with_two_explore_slots(feed):
    slate = feed.slate("new-user", seed=7)
    assert len(slate) == 10
    assert [i for i, c in enumerate(slate) if c["slot"] == "explore"] == [3, 7]
    assert len({c["arxiv_id"] for c in slate}) == 10
    assert all(c["source"] != "seed" for c in slate)  # cold start ranks the last 7 days; seeds are older
    assert feed.slate("new-user", seed=7) == slate


def test_snapshot_feedback_drives_the_hybrid_ranking(store, feed):
    for arxiv_id in ("2312.00752", "2407.08608"):  # Mamba, FlashAttention-3
        store.add_event("u1", arxiv_id, "save")
    store.add_event("u1", "2412.16720", "dislike")
    slate = feed.slate("u1", seed=7)
    ids = [c["arxiv_id"] for c in slate]
    assert not {"2312.00752", "2407.08608", "2412.16720"} & set(ids)
    exploit = [c for c in slate if c["slot"] == "exploit"]
    assert [c["score"] for c in exploit] == sorted((c["score"] for c in exploit), reverse=True)
    assert exploit[0]["score"] > 0
    assert ids != [c["arxiv_id"] for c in feed.slate("new-user", seed=7)]


def test_snapshot_empty_store_serves_an_empty_feed(tmp_path):
    assert Feed(PaperStore(str(tmp_path / "empty.sqlite3")), now=lambda: RECORDED_AT).slate("anyone", seed=1) == []


def serve(feed):
    server = Api.server(feed, port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, "http://127.0.0.1:{}".format(server.server_port)


@pytest.fixture
def api(feed):
    server, base = serve(feed)
    yield base
    server.shutdown()
    server.server_close()


def call(url, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read() or b"null"), resp.headers
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read() or b"null"), exc.headers


def test_snapshot_http_feed_serves_real_cards_as_json(api):
    status, body, headers = call(api + "/api/feed?user=new-user&seed=7")
    assert status == 200 and headers["Content-Type"] == "application/json"
    assert headers["Access-Control-Allow-Origin"] == "*"
    assert (body["user"], body["seed"], len(body["cards"])) == ("new-user", 7, 10)
    card = body["cards"][0]
    assert ARXIV_ID.match(card["arxiv_id"]) and card["title"] and card["abstract"] and card["authors"]
    assert card["abs_url"] == "https://arxiv.org/abs/" + card["arxiv_id"]
    assert card["code_status"] in {"LINKED", "NO_CODE", "UNRESOLVED"} and card["slot"] == "exploit"
    assert call(api + "/api/feed?user=new-user&seed=7")[1] == body


def test_snapshot_http_feedback_is_stored_and_reshapes_the_feed(api, store):
    cold = [c["arxiv_id"] for c in call(api + "/api/feed?user=u2&seed=3")[1]["cards"]]
    assert call(api + "/api/feedback", {"user": "u2", "arxiv_id": "2312.00752", "signal": "save"})[:2] == (201, {"ok": True})
    assert call(api + "/api/feedback", {"user": "u2", "arxiv_id": cold[0], "signal": "skip"})[0] == 201
    assert store.events("u2") == [("2312.00752", "save"), (cold[0], "skip")]
    warm = [c["arxiv_id"] for c in call(api + "/api/feed?user=u2&seed=3")[1]["cards"]]
    assert "2312.00752" not in warm and cold[0] not in warm and warm != cold


@pytest.mark.parametrize("body,status", [
    ({"user": "u", "arxiv_id": "2312.00752", "signal": "love"}, 400),
    ({"user": "u", "arxiv_id": "2312.00752"}, 400),
    ({"user": "", "arxiv_id": "2312.00752", "signal": "like"}, 400),
    ({"user": "u", "arxiv_id": "9999.99999", "signal": "like"}, 404),
])
def test_snapshot_http_feedback_rejects_bad_input_without_storing(api, store, body, status):
    assert call(api + "/api/feedback", body)[0] == status
    assert store.events("u") == []


def test_snapshot_http_paper_detail_and_errors(api):
    status, card, _ = call(api + "/api/papers/2412.15115")
    assert status == 200 and (card["title"], card["repo"]) == ("Qwen2.5 Technical Report", "QwenLM/Qwen3")
    assert card["license"]["state"] in {"allow", "flag", "block"}
    assert call(api + "/api/papers/9999.99999")[0] == 404
    assert call(api + "/api/feed?seed=1")[0] == 400
    assert call(api + "/api/feed?user=u&seed=x")[0] == 400
    assert call(api + "/nope")[0] == 404


def test_snapshot_http_server_on_an_empty_store_serves_no_cards(tmp_path):
    server, base = serve(Feed(PaperStore(str(tmp_path / "empty.sqlite3"))))
    try:
        assert call(base + "/api/feed?user=u&seed=1")[:2] == (200, {"user": "u", "seed": 1, "cards": []})
    finally:
        server.shutdown()
        server.server_close()
