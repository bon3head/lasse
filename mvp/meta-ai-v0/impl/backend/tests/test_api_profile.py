"""C1 behavior tests: onboarding routes, profile persistence, and the cold-start seam."""

from __future__ import annotations

import hashlib
import importlib
import json
import sys
import threading
import urllib.error
import urllib.request
from datetime import datetime, timezone

import pytest

from impl.backend import api_profile
from impl.backend.api_v2 import ApiV2, _load_routes
from impl.backend.store import Store, canonical_json
from impl.recommender import recommender

TS = "2026-01-15T12:00:00+00:00"
NOW = datetime(2026, 1, 16, 12, 0, tzinfo=timezone.utc)
SEEDS = ["2401.00001", "2401.00002", "2401.00003"]


def make_paper(pid, title="Fixture paper", abstract="An abstract.", categories=("cs.LG",), repo_ids=(), listed_at=TS):
    body = {
        "id": pid,
        "version": 1,
        "title": title,
        "authors": ["Ada Lovelace"],
        "abstract": abstract,
        "categories": list(categories),
        "listed_at": listed_at,
        "sources": {"arxiv": {"url": "https://arxiv.org/abs/" + pid, "fetched_at": TS}, "hf": None, "openalex": None, "s2": None},
        "repo_ids": list(repo_ids),
        "embedding_ref": None,
    }
    digest_src = {k: v for k, v in body.items() if k not in ("ingest_sha256", "embedding_ref")}
    body["ingest_sha256"] = hashlib.sha256(canonical_json(digest_src)).hexdigest()
    return body


def make_repo(rid, stars):
    return {
        "id": rid,
        "url": "https://github.com/" + rid,
        "spdx": "MIT",
        "license_state": "allow",
        "stars": stars,
        "default_branch": "main",
        "languages": ["Python"],
        "fetched_at": TS,
    }


def seeded_store(path=":memory:"):
    store = Store(path)
    store.put("repo", make_repo("org/hot", 500))
    store.put("repo", make_repo("org/warm", 50))
    store.put("paper", make_paper("2401.00001", "Graph Neural Networks", "Message passing on graphs.", ("cs.LG", "stat.ML")))
    store.put("paper", make_paper("2401.00002", "Diffusion Models", "Denoising generative models.", ("cs.CV",)))
    store.put("paper", make_paper("2401.00003", "Retrieval Augmented Generation", "Lookup then generate.", ("cs.CL",)))
    store.put("paper", make_paper("2401.00004", "Hot Paper", "Has a popular repo.", ("cs.LG",), ("org/hot",)))
    store.put("paper", make_paper("2401.00005", "Warm Paper", "Has a smaller repo.", ("cs.CL",), ("org/warm",)))
    store.put("paper", make_paper("2401.00006", "Plain Paper", "No repo at all.", ("cs.AI",)))
    return store


def call(handler, store, *, query=None, body=None):
    req = {"method": "X", "path": "/", "match": None, "query": query or {}, "body": body, "store": store, "loaded_modules": []}
    return handler(req)


def good_body(topics=("cs.LG",), seeds=tuple(SEEDS)):
    return {"topics": list(topics), "seed_paper_ids": list(seeds)}


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch):
    monkeypatch.delenv("LASSE_FLAGS", raising=False)
    monkeypatch.setattr(api_profile, "_utcnow", lambda: NOW)


def test_module_imports_directly_and_registers_first():
    importlib.reload(api_profile)
    loaded, routes = _load_routes()
    assert loaded[0] == "api_profile"
    assert {(m, r.pattern) for m, r, _h in routes} >= {
        ("GET", "^/api/v2/topics$"),
        ("GET", "^/api/v2/papers/search$"),
        ("GET", "^/api/v2/profile$"),
        ("POST", "^/api/v2/profile$"),
    }


def test_topics_are_distinct_sorted_categories():
    status, body = call(api_profile.get_topics, seeded_store())
    assert status == 200
    assert body == {"topics": ["cs.AI", "cs.CL", "cs.CV", "cs.LG", "stat.ML"]}


def test_topics_empty_store():
    assert call(api_profile.get_topics, Store(":memory:")) == (200, {"topics": []})


def test_search_is_case_insensitive_over_title_and_abstract():
    store = seeded_store()
    _s, by_title = call(api_profile.search_papers, store, query={"q": "DIFFUSION"})
    assert [p["id"] for p in by_title["papers"]] == ["2401.00002"]
    _s, by_abstract = call(api_profile.search_papers, store, query={"q": "message PASSING"})
    assert [p["id"] for p in by_abstract["papers"]] == ["2401.00001"]
    _s, none = call(api_profile.search_papers, store, query={"q": "zzz-no-such"})
    assert none["papers"] == []


