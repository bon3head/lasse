"""C2 behavior tests: feed route, event writes, event_id idempotency and undo."""

from __future__ import annotations

import hashlib
import importlib
import json
import re
import sys
import threading
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pytest

from impl.backend import api_feed, api_profile
from impl.backend.api_v2 import ApiV2, _load_routes
from impl.backend.store import Store, canonical_json
from impl.license_gate import resolve_license, summarize_for_card

TS = "2026-01-15T12:00:00+00:00"
NOW = datetime(2026, 1, 16, 12, 0, tzinfo=timezone.utc)
SEEDS = ["2401.00001", "2401.00002", "2401.00003"]
ALL_SOURCES = ["arxiv", "hf", "openalex", "s2", "github"]


def make_paper(pid, title="Fixture paper", categories=("cs.LG",), repo_ids=(), sources=None, listed_at=TS):
    body = {
        "id": pid,
        "version": 1,
        "title": title,
        "authors": ["Ada Lovelace"],
        "abstract": "An abstract for " + title,
        "categories": list(categories),
        "listed_at": listed_at,
        "sources": sources
        or {"arxiv": {"url": "https://arxiv.org/abs/" + pid, "fetched_at": TS}, "hf": None, "openalex": None, "s2": None},
        "repo_ids": list(repo_ids),
        "embedding_ref": None,
    }
    digest_src = {k: v for k, v in body.items() if k not in ("ingest_sha256", "embedding_ref")}
    body["ingest_sha256"] = hashlib.sha256(canonical_json(digest_src)).hexdigest()
    return body


def make_repo(rid, spdx, stars=10):
    state = {"MIT": "allow", "GPL-3.0": "flag"}.get(spdx, "block")
    return {
        "id": rid,
        "url": "https://github.com/" + rid,
        "spdx": spdx,
        "license_state": state,
        "stars": stars,
        "default_branch": "main",
        "languages": ["Python"],
        "fetched_at": TS,
    }


HF_ONLY = {"arxiv": None, "hf": {"url": "https://huggingface.co/papers/2401.00012", "fetched_at": TS}, "openalex": None, "s2": None}


def seeded_store(path=":memory:", listed_at=TS):
    store = Store(path)
    for repo in (
        make_repo("org/mit", "MIT", 300),
        make_repo("org/gpl", "GPL-3.0", 200),
        make_repo("org/unknown", None, 100),
        make_repo("org/noassert", "NOASSERTION", 50),
    ):
        store.put("repo", repo)
    for pid in SEEDS:
        store.put("paper", make_paper(pid, "Seed " + pid, listed_at=listed_at))
    store.put("paper", make_paper("2401.00004", "Allow Paper", repo_ids=("org/mit",), listed_at=listed_at))
    store.put("paper", make_paper("2401.00005", "Flag Paper", repo_ids=("org/gpl",), listed_at=listed_at))
    store.put("paper", make_paper("2401.00006", "Block Paper", repo_ids=("org/unknown",), listed_at=listed_at))
    store.put("paper", make_paper("2401.00007", "Noassertion Paper", repo_ids=("org/noassert",), listed_at=listed_at))
    store.put("paper", make_paper("2401.00008", "Plain Paper A", listed_at=listed_at))
    store.put("paper", make_paper("2401.00009", "Plain Paper B", listed_at=listed_at))
    store.put("paper", make_paper("2401.00012", "Hugging Face Only Paper", sources=HF_ONLY, listed_at=listed_at))
    return store


def put_profile(store, feed_size=8, sources_on=None, exploration_on=True):
    profile = {
        "user_id": "local",
        "onboarding": {"topics": ["cs.LG"], "seed_paper_ids": list(SEEDS)},
        "settings": {
            "default_agent": "generic",
            "exploration_on": exploration_on,
            "feed_size": feed_size,
            "sources_on": list(sources_on or ALL_SOURCES),
        },
    }
    store.put("user_profile", profile)
    return profile


