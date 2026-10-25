"""C4 behavior tests for impl.backend.api_detail (GET /api/v2/papers/<id>)."""

from __future__ import annotations

import copy
import hashlib
import json
import re
import threading
import urllib.error
import urllib.request

import pytest

from impl.backend import api_detail
from impl.backend.api_v2 import ApiV2, _load_routes
from impl.backend.store import Store, canonical_json
from impl.license_gate import CODE_ACTIONS, resolve_state

TS = "2026-01-15T12:00:00+00:00"
TS_HF = "2026-01-16T08:30:00+00:00"
TS_S2 = "2026-01-17T09:45:00+00:00"


def make_paper(paper_id="2401.00001", repo_ids=(), sources=None):
    body = {
        "id": paper_id,
        "version": 1,
        "title": "Detail Fixture Paper",
        "authors": ["Ada Lovelace", "Alan Turing"],
        "abstract": "An abstract about detail screens.",
        "categories": ["cs.LG"],
        "listed_at": TS,
        "sources": sources
        or {
            "arxiv": {"url": "https://arxiv.org/abs/" + paper_id, "fetched_at": TS},
            "hf": None,
            "openalex": None,
            "s2": None,
        },
        "repo_ids": list(repo_ids),
        "embedding_ref": None,
    }
    hashed = {k: v for k, v in body.items() if k not in ("ingest_sha256", "embedding_ref")}
    body["ingest_sha256"] = hashlib.sha256(canonical_json(hashed)).hexdigest()
    return body


def make_repo(repo_id="org/fixture", spdx="MIT", license_state="allow"):
    return {
        "id": repo_id,
        "url": "https://github.com/" + repo_id,
        "spdx": spdx,
        "license_state": license_state,
        "stars": 10,
        "default_branch": "main",
        "languages": ["Python", "C++"],
        "fetched_at": TS,
    }


def seed(store, spdx, repo_id="org/fixture", paper_id="2401.00001", license_state=None):
    state = license_state or resolve_state(spdx).value
    store.put("repo", make_repo(repo_id, spdx, state))
    store.put("paper", make_paper(paper_id, [repo_id]))
    return paper_id


def call(store, path):
    pattern = re.compile(api_detail.ROUTES[0][1])
    match = pattern.match(path)
    assert match, path
    return api_detail.get_paper_detail({"method": "GET", "path": path, "match": match, "store": store})


@pytest.fixture(autouse=True)
def ui_v2_on(monkeypatch):
    monkeypatch.setenv("LASSE_FLAGS", "ui_v2")


@pytest.fixture
def store():
    return Store(":memory:")


BADGE_FOR = {"allow": "ALLOWED", "flag": "RESTRICTED", "block": "UNKNOWN"}


@pytest.mark.parametrize("spdx", ["MIT", "GPL-3.0", None, "NOASSERTION"])
def test_badge_state_equals_resolve_state(store, spdx):
    paper_id = seed(store, spdx)
    status, body = call(store, "/api/v2/papers/" + paper_id)
    assert status == 200
    (card,) = body["repos"]
    expected = resolve_state(spdx).value
    assert card["state"] == expected
    assert card["badge"] == BADGE_FOR[expected]
    assert card["repo"]["spdx"] == spdx
    assert set(card) == {"repo", "state", "badge", "chip", "code_actions", "clean_room_notice"}
    assert set(card["chip"]) == {"label", "tone", "icon", "tooltip"}


def test_expected_states_for_the_four_licenses():
    assert [resolve_state(s).value for s in ("MIT", "GPL-3.0", None, "NOASSERTION")] == [
        "allow",
        "flag",
        "block",
        "block",
    ]


def test_toy_null_spdx_is_unknown_with_no_code_actions(store):
    paper_id = seed(store, None, license_state="allow")
    status, body = call(store, "/api/v2/papers/" + paper_id)
    assert status == 200
    (card,) = body["repos"]
    assert card["badge"] == "UNKNOWN"
    assert card["badge"] != "ALLOWED"
    assert card["state"] == "block"
    assert card["code_actions"] == []
    assert card["clean_room_notice"] is None


def test_state_ignores_the_stored_license_state(store):
    paper_id = seed(store, "GPL-3.0", license_state="allow")
    _, body = call(store, "/api/v2/papers/" + paper_id)
    assert body["repos"][0]["state"] == "flag"
    assert body["repos"][0]["code_actions"] == []


def test_code_actions_hidden_for_flag_and_block_present_for_allow(store):
    for spdx, expect_empty in (("GPL-3.0", True), (None, True), ("NOASSERTION", True), ("MIT", False)):
        s = Store(":memory:")
        paper_id = seed(s, spdx)
        _, body = call(s, "/api/v2/papers/" + paper_id)
        actions = body["repos"][0]["code_actions"]
        assert (actions == []) is expect_empty, spdx
        if not expect_empty:
            assert actions == list(CODE_ACTIONS)


