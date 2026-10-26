"""D3 behavior tests for impl.backend.api_handoff (package, render, downloads, flag gate, cache, repo_path)."""

from __future__ import annotations

import copy
import hashlib
import importlib
import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from impl.backend import api_handoff
from impl.backend.api_v2 import ApiV2, _load_routes
from impl.backend.store import Store, canonical_json
from impl.handoff import package as D1
from impl.handoff.render import AGENTS

FIX = Path(__file__).resolve().parents[2] / "handoff" / "tests" / "fixtures"
D1_FIX = FIX / "d1"
TREE = FIX / "repos" / "py_uv_pytest"
PACKAGE_REQ = "/api/v2/handoff/package"


def _load(name):
    return json.loads((D1_FIX / name).read_text())


def _hashed(paper):
    body = {k: v for k, v in paper.items() if k not in ("ingest_sha256", "embedding_ref")}
    return {**paper, "ingest_sha256": hashlib.sha256(canonical_json(body)).hexdigest()}


class Fakes:
    """Counting stand-ins for D1's network fetchers. Nothing here touches the network."""

    def __init__(self):
        self.pdf_calls = 0
        self.files_calls = 0
        self.fail = None
        self.pdf = (D1_FIX / "fixture_paper.pdf").read_bytes()
        self.files = _load("repo_files.json")

    def pdf_fetcher(self, paper):
        self.pdf_calls += 1
        if self.fail:
            raise RuntimeError(self.fail)
        return self.pdf

    def files_fetcher(self, repo):
        self.files_calls += 1
        return self.files[repo["id"]]


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setenv("LASSE_FLAGS", "handoff")
    monkeypatch.setenv("LASSE_HOME", str(tmp_path / "lasse_home"))
    monkeypatch.delenv("LASSE_QA", raising=False)


@pytest.fixture
def fakes(monkeypatch):
    f = Fakes()
    monkeypatch.setattr(api_handoff, "PDF_FETCHER", f.pdf_fetcher)
    monkeypatch.setattr(api_handoff, "FILES_FETCHER", f.files_fetcher)
    return f


@pytest.fixture
def store(tmp_path):
    s = Store(str(tmp_path / "d3.sqlite"))
    for repo in _load("repos.json").values():
        s.put("repo", repo)
    s.put("paper", _hashed(_load("paper.json")))
    return s


def call(handler, store, body=None, query=None, match=None):
    class M:
        def group(self, name):
            return match

    return handler({"method": "X", "path": "", "match": M(), "query": query or {}, "body": body, "store": store,
                    "loaded_modules": []})


def build(store):
    status, package = call(api_handoff.post_package, store, {"paper_id": "2401.00001"})
    assert status == 200
    return package


def sha(b):
    return hashlib.sha256(b).hexdigest()


# --- flag gate ----------------------------------------------------------------

def test_every_route_is_403_when_the_flag_is_off_and_calls_nothing_in_handoff(monkeypatch, store, fakes):
    package = build(store)
    monkeypatch.delenv("LASSE_FLAGS")

    def boom(*a, **k):
        raise AssertionError("impl.handoff was called while the flag is off")

    monkeypatch.setattr(D1, "generate_package", boom)
    monkeypatch.setattr("impl.handoff.render.render", boom)
    monkeypatch.setattr("impl.handoff.render.render_prompt", boom)
    before = (fakes.pdf_calls, fakes.files_calls)
    off = (403, {"error": "flag handoff is off"})
    assert call(api_handoff.post_package, store, {"paper_id": "2401.00001"}) == off
    assert call(api_handoff.post_package, store, {"paper_id": "nope"}) == off
    assert call(api_handoff.post_render, store, {"package_sha256": package["package_sha256"], "agent": "codex"}) == off
    assert call(api_handoff.get_download_json, store, match=package["package_sha256"]) == off
    assert call(api_handoff.get_download_md, store, query={"agent": "codex"}, match=package["package_sha256"]) == off
    assert (fakes.pdf_calls, fakes.files_calls) == before