def call(handler, store, *, query=None, body=None):
    req = {"method": "X", "path": "/", "match": None, "query": query or {}, "body": body, "store": store, "loaded_modules": []}
    return handler(req)


def get_feed(store, **query):
    return call(api_feed.get_feed, store, query=query)


def post_event(store, event_id, paper_id, action, feed_id, rank):
    body = {"event_id": event_id, "paper_id": paper_id, "action": action, "feed_id": feed_id, "rank": rank}
    return call(api_feed.post_event, store, body=body)


def post_undo(store, feed_id):
    return call(api_feed.post_undo, store, body={"feed_id": feed_id})


def events_of(store, paper_id=None):
    docs = store.list("swipe_event")
    return [d for d in docs if paper_id is None or d["paper_id"] == paper_id]


def card_for(cards, paper_id):
    return next(c for c in cards if c["paper"]["id"] == paper_id)


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch):
    monkeypatch.delenv("LASSE_FLAGS", raising=False)
    monkeypatch.setattr(api_profile, "_utcnow", lambda: NOW)


@pytest.fixture
def store():
    s = seeded_store()
    put_profile(s)
    return s


@pytest.fixture
def feed(store):
    status, body = get_feed(store)
    assert status == 200
    return body


def test_module_imports_directly_and_registers_after_api_profile():
    importlib.reload(api_feed)
    loaded, routes = _load_routes()
    assert loaded.index("api_feed") == loaded.index("api_profile") + 1
    assert {(m, r.pattern) for m, r, _h in routes} >= {
        ("GET", "^/api/v2/feed$"),
        ("POST", "^/api/v2/events$"),
        ("POST", "^/api/v2/events/undo$"),
    }


def test_no_rec_v3_import_and_no_private_store_access():
    get_feed(seeded_store())
    assert "impl.recommender.rec_v3" not in sys.modules
    source = Path(api_feed.__file__).read_text(encoding="utf-8")
    assert not re.search(r"^\s*(from|import)\s+.*rec_v3", source, re.M)
    assert "store.db" not in source and ".db." not in source


def test_feed_requires_a_profile():
    assert get_feed(Store(":memory:")) == (404, {"error": "no profile"})


def test_feed_returns_feed_and_cards_and_stores_the_feed(store):
    status, body = get_feed(store)
    assert status == 200
    feed = body["feed"]
    assert store.get("feed", feed["feed_id"]) == feed
    assert feed["rec_version"] == "v1" and feed["seed"] == 0
    assert [c["rank"] for c in body["cards"]] == [i["rank"] for i in feed["items"]] == list(range(1, len(feed["items"]) + 1))
    assert not set(SEEDS) & {c["paper"]["id"] for c in body["cards"]}
    for card in body["cards"]:
        assert set(card) == {"paper", "rank", "score", "is_explore", "repo"}
        assert card["paper"] == store.get("paper", card["paper"]["id"])
        assert card["is_explore"] is False


def test_feed_matches_the_seam_when_every_source_is_on(store):
    seam = api_profile.cold_start_feed(store, store.get("user_profile", "local"))
    _s, body = get_feed(store)
    assert body["feed"] == seam


def test_repo_card_uses_the_license_gate_call_form(store):
    _s, body = get_feed(store)
    mit = card_for(body["cards"], "2401.00004")["repo"]
    expected = summarize_for_card(
        resolve_license({"full_name": "org/mit", "license": {"spdx_id": "MIT", "key": "mit", "name": "MIT"}})
    )
    assert mit == {"id": "org/mit", "url": "https://github.com/org/mit", "license": expected}
    assert mit["license"]["state"] == "allow"
    assert card_for(body["cards"], "2401.00005")["repo"]["license"]["state"] == "flag"
    assert card_for(body["cards"], "2401.00008")["repo"] is None


def test_block_repo_papers_still_appear(store):
    _s, body = get_feed(store)
    unknown = card_for(body["cards"], "2401.00006")
    noassert = card_for(body["cards"], "2401.00007")
    assert unknown["repo"]["license"]["state"] == "block"
    assert noassert["repo"]["license"]["state"] == "block"
    assert unknown["paper"]["id"] == "2401.00006"