def test_search_caps_at_twenty_and_filters_by_topic():
    store = Store(":memory:")
    for i in range(25):
        store.put("paper", make_paper("2402.%05d" % (i + 1), "Scaling study %d" % i))
    _s, body = call(api_profile.search_papers, store, query={"q": "scaling"})
    assert len(body["papers"]) == 20
    store = seeded_store()
    _s, body = call(api_profile.search_papers, store, query={"q": "", "topics": "cs.CL,cs.CV"})
    assert sorted(p["id"] for p in body["papers"]) == ["2401.00002", "2401.00003", "2401.00005"]


def test_get_profile_404_until_posted():
    store = seeded_store()
    assert call(api_profile.get_profile, store)[0] == 404
    assert call(api_profile.post_profile, store, body=good_body())[0] == 200
    status, profile = call(api_profile.get_profile, store)
    assert status == 200 and profile["user_id"] == "local"


def test_profile_persists_across_a_fresh_store_on_the_same_db(tmp_path):
    db = str(tmp_path / "lasse.sqlite3")
    status, body = call(api_profile.post_profile, seeded_store(db), body=good_body(topics=("cs.LG", "cs.CL")))
    assert status == 200
    reopened = Store(db)
    stored = reopened.get("user_profile", "local")
    assert stored == body["profile"]
    assert stored["onboarding"] == {"topics": ["cs.LG", "cs.CL"], "seed_paper_ids": SEEDS}
    assert stored["settings"] == {
        "default_agent": "generic",
        "exploration_on": True,
        "feed_size": 8,
        "sources_on": ["arxiv", "hf", "github"],
    }
    assert call(api_profile.get_profile, reopened) == (200, stored)
    assert reopened.get("feed", body["first_feed"]["feed_id"]) == body["first_feed"]


@pytest.mark.parametrize(
    "seeds",
    [[], SEEDS[:1], SEEDS[:2], SEEDS + ["2401.00004", "2401.00005", "2401.00006"], [SEEDS[0]] * 3],
    ids=["0-seeds", "1-seed", "2-seeds", "6-seeds", "duplicates"],
)
def test_bad_seed_counts_give_400_and_write_nothing(seeds):
    store = seeded_store()
    status, body = call(api_profile.post_profile, store, body={"topics": [], "seed_paper_ids": seeds})
    assert status == 400 and "error" in body
    assert store.get("user_profile", "local") is None
    assert store.list("feed") == []


def test_five_seeds_are_accepted():
    store = seeded_store()
    seeds = SEEDS + ["2401.00004", "2401.00005"]
    assert call(api_profile.post_profile, store, body=good_body(seeds=seeds))[0] == 200


@pytest.mark.parametrize(
    "body",
    [
        None,
        [],
        {"topics": "cs.LG", "seed_paper_ids": SEEDS},
        {"topics": [], "seed_paper_ids": "2401.00001"},
        {"topics": [], "seed_paper_ids": [1, 2, 3]},
        {"topics": ["cs.LG", "cs.LG"], "seed_paper_ids": SEEDS},
        {"topics": [""], "seed_paper_ids": SEEDS},
        {"topics": []},
        {"topics": [], "seed_paper_ids": ["2401.00001", "2401.00002", "not-an-id"]},
        {"topics": [], "seed_paper_ids": ["2401.00001", "2401.00002", "2499.99999"]},
    ],
)
def test_malformed_bodies_give_400(body):
    store = seeded_store()
    assert call(api_profile.post_profile, store, body=body)[0] == 400
    assert store.get("user_profile", "local") is None


def test_reposting_keeps_existing_settings():
    store = seeded_store()
    call(api_profile.post_profile, store, body=good_body())
    stored = store.get("user_profile", "local")
    stored["settings"]["feed_size"] = 3
    stored["settings"]["default_agent"] = "codex"
    store.put("user_profile", stored)
    _s, body = call(api_profile.post_profile, store, body=good_body(topics=("cs.CL",)))
    assert body["profile"]["settings"]["feed_size"] == 3
    assert body["profile"]["settings"]["default_agent"] == "codex"
    assert body["profile"]["onboarding"]["topics"] == ["cs.CL"]
    assert len(store.list("user_profile")) == 1