def test_clean_room_notice_only_for_flag(store):
    notices = {}
    for spdx in ("MIT", "GPL-3.0", None):
        s = Store(":memory:")
        paper_id = seed(s, spdx)
        _, body = call(s, "/api/v2/papers/" + paper_id)
        notices[spdx] = body["repos"][0]["clean_room_notice"]
    assert notices["MIT"] is None
    assert notices[None] is None
    flagged = notices["GPL-3.0"]
    assert "Clean-room implementation notice" in flagged
    assert "org/fixture" in flagged
    assert "2401.00001" in flagged
    assert "Detail Fixture Paper" in flagged


def test_provenance_lists_exactly_the_non_null_sources(store):
    sources = {
        "arxiv": {"url": "https://arxiv.org/abs/2401.00001", "fetched_at": TS},
        "hf": {"url": "https://huggingface.co/papers/2401.00001", "fetched_at": TS_HF},
        "openalex": None,
        "s2": {"url": "https://api.semanticscholar.org/arXiv:2401.00001", "fetched_at": TS_S2},
    }
    store.put("paper", make_paper(sources=sources))
    _, body = call(store, "/api/v2/papers/2401.00001")
    assert body["provenance"] == [
        {"source": "arxiv", "url": sources["arxiv"]["url"], "fetched_at": TS},
        {"source": "hf", "url": sources["hf"]["url"], "fetched_at": TS_HF},
        {"source": "s2", "url": sources["s2"]["url"], "fetched_at": TS_S2},
    ]
    only_arxiv = Store(":memory:")
    only_arxiv.put("paper", make_paper())
    _, body = call(only_arxiv, "/api/v2/papers/2401.00001")
    assert [p["source"] for p in body["provenance"]] == ["arxiv"]
    none_set = copy.deepcopy(sources)
    for key in none_set:
        none_set[key] = None
    empty = Store(":memory:")
    empty.put("paper", make_paper(sources=none_set))
    _, body = call(empty, "/api/v2/papers/2401.00001")
    assert body["provenance"] == []


def test_unknown_id_gives_404(store):
    seed(store, "MIT")
    status, body = call(store, "/api/v2/papers/2499.99999")
    assert status == 404
    assert body == {"error": "not found"}


def test_paper_without_repo_has_empty_repos(store):
    store.put("paper", make_paper())
    status, body = call(store, "/api/v2/papers/2401.00001")
    assert status == 200
    assert body["repos"] == []
    assert body["paper"]["id"] == "2401.00001"
    assert set(body) == {"paper", "repos", "provenance"}


def test_repo_id_missing_from_store_is_skipped(store):
    store.put("paper", make_paper(repo_ids=["org/ghost"]))
    _, body = call(store, "/api/v2/papers/2401.00001")
    assert body["repos"] == []


def test_old_style_id_with_slash_resolves_encoded_or_raw(store):
    store.put("paper", make_paper("hep-th/9901001"))
    for path in ("/api/v2/papers/hep-th/9901001", "/api/v2/papers/hep-th%2F9901001"):
        status, body = call(store, path)
        assert status == 200
        assert body["paper"]["id"] == "hep-th/9901001"


def test_flag_off_by_default(store, monkeypatch):
    seed(store, "MIT")
    monkeypatch.delenv("LASSE_FLAGS", raising=False)
    status, body = call(store, "/api/v2/papers/2401.00001")
    assert status == 404
    assert body == {"error": "ui_v2 is off"}


def test_search_path_is_not_claimed():
    pattern = re.compile(api_detail.ROUTES[0][1])
    assert pattern.match("/api/v2/papers/search") is None
    assert pattern.match("/api/v2/papers/2401.00001")


def test_module_imports_directly_and_registers():
    import importlib

    mod = importlib.import_module("impl.backend.api_detail")
    assert mod.ROUTES
    loaded, routes = _load_routes()
    assert "api_detail" in loaded
    assert any(method == "GET" and pattern.match("/api/v2/papers/2401.00001") for method, pattern, _ in routes)


def _get(port, path):
    try:
        with urllib.request.urlopen("http://127.0.0.1:{}{}".format(port, path)) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def test_over_http_with_fault_injection(store, monkeypatch):
    seed(store, "GPL-3.0")
    store.put("paper", make_paper("2401.00002"))
    server = ApiV2.server(store, "127.0.0.1", 0)
    port = server.server_port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        status, body = _get(port, "/api/v2/papers/2401.00001")
        assert status == 200
        assert body["repos"][0]["badge"] == "RESTRICTED"
        assert body["repos"][0]["clean_room_notice"]

        status, body = _get(port, "/api/v2/papers/2401.00002")
        assert (status, body["repos"]) == (200, [])

        status, _ = _get(port, "/api/v2/papers/2499.99999")
        assert status == 404

        monkeypatch.delenv("LASSE_QA", raising=False)
        status, _ = _get(port, "/api/v2/papers/2401.00001?_fault=500")
        assert status == 200

        monkeypatch.setenv("LASSE_QA", "1")
        status, body = _get(port, "/api/v2/papers/2401.00001?_fault=500")
        assert (status, body) == (500, {"error": "injected"})
        status, _ = _get(port, "/api/v2/papers/2401.00001?_fault=empty")
        assert status == 404
    finally:
        server.shutdown()