@pytest.mark.parametrize("raw", ["abc", "1.5", "1e3", "0x10", "--1", "٣"])
def test_seed_that_is_not_an_integer_is_400(store, raw):
    assert get_feed(store, seed=raw)[0] == 400


@pytest.mark.parametrize("raw", ["0", "7", "-3", "+5"])
def test_integer_seed_parses_and_the_stored_feed_keeps_the_seam_seed(store, raw):
    status, body = get_feed(store, seed=raw)
    assert status == 200
    assert body["feed"]["seed"] == 0
    assert store.get("feed", body["feed"]["feed_id"])["seed"] == 0


def test_feed_size_takes_effect():
    for size in (1, 3, 5):
        s = seeded_store()
        put_profile(s, feed_size=size)
        _st, body = get_feed(s)
        assert len(body["cards"]) == len(body["feed"]["items"]) == size


def test_feed_size_is_an_upper_bound_when_papers_run_out():
    s = seeded_store()
    put_profile(s, feed_size=50)
    _st, body = get_feed(s)
    assert len(body["cards"]) == 7


def test_sources_arxiv_drops_the_hf_only_paper_and_renumbers():
    s = seeded_store()
    put_profile(s, feed_size=50, sources_on=ALL_SOURCES)
    seam_ids = [i["paper_id"] for i in get_feed(s)[1]["feed"]["items"]]
    assert "2401.00012" in seam_ids
    put_profile(s, feed_size=50, sources_on=["arxiv"])
    status, body = get_feed(s)
    ids = [i["paper_id"] for i in body["feed"]["items"]]
    assert status == 200
    assert "2401.00012" not in ids
    assert ids == [p for p in seam_ids if p != "2401.00012"]
    assert [i["rank"] for i in body["feed"]["items"]] == list(range(1, len(ids) + 1))


def test_sources_hf_keeps_only_the_hf_paper():
    s = seeded_store()
    put_profile(s, feed_size=50, sources_on=["hf"])
    _st, body = get_feed(s)
    assert [i["paper_id"] for i in body["feed"]["items"]] == ["2401.00012"]
    assert body["feed"]["items"][0]["rank"] == 1


def test_sources_github_keeps_papers_with_repo_ids():
    s = seeded_store()
    put_profile(s, feed_size=50, sources_on=["github"])
    _st, body = get_feed(s)
    ids = {i["paper_id"] for i in body["feed"]["items"]}
    assert ids == {"2401.00004", "2401.00005", "2401.00006", "2401.00007"}


def test_source_filter_never_reorders_rescores_or_sets_explore():
    s = seeded_store()
    put_profile(s, feed_size=50)
    seam = api_profile.cold_start_feed(s, s.get("user_profile", "local"))
    put_profile(s, feed_size=50, sources_on=["github"])
    _st, body = get_feed(s)
    by_id = {i["paper_id"]: i for i in seam["items"]}
    for item in body["feed"]["items"]:
        assert item["score"] == by_id[item["paper_id"]]["score"]
        assert item["is_explore"] is False
    seam_order = [i["paper_id"] for i in seam["items"] if i["paper_id"] in {x["paper_id"] for x in body["feed"]["items"]}]
    assert [i["paper_id"] for i in body["feed"]["items"]] == seam_order


def test_stored_feed_id_is_recomputed_over_the_filtered_body():
    s = seeded_store()
    put_profile(s, feed_size=50)
    seam_id = get_feed(s)[1]["feed"]["feed_id"]
    put_profile(s, feed_size=50, sources_on=["github"])
    _st, body = get_feed(s)
    feed = body["feed"]
    rest = {k: feed[k] for k in ("user_id", "rec_version", "seed", "items")}
    assert feed["feed_id"] == "cold-local-" + hashlib.sha256(canonical_json(rest)).hexdigest()[:12]
    assert feed["feed_id"] != seam_id
    assert s.get("feed", feed["feed_id"]) == feed