def test_flag_off_over_http_is_403_for_all_four_routes(monkeypatch, store, fakes):
    monkeypatch.delenv("LASSE_FLAGS")
    server, port = serve(store)
    try:
        sha64 = "0" * 64
        for method, path, body in [
            ("POST", PACKAGE_REQ, {"paper_id": "2401.00001"}),
            ("POST", "/api/v2/handoff/render", {"package_sha256": sha64, "agent": "generic", "repo_path": None}),
            ("GET", "/api/v2/handoff/download/{}.json".format(sha64), None),
            ("GET", "/api/v2/handoff/download/{}.md?agent=generic".format(sha64), None),
        ]:
            status, _raw, payload = http(port, method, path, body)
            assert (status, json.loads(payload)) == (403, {"error": "flag handoff is off"}), path
    finally:
        server.shutdown()


# --- package ------------------------------------------------------------------

def test_package_builds_stores_and_validates(store, fakes):
    package = build(store)
    stored = store.get("handoff_package", package["package_sha256"])
    assert stored == package
    assert D1.validate_package(stored) == []
    assert package["paper"]["id"] == "2401.00001"
    assert (fakes.pdf_calls, fakes.files_calls) == (1, 3)


def test_second_post_for_the_same_id_and_version_does_not_refetch(store, fakes):
    first = build(store)
    calls = (fakes.pdf_calls, fakes.files_calls)
    second = build(store)
    assert second == first
    assert (fakes.pdf_calls, fakes.files_calls) == calls == (1, 3)
    assert len(store.list("handoff_package")) == 1


def test_a_new_paper_version_builds_a_new_package(store, fakes):
    first = build(store)
    store.put("paper", _hashed({**_load("paper.json"), "version": 2}))
    second = build(store)
    assert second["paper"]["version"] == 2
    assert second["package_sha256"] != first["package_sha256"]
    assert (fakes.pdf_calls, fakes.files_calls) == (2, 6)
    assert len(store.list("handoff_package")) == 2
    assert build(store) == second
    assert (fakes.pdf_calls, fakes.files_calls) == (2, 6)


def test_a_failed_build_is_500_and_stores_and_caches_nothing(store, fakes):
    fakes.fail = "arxiv is down"
    status, body = call(api_handoff.post_package, store, {"paper_id": "2401.00001"})
    assert status == 500
    assert "arxiv is down" in body["error"]
    assert store.list("handoff_package") == []
    fakes.fail = None
    assert build(store)["paper"]["id"] == "2401.00001"
    assert fakes.pdf_calls == 2


@pytest.mark.parametrize("body", [None, [], {}, {"paper_id": None}, {"paper_id": 7}, {"paper_id": ""}, {"paper_id": ["a"]}])
def test_missing_or_non_string_paper_id_is_400(store, fakes, body):
    status, payload = call(api_handoff.post_package, store, body)
    assert status == 400 and "paper_id" in payload["error"]
    assert fakes.pdf_calls == 0


def test_unknown_paper_is_404(store, fakes):
    status, payload = call(api_handoff.post_package, store, {"paper_id": "2499.99999"})
    assert status == 404 and "2499.99999" in payload["error"]
    assert fakes.pdf_calls == 0


# --- render and repo_path -----------------------------------------------------

@pytest.mark.parametrize("agent", AGENTS)
def test_render_returns_the_rendered_prompt(store, fakes, agent):
    package = build(store)
    status, rendered = call(api_handoff.post_render, store,
                            {"package_sha256": package["package_sha256"], "agent": agent, "repo_path": None})
    assert status == 200
    assert set(rendered) == {"package_sha256", "agent", "detection", "text", "text_sha256"}
    assert rendered["agent"] == agent and rendered["package_sha256"] == package["package_sha256"]
    assert sha(rendered["text"].encode("utf-8")) == rendered["text_sha256"]
    assert rendered["detection"]["language"] is None