def test_seam_flag_off_calls_v1_cold_start_rank(monkeypatch):
    calls = []
    real = recommender.cold_start_rank

    def spy(papers, **kwargs):
        calls.append((len(papers), kwargs))
        return real(papers, **kwargs)

    monkeypatch.setattr(recommender, "cold_start_rank", spy)
    store = seeded_store()
    status, body = call(api_profile.post_profile, store, body=good_body())
    assert status == 200
    assert len(calls) == 1
    assert calls[0][1]["now"] == NOW and calls[0][1]["top_n"] == 8
    feed = body["first_feed"]
    assert feed["rec_version"] == "v1"
    assert feed["user_id"] == "local" and feed["seed"] == 0


def test_seam_flag_on_without_rec_v3_falls_back_to_v1(monkeypatch):
    monkeypatch.setenv("LASSE_FLAGS", "rec_v3")
    monkeypatch.setitem(sys.modules, "impl.recommender.rec_v3", None)
    with pytest.raises(ImportError):
        importlib.import_module("impl.recommender.rec_v3")
    calls = []
    real = recommender.cold_start_rank
    monkeypatch.setattr(recommender, "cold_start_rank", lambda papers, **kw: calls.append(1) or real(papers, **kw))
    store = seeded_store()
    status, body = call(api_profile.post_profile, store, body=good_body())
    assert status == 200
    assert body["first_feed"]["rec_version"] == "v1"
    assert calls == [1]
    assert store.get("feed", body["first_feed"]["feed_id"])["rec_version"] == "v1"


def test_first_feed_is_ranked_stored_and_excludes_seeds():
    store = seeded_store()
    _s, body = call(api_profile.post_profile, store, body=good_body())
    items = body["first_feed"]["items"]
    assert [i["paper_id"] for i in items] == ["2401.00004", "2401.00005", "2401.00006"]
    assert [i["rank"] for i in items] == [1, 2, 3]
    assert [i["score"] for i in items] == [250.0, 25.0, 0.0]
    assert all(i["is_explore"] is False for i in items)
    assert not {i["paper_id"] for i in items} & set(SEEDS)
    assert store.get("feed", body["first_feed"]["feed_id"]) == body["first_feed"]


def test_first_feed_respects_feed_size_and_recency_window():
    store = seeded_store()
    store.put("paper", make_paper("2401.00007", "Ancient", "Old.", ("cs.AI",), listed_at="2025-01-01T00:00:00+00:00"))
    _s, body = call(api_profile.post_profile, store, body=good_body())
    assert "2401.00007" not in [i["paper_id"] for i in body["first_feed"]["items"]]
    stored = store.get("user_profile", "local")
    stored["settings"]["feed_size"] = 2
    store.put("user_profile", stored)
    _s, body = call(api_profile.post_profile, store, body=good_body())
    assert len(body["first_feed"]["items"]) == 2


def test_same_inputs_give_same_feed_id():
    first = call(api_profile.post_profile, seeded_store(), body=good_body())[1]["first_feed"]
    second = call(api_profile.post_profile, seeded_store(), body=good_body())[1]["first_feed"]
    assert first["feed_id"] == second["feed_id"]


def _http(port, path, method="GET", body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request("http://127.0.0.1:{}{}".format(port, path), data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def test_http_round_trip_and_fault_injection(monkeypatch):
    monkeypatch.setenv("LASSE_QA", "1")
    store = seeded_store()
    server = ApiV2.server(store, "127.0.0.1", 0)
    port = server.server_port
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        status, health = _http(port, "/api/v2/health")
        assert status == 200 and health["modules"][0] == "api_profile"
        assert _http(port, "/api/v2/profile")[0] == 404
        assert _http(port, "/api/v2/topics")[1]["topics"][0] == "cs.AI"
        assert _http(port, "/api/v2/papers/search?q=diffusion")[1]["papers"][0]["id"] == "2401.00002"
        assert _http(port, "/api/v2/profile", "POST", {"topics": [], "seed_paper_ids": []})[0] == 400
        status, body = _http(port, "/api/v2/profile", "POST", good_body())
        assert status == 200 and body["first_feed"]["rec_version"] == "v1"
        assert _http(port, "/api/v2/profile")[1] == body["profile"]
        assert _http(port, "/api/v2/topics?_fault=empty")[1] == {"topics": []}
        assert _http(port, "/api/v2/profile?_fault=empty")[0] == 404
        assert _http(port, "/api/v2/topics?_fault=500")[0] == 500
    finally:
        server.shutdown()