def test_empty_candidate_set_gives_an_empty_feed():
    s = Store(":memory:")
    for pid in SEEDS:
        s.put("paper", make_paper(pid))
    put_profile(s)
    status, body = get_feed(s)
    assert status == 200 and body["cards"] == [] and body["feed"]["items"] == []


def first_item(feed):
    item = feed["feed"]["items"][0]
    return item["paper_id"], feed["feed"]["feed_id"], item["rank"]


def test_toy_a_like_writes_one_event(store, feed):
    paper_id, feed_id, rank = first_item(feed)
    before = store.swipe_event_count()
    status, body = post_event(store, "11111111-1111-4111-8111-111111111111", paper_id, "like", feed_id, rank)
    assert status == 200 and body["duplicate"] is False
    assert store.swipe_event_count() == before + 1
    (event,) = events_of(store, paper_id)
    assert event["action"] == "like"
    assert event["feed_id"] == feed_id and event["rank"] == rank
    assert event["rec_version"] == feed["feed"]["rec_version"] == "v1"
    assert event["user_id"] == "local"
    assert set(event) == {"user_id", "paper_id", "action", "ts", "feed_id", "rank", "rec_version"}


def test_toy_a_double_fire_with_distinct_event_ids_is_two_events_and_is_detectable(store, feed):
    paper_id, feed_id, rank = first_item(feed)
    post_event(store, "evt-a", paper_id, "like", feed_id, rank)
    post_event(store, "evt-b", paper_id, "like", feed_id, rank)
    assert len(events_of(store, paper_id)) == 2


@pytest.mark.parametrize("action", ["like", "dislike", "save", "skip"])
def test_each_action_writes_exactly_one_event(store, feed, action):
    paper_id, feed_id, rank = first_item(feed)
    post_event(store, "evt-" + action, paper_id, action, feed_id, rank)
    assert [e["action"] for e in events_of(store)] == [action]


def test_duplicate_event_id_writes_nothing_and_returns_200(store, feed):
    paper_id, feed_id, rank = first_item(feed)
    first = post_event(store, "dup-1", paper_id, "like", feed_id, rank)
    second = post_event(store, "dup-1", paper_id, "like", feed_id, rank)
    assert first[0] == 200 and second[0] == 200
    assert second[1]["duplicate"] is True and second[1]["event"] is None
    assert store.swipe_event_count() == 1
    assert all("event_id" not in e for e in store.list("swipe_event"))


def test_event_id_meta_is_a_json_string_with_feed_id_and_rank(store, feed):
    paper_id, feed_id, rank = first_item(feed)
    post_event(store, "meta-1", paper_id, "save", feed_id, rank)
    raw = store.get_meta(paper_id, "event_id:meta-1")
    assert isinstance(raw, str) and not raw.startswith("b'")
    assert json.loads(raw) == {"feed_id": feed_id, "rank": rank}
    assert raw == canonical_json({"feed_id": feed_id, "rank": rank}).decode("utf-8")
    assert store.get_meta(paper_id, "event_id:never-sent") is None


def test_write_order_is_get_meta_then_put_then_set_meta(store, feed, monkeypatch):
    paper_id, feed_id, rank = first_item(feed)
    calls = []
    for name in ("get_meta", "put", "set_meta"):
        original = getattr(store, name)

        def spy(*args, _name=name, _original=original, **kwargs):
            calls.append((_name, args[0] if _name == "put" else args[1]))
            return _original(*args, **kwargs)

        monkeypatch.setattr(store, name, spy)
    post_event(store, "order-1", paper_id, "like", feed_id, rank)
    relevant = [c for c in calls if c[0] in ("get_meta", "set_meta") or c == ("put", "swipe_event")]
    assert [c[0] for c in relevant] == ["get_meta", "put", "set_meta"]
    assert relevant[0][1] == relevant[2][1] == "event_id:order-1"