def test_render_with_a_real_directory_detects_it_and_empty_path_means_none(store, fakes):
    package = build(store)
    body = {"package_sha256": package["package_sha256"], "agent": "generic"}
    _, with_dir = call(api_handoff.post_render, store, {**body, "repo_path": str(TREE)})
    _, without = call(api_handoff.post_render, store, {**body, "repo_path": None})
    _, empty = call(api_handoff.post_render, store, {**body, "repo_path": ""})
    assert with_dir["detection"]["language"] is not None and without["detection"]["language"] is None
    assert with_dir["text_sha256"] != without["text_sha256"]
    assert empty == without


def test_repo_path_validation_gives_400_naming_the_path(store, fakes, tmp_path):
    package = build(store)
    a_file = tmp_path / "plain.txt"
    a_file.write_text("x")
    body = {"package_sha256": package["package_sha256"], "agent": "generic"}
    status, payload = call(api_handoff.post_render, store, {**body, "repo_path": str(tmp_path / "missing")})
    assert status == 400 and str(tmp_path / "missing") in payload["error"]
    status, payload = call(api_handoff.post_render, store, {**body, "repo_path": str(a_file)})
    assert status == 400 and str(a_file) in payload["error"]
    for bad in (7, True, ["x"], {"a": 1}):
        status, payload = call(api_handoff.post_render, store, {**body, "repo_path": bad})
        assert status == 400 and "repo_path" in payload["error"]


@pytest.mark.parametrize("agent", [None, "", "emacs", "Cursor", 3, ["codex"]])
def test_agent_outside_the_four_is_400(store, fakes, agent):
    package = build(store)
    status, payload = call(api_handoff.post_render, store, {"package_sha256": package["package_sha256"], "agent": agent})
    assert status == 400 and "agent" in payload["error"]


def test_render_input_errors(store, fakes):
    assert call(api_handoff.post_render, store, None)[0] == 400
    assert call(api_handoff.post_render, store, {"agent": "generic"})[0] == 400
    assert call(api_handoff.post_render, store, {"package_sha256": 4, "agent": "generic"})[0] == 400
    status, payload = call(api_handoff.post_render, store, {"package_sha256": "f" * 64, "agent": "generic"})
    assert status == 404 and "f" * 64 in payload["error"]


# --- downloads ----------------------------------------------------------------

def test_download_json_is_the_hash_body_and_its_sha256_equals_package_sha256(store, fakes):
    package = build(store)
    status, body = call(api_handoff.get_download_json, store, match=package["package_sha256"])
    assert status == 200 and isinstance(body, bytes)
    assert sha(body) == package["package_sha256"]
    parsed = json.loads(body)
    assert "package_sha256" not in parsed
    assert body == canonical_json({k: v for k, v in package.items() if k != "package_sha256"})
    assert D1.validate_package(store.get("handoff_package", package["package_sha256"])) == []


def test_download_with_package_sha256_embedded_cannot_hash_to_package_sha256(store, fakes):
    """RULINGS_2 item 3 toy, FAIL case: a body that embeds package_sha256 never hashes to it."""
    package = build(store)
    _, body = call(api_handoff.get_download_json, store, match=package["package_sha256"])
    embedded = canonical_json(package)
    assert sha(embedded) != package["package_sha256"]
    assert sha(body) == package["package_sha256"]
    served_raw = store.raw("handoff_package", package["package_sha256"])
    assert sha(served_raw) != package["package_sha256"]


def test_download_unknown_or_malformed_sha_is_404(store, fakes):
    assert call(api_handoff.get_download_json, store, match="e" * 64)[0] == 404
    assert call(api_handoff.get_download_json, store, match="not-a-hash")[0] == 404
    assert call(api_handoff.get_download_md, store, query={"agent": "codex"}, match="e" * 64)[0] == 404