def test_a_crash_between_put_and_set_meta_keeps_the_event(store, feed, monkeypatch):
    paper_id, feed_id, rank = first_item(feed)

    def boom(*_a, **_k):
        raise RuntimeError("crash")

    monkeypatch.setattr(store, "set_meta", boom)
    with pytest.raises(RuntimeError):
        post_event(store, "crash-1", paper_id, "like", feed_id, rank)
    assert store.swipe_event_count() == 1


@pytest.mark.parametrize(
    "mutate",
    [
        {"event_id": ""},
        {"event_id": 5},
        {"event_id": "x" * 200},
        {"action": "dismiss"},
        {"action": None},
        {"rank": 0},
        {"rank": True},
        {"rank": "1"},
        {"paper_id": ""},
        {"feed_id": 3},
    ],
)
def test_bad_event_bodies_are_400_and_write_nothing(store, feed, mutate):
    paper_id, feed_id, rank = first_item(feed)
    body = {"event_id": "ok-1", "paper_id": paper_id, "action": "like", "feed_id": feed_id, "rank": rank, **mutate}
    assert call(api_feed.post_event, store, body=body)[0] == 400
    assert store.swipe_event_count() == 0


def test_non_object_bodies_are_400(store):
    assert call(api_feed.post_event, store, body=[1])[0] == 400
    assert call(api_feed.post_undo, store, body=[1])[0] == 400
    assert call(api_feed.post_undo, store, body={})[0] == 400


def test_event_for_unknown_feed_paper_or_rank(store, feed):
    paper_id, feed_id, rank = first_item(feed)
    assert post_event(store, "e1", paper_id, "like", "no-such-feed", rank)[0] == 404
    assert post_event(store, "e2", "2401.00099", "like", feed_id, rank)[0] == 400
    assert post_event(store, "e3", SEEDS[0], "like", feed_id, rank)[0] == 400
    assert post_event(store, "e4", paper_id, "like", feed_id, rank + 5)[0] == 400
    assert store.swipe_event_count() == 0
    assert store.get_meta(paper_id, "event_id:e4") is None


def latest_save_state(store, paper_id):
    states = [e["action"] for e in store.list("swipe_event", paper_id=paper_id) if e["action"] in ("save", "unsave")]
    return states[-1] if states else None


def test_undo_of_save_writes_unsave_so_the_paper_ends_unsaved(store, feed):
    paper_id, feed_id, rank = first_item(feed)
    post_event(store, "s1", paper_id, "save", feed_id, rank)
    assert latest_save_state(store, paper_id) == "save"
    status, body = post_undo(store, feed_id)
    assert status == 200
    assert body["event"]["action"] == "unsave" and body["undone"]["action"] == "save"
    assert body["event"]["paper_id"] == paper_id and body["event"]["rank"] == rank
    assert latest_save_state(store, paper_id) == "unsave"
    assert [e["action"] for e in events_of(store)] == ["save", "unsave"]


@pytest.mark.parametrize("action", ["like", "dislike"])
def test_undo_of_like_or_dislike_writes_skip(store, feed, action):
    paper_id, feed_id, rank = first_item(feed)
    post_event(store, "l1", paper_id, action, feed_id, rank)
    _s, body = post_undo(store, feed_id)
    assert body["event"]["action"] == "skip"
    assert [e["action"] for e in events_of(store)] == [action, "skip"]


def test_undo_of_skip_writes_nothing_but_reports_the_card(store, feed):
    paper_id, feed_id, rank = first_item(feed)
    post_event(store, "k1", paper_id, "skip", feed_id, rank)
    status, body = post_undo(store, feed_id)
    assert status == 200 and body["event"] is None
    assert body["undone"]["paper_id"] == paper_id and body["undone"]["action"] == "skip"
    assert store.swipe_event_count() == 1


def test_undo_with_nothing_to_undo_writes_nothing(store, feed):
    status, body = post_undo(store, feed["feed"]["feed_id"])
    assert (status, body) == (200, {"undone": None, "event": None})
    assert store.swipe_event_count() == 0


def test_repeated_undo_walks_back_one_action_at_a_time(store, feed):
    items = feed["feed"]["items"]
    feed_id = feed["feed"]["feed_id"]
    a, b, c = items[0], items[1], items[2]
    post_event(store, "w1", a["paper_id"], "like", feed_id, a["rank"])
    post_event(store, "w2", b["paper_id"], "save", feed_id, b["rank"])
    post_event(store, "w3", c["paper_id"], "skip", feed_id, c["rank"])
    undone = [post_undo(store, feed_id)[1]["undone"] for _ in range(4)]
    assert [u["paper_id"] if u else None for u in undone] == [c["paper_id"], b["paper_id"], a["paper_id"], None]
    assert [e["action"] for e in events_of(store)] == ["like", "save", "skip", "unsave", "skip"]
    assert latest_save_state(store, b["paper_id"]) == "unsave"


def test_undo_does_not_undo_its_own_reversal_and_new_actions_stack_on_top(store, feed):
    items = feed["feed"]["items"]
    feed_id = feed["feed"]["feed_id"]
    a, b = items[0], items[1]
    post_event(store, "r1", a["paper_id"], "save", feed_id, a["rank"])
    post_undo(store, feed_id)
    post_event(store, "r2", b["paper_id"], "save", feed_id, b["rank"])
    body = post_undo(store, feed_id)[1]
    assert body["undone"]["paper_id"] == b["paper_id"]
    assert body["event"]["action"] == "unsave"
    assert post_undo(store, feed_id)[1]["undone"] is None
    assert latest_save_state(store, a["paper_id"]) == "unsave"


def test_undo_unknown_feed_is_404(store):
    assert post_undo(store, "no-such-feed")[0] == 404


def test_undo_is_scoped_to_its_feed(store, feed):
    paper_id, feed_id, rank = first_item(feed)
    post_event(store, "f1", paper_id, "like", feed_id, rank)
    other = dict(store.get("feed", feed_id), feed_id="cold-local-other")
    store.put("feed", other)
    assert post_undo(store, "cold-local-other")[1]["undone"] is None
    assert post_undo(store, feed_id)[1]["undone"]["action"] == "like"


def test_undo_reversals_carry_the_feed_rec_version_and_validate(store, feed):
    paper_id, feed_id, rank = first_item(feed)
    post_event(store, "v1", paper_id, "save", feed_id, rank)
    _s, body = post_undo(store, feed_id)
    assert body["event"]["rec_version"] == "v1" and body["event"]["feed_id"] == feed_id
    assert "event_id" not in body["event"]


def serve(store):
    server = ApiV2.server(store, "127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def http(server, method, path, payload=None, raw=None):
    data = raw if raw is not None else (None if payload is None else json.dumps(payload).encode("utf-8"))
    req = urllib.request.Request("http://127.0.0.1:{}{}".format(server.server_port, path), data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


def test_http_round_trip_through_api_v2(store):
    server = serve(store)
    try:
        status, health = http(server, "GET", "/api/v2/health")
        assert status == 200 and "api_feed" in health["modules"]
        assert http(server, "GET", "/api/v2/feed?seed=abc")[0] == 400
        status, body = http(server, "GET", "/api/v2/feed?seed=3")
        assert status == 200 and body["cards"]
        feed_id = body["feed"]["feed_id"]
        card = body["cards"][0]
        event = {"event_id": "http-1", "paper_id": card["paper"]["id"], "action": "save", "feed_id": feed_id, "rank": card["rank"]}
        assert http(server, "POST", "/api/v2/events", event)[0] == 200
        assert http(server, "POST", "/api/v2/events", event)[1]["duplicate"] is True
        assert store.swipe_event_count() == 1
        status, undo = http(server, "POST", "/api/v2/events/undo", {"feed_id": feed_id})
        assert status == 200 and undo["event"]["action"] == "unsave"
        assert http(server, "POST", "/api/v2/events", raw=b"{nope")[0] == 400
        assert http(server, "POST", "/api/v2/events/undo", {"feed_id": "x"})[0] == 404
    finally:
        server.shutdown()