@pytest.mark.parametrize("agent", AGENTS)
def test_download_md_is_the_rendered_text_bytes(store, fakes, agent):
    package = build(store)
    status, body = call(api_handoff.get_download_md, store, query={"agent": agent}, match=package["package_sha256"])
    _, rendered = call(api_handoff.post_render, store, {"package_sha256": package["package_sha256"], "agent": agent})
    assert status == 200 and isinstance(body, bytes)
    assert body == rendered["text"].encode("utf-8")
    assert sha(body) == rendered["text_sha256"]


def test_download_md_validates_agent_and_repo_path_like_render(store, fakes, tmp_path):
    package = build(store)
    key = package["package_sha256"]
    assert call(api_handoff.get_download_md, store, query={}, match=key)[0] == 400
    assert call(api_handoff.get_download_md, store, query={"agent": "vim"}, match=key)[0] == 400
    status, payload = call(api_handoff.get_download_md, store, query={"agent": "codex", "repo_path": str(tmp_path / "no")}, match=key)
    assert status == 400 and str(tmp_path / "no") in payload["error"]
    _, with_dir = call(api_handoff.get_download_md, store, query={"agent": "codex", "repo_path": str(TREE)}, match=key)
    _, none = call(api_handoff.get_download_md, store, query={"agent": "codex"}, match=key)
    _, empty = call(api_handoff.get_download_md, store, query={"agent": "codex", "repo_path": ""}, match=key)
    assert with_dir != none and empty == none


# --- registry and HTTP --------------------------------------------------------

def test_module_imports_directly_and_is_sixth_in_the_registry():
    importlib.import_module("impl.backend.api_handoff")
    loaded, routes = _load_routes()
    assert "api_handoff" in loaded
    assert loaded.index("api_handoff") == loaded.index("api_settings") + 1
    patterns = {r.pattern for _m, r, _h in routes}
    for _method, pattern, _handler in api_handoff.ROUTES:
        assert pattern in patterns


def serve(store):
    server = ApiV2.server(store, "127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, server.server_port


def http(port, method, path, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request("http://127.0.0.1:{}{}".format(port, path), data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, err.headers, err.read()


def test_end_to_end_over_http(store, fakes):
    server, port = serve(store)
    try:
        status, _h, raw = http(port, "GET", "/api/v2/health")
        assert "api_handoff" in json.loads(raw)["modules"]
        status, _h, raw = http(port, "POST", PACKAGE_REQ, {"paper_id": "2401.00001"})
        package = json.loads(raw)
        assert status == 200 and D1.validate_package(package) == []
        key = package["package_sha256"]
        status, _h, body = http(port, "GET", "/api/v2/handoff/download/{}.json".format(key))
        assert status == 200 and sha(body) == key
        status, _h, raw = http(port, "POST", "/api/v2/handoff/render", {"package_sha256": key, "agent": "claude_code", "repo_path": str(TREE)})
        rendered = json.loads(raw)
        query = "agent=claude_code&repo_path={}".format(urllib.request.quote(str(TREE)))
        status, _h, md = http(port, "GET", "/api/v2/handoff/download/{}.md?{}".format(key, query))
        assert status == 200 and md == rendered["text"].encode("utf-8") and sha(md) == rendered["text_sha256"]
        status, _h, raw = http(port, "POST", "/api/v2/handoff/render", {"package_sha256": key, "agent": "claude_code", "repo_path": "/no/such/dir"})
        assert status == 400 and "/no/such/dir" in json.loads(raw)["error"]
        status, _h, raw = http(port, "POST", PACKAGE_REQ, {"paper_id": "2499.99999"})
        assert status == 404
        assert fakes.pdf_calls == 1
    finally:
        server.shutdown()


def test_the_module_uses_only_stores_public_api_and_writes_no_meta():
    src = Path(api_handoff.__file__).read_text()
    for forbidden in ("set_meta", "get_meta", ".db", "store.db", "sqlite3", "urllib", "requests"):
        assert forbidden not in src, forbidden
