"""C3 behavior tests: saved library list, sorts, filter and unsave."""

from __future__ import annotations

import importlib
import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from impl.backend import api_feed, api_library, api_profile
from impl.backend.api_v2 import ApiV2, _load_routes
from impl.backend.store import Store
from impl.backend.tests.test_api_feed import (
    NOW,
    get_feed,
    make_paper,
    post_event,
    post_undo,
    put_profile,
    seeded_store,
)

T1 = "2026-02-01T10:00:00+00:00"
T2 = "2026-02-02T10:00:00+00:00"
T3 = "2026-02-03T10:00:00+00:00"
T4 = "2026-02-04T10:00:00+00:00"
T5 = "2026-02-05T10:00:00+00:00"


@pytest.fixture(autouse=True)
def flags_off(monkeypatch):
    monkeypatch.setattr(api_profile, "_utcnow", lambda: NOW)
    monkeypatch.delenv("LASSE_FLAGS", raising=False)
    monkeypatch.delenv("LASSE_QA", raising=False)


@pytest.fixture
def store():
    s = Store(":memory:")
    s.put("paper", make_paper("2401.10001", "Alpha Attention", listed_at="2026-01-10T00:00:00+00:00"))
    s.put("paper", make_paper("2401.10002", "Beta Networks", listed_at="2026-01-12T00:00:00+00:00"))
    s.put("paper", make_paper("2401.10003", "Gamma Sparse Methods", listed_at="2026-01-11T00:00:00+00:00"))
    return s


def call(handler, store, *, query=None, body=None):
    req = {"method": "X", "path": "/", "match": None, "query": query or {}, "body": body, "store": store, "loaded_modules": []}
    return handler(req)


def library(store, **query):
    status, body = call(api_library.get_library, store, query=query)
    assert status == 200, body
    return body


def ids(store, **query):
    return [item["paper"]["id"] for item in library(store, **query)["items"]]


def unsave(store, paper_id):
    return call(api_library.post_unsave, store, body={"paper_id": paper_id})


def write(store, paper_id, action, ts, *, feed_id="f1", rank=1, rec_version="v1", user_id="local"):
    store.put(
        "swipe_event",
        {"user_id": user_id, "paper_id": paper_id, "action": action, "ts": ts, "feed_id": feed_id, "rank": rank, "rec_version": rec_version},
    )


def events(store, paper_id=None):
    return [e for e in store.list("swipe_event") if paper_id is None or e["paper_id"] == paper_id]


def saved_at(store, paper_id):
    return {i["paper"]["id"]: i["saved_at"] for i in library(store)["items"]}.get(paper_id)


def test_module_imports_directly_and_registers_after_api_feed():
    importlib.reload(api_library)
    loaded, routes = _load_routes()
    assert loaded.index("api_library") == loaded.index("api_feed") + 1
    assert {(m, r.pattern) for m, r, _h in routes} >= {
        ("GET", "^/api/v2/library$"),
        ("POST", "^/api/v2/library/unsave$"),
    }


def test_module_does_not_touch_rec_v3_or_private_store_members():
    text = Path(api_library.__file__).read_text(encoding="utf-8")
    assert "rec_v3" not in text
    assert "store.db" not in text and "._" not in text.replace("__future__", "")


def test_empty_store_is_an_empty_library(store):
    assert library(store) == {"items": [], "count": 0}


def test_a_save_appears_with_paper_and_saved_at(store):
    write(store, "2401.10001", "save", T1)
    body = library(store)
    assert body["count"] == 1
    (item,) = body["items"]
    assert set(item) == {"paper", "saved_at"}
    assert item["paper"] == store.get("paper", "2401.10001")
    assert item["saved_at"] == T1


def test_toy_save_then_unsave_leaves_the_library_empty(store):
    write(store, "2401.10001", "save", T1)
    assert ids(store) == ["2401.10001"]
    status, body = unsave(store, "2401.10001")
    assert status == 200 and body["event"]["action"] == "unsave"
    assert library(store) == {"items": [], "count": 0}


def test_toy_through_the_real_feed_routes_save_then_library_unsave():
    s = seeded_store()
    put_profile(s)
    feed = get_feed(s)[1]
    item = feed["feed"]["items"][0]
    feed_id = feed["feed"]["feed_id"]
    assert post_event(s, "e1", item["paper_id"], "save", feed_id, item["rank"])[0] == 200
    assert ids(s) == [item["paper_id"]]
    assert unsave(s, item["paper_id"])[0] == 200
    assert ids(s) == []


def test_like_dislike_and_skip_never_change_saved(store):
    write(store, "2401.10001", "save", T1)
    write(store, "2401.10001", "like", T2)
    write(store, "2401.10001", "dislike", T3)
    write(store, "2401.10001", "skip", T4)
    assert ids(store) == ["2401.10001"]
    assert saved_at(store, "2401.10001") == T1
    write(store, "2401.10002", "like", T1)
    write(store, "2401.10003", "skip", T1)
    assert ids(store) == ["2401.10001"]


def test_a_c2_undo_of_a_save_is_not_in_the_library():
    s = seeded_store()
    put_profile(s)
    feed = get_feed(s)[1]
    item = feed["feed"]["items"][0]
    feed_id = feed["feed"]["feed_id"]
    post_event(s, "e1", item["paper_id"], "save", feed_id, item["rank"])
    assert ids(s) == [item["paper_id"]]
    assert post_undo(s, feed_id)[0] == 200
    assert ids(s) == []


def test_newest_event_wins_across_feeds(store):
    write(store, "2401.10001", "save", T1, feed_id="feed-a")
    write(store, "2401.10001", "unsave", T2, feed_id="feed-b")
    assert ids(store) == []
    write(store, "2401.10001", "save", T3, feed_id="feed-c")
    assert ids(store) == ["2401.10001"]


def test_other_users_events_are_ignored(store):
    write(store, "2401.10001", "save", T1, user_id="someone-else")
    assert ids(store) == []
    write(store, "2401.10002", "save", T1)
    write(store, "2401.10002", "unsave", T2, user_id="someone-else")
    assert ids(store) == ["2401.10002"]


def test_duplicate_saves_do_not_move_saved_at(store):
    write(store, "2401.10001", "save", T1)
    write(store, "2401.10001", "save", T2)
    write(store, "2401.10001", "save", T3)
    assert library(store)["count"] == 1
    assert saved_at(store, "2401.10001") == T1


def test_duplicate_unsaves_leave_it_unsaved_and_resave_uses_the_first_save_after(store):
    write(store, "2401.10001", "save", T1)
    write(store, "2401.10001", "unsave", T2)
    write(store, "2401.10001", "unsave", T3)
    assert ids(store) == []
    write(store, "2401.10001", "save", T4)
    write(store, "2401.10001", "save", T5)
    assert saved_at(store, "2401.10001") == T4


def test_resave_after_unsave_sets_a_new_saved_at(store):
    write(store, "2401.10001", "save", T1)
    write(store, "2401.10001", "unsave", T2)
    write(store, "2401.10001", "save", T3)
    assert saved_at(store, "2401.10001") == T3


def test_unsave_before_any_save_does_not_block_a_later_save(store):
    write(store, "2401.10001", "unsave", T1)
    write(store, "2401.10001", "save", T2)
    assert saved_at(store, "2401.10001") == T2


def test_events_are_never_deduped_or_deleted(store):
    write(store, "2401.10001", "save", T1)
    write(store, "2401.10001", "save", T2)
    library(store)
    unsave(store, "2401.10001")
    assert [e["action"] for e in events(store)] == ["save", "save", "unsave"]


def seed_three(store):
    write(store, "2401.10001", "save", T3)
    write(store, "2401.10002", "save", T1)
    write(store, "2401.10003", "save", T2)


def test_default_sort_is_saved_at_newest_first(store):
    seed_three(store)
    assert ids(store) == ["2401.10001", "2401.10003", "2401.10002"]


@pytest.mark.parametrize(
    "sort,order,expected",
    [
        ("saved_at", "desc", ["2401.10001", "2401.10003", "2401.10002"]),
        ("saved_at", "asc", ["2401.10002", "2401.10003", "2401.10001"]),
        ("listed_at", "desc", ["2401.10002", "2401.10003", "2401.10001"]),
        ("listed_at", "asc", ["2401.10001", "2401.10003", "2401.10002"]),
    ],
)
def test_both_sorts_in_both_orders(store, sort, order, expected):
    seed_three(store)
    assert ids(store, sort=sort, order=order) == expected


def test_sort_without_order_defaults_to_desc_and_order_without_sort_to_saved_at(store):
    seed_three(store)
    assert ids(store, sort="listed_at") == ["2401.10002", "2401.10003", "2401.10001"]
    assert ids(store, order="asc") == ["2401.10002", "2401.10003", "2401.10001"]


def test_saved_at_sort_compares_instants_not_strings(store):
    write(store, "2401.10001", "save", "2026-02-01T23:00:00-05:00")
    write(store, "2401.10002", "save", "2026-02-02T01:00:00+00:00")
    assert ids(store, sort="saved_at", order="asc") == ["2401.10002", "2401.10001"]
    assert ids(store, sort="saved_at", order="desc") == ["2401.10001", "2401.10002"]


def test_ties_break_by_paper_id_in_both_orders(store):
    for pid in ("2401.10003", "2401.10001", "2401.10002"):
        write(store, pid, "save", T1)
    assert ids(store, order="asc") == ["2401.10001", "2401.10002", "2401.10003"]
    assert ids(store, order="desc") == ["2401.10001", "2401.10002", "2401.10003"]


@pytest.mark.parametrize("query", [{"sort": "title"}, {"order": "up"}, {"sort": ""}, {"order": "ASC"}])
def test_bad_sort_or_order_is_400(store, query):
    assert call(api_library.get_library, store, query=query)[0] == 400


def filter_store():
    s = Store(":memory:")
    s.put("paper", make_paper("2401.20001", "Quantum Widgets"))
    abstract_paper = make_paper("2401.20002", "Plain Title")
    abstract_paper["abstract"] = "We study Photonic lattices in depth."
    s.put("paper", abstract_paper)
    author_paper = make_paper("2401.20003", "Another Title")
    author_paper["authors"] = ["Grace Hopper", "Alan Turing"]
    author_paper["abstract"] = "Nothing relevant."
    s.put("paper", author_paper)
    for pid in ("2401.20001", "2401.20002", "2401.20003"):
        write(s, pid, "save", T1)
    return s


@pytest.mark.parametrize(
    "q,expected",
    [
        ("quantum", ["2401.20001"]),
        ("QUANTUM WIDGETS", ["2401.20001"]),
        ("idget", ["2401.20001"]),
        ("photonic", ["2401.20002"]),
        ("LATTICES IN", ["2401.20002"]),
        ("hopper", ["2401.20003"]),
        ("turing", ["2401.20003"]),
        ("Alan T", ["2401.20003"]),
        ("nothing", ["2401.20003"]),
        ("zzz-no-match", []),
    ],
)
def test_filter_matches_title_abstract_and_author_case_insensitively(q, expected):
    s = filter_store()
    assert ids(s, q=q) == expected


def test_filter_matches_title_abstract_or_author_together_and_no_filter_lists_all():
    s = filter_store()
    assert sorted(ids(s)) == ["2401.20001", "2401.20002", "2401.20003"]
    assert sorted(ids(s, q="a")) == ["2401.20001", "2401.20002", "2401.20003"]
    assert sorted(ids(s, q="")) == ["2401.20001", "2401.20002", "2401.20003"]


def test_filter_never_shows_an_unsaved_paper_and_combines_with_sort():
    s = filter_store()
    write(s, "2401.20001", "unsave", T2)
    assert ids(s, q="quantum") == []
    write(s, "2401.20002", "save", T4)
    write(s, "2401.20003", "unsave", T3)
    assert ids(s, q="title", sort="saved_at", order="asc") == ["2401.20002"]


def test_unsave_writes_exactly_one_swipe_event_with_the_save_rec_version(store):
    write(store, "2401.10001", "save", T1, rec_version="rec-v3", feed_id="f9", rank=4)
    write(store, "2401.10001", "like", T2, rec_version="v1")
    before = len(events(store))
    status, body = unsave(store, "2401.10001")
    assert status == 200
    after = events(store)
    assert len(after) == before + 1
    last = after[-1]
    assert body == {"event": last}
    assert last["action"] == "unsave"
    assert last["feed_id"] == "library" and last["rank"] == 1
    assert last["rec_version"] == "rec-v3"
    assert last["user_id"] == "local" and last["paper_id"] == "2401.10001"
    assert set(last) == {"user_id", "paper_id", "action", "ts", "feed_id", "rank", "rec_version"}


def test_unsave_rec_version_comes_from_the_save_that_set_the_state(store):
    write(store, "2401.10001", "save", T1, rec_version="v1")
    write(store, "2401.10001", "unsave", T2, rec_version="v1")
    write(store, "2401.10001", "save", T3, rec_version="rec-v3")
    write(store, "2401.10001", "save", T4, rec_version="v1")
    unsave(store, "2401.10001")
    assert events(store)[-1]["rec_version"] == "rec-v3"


def test_unsave_uses_only_the_public_store_put_and_no_meta(store, monkeypatch):
    write(store, "2401.10001", "save", T1)
    calls = []
    for name in ("put", "set_meta", "get_meta"):
        original = getattr(store, name)

        def spy(*args, _name=name, _original=original, **kwargs):
            calls.append((_name, args[0] if _name == "put" else args[1]))
            return _original(*args, **kwargs)

        monkeypatch.setattr(store, name, spy)
    assert unsave(store, "2401.10001")[0] == 200
    assert calls == [("put", "swipe_event")]


def test_unsave_twice_second_is_404_and_writes_nothing(store):
    write(store, "2401.10001", "save", T1)
    assert unsave(store, "2401.10001")[0] == 200
    count = len(events(store))
    status, body = unsave(store, "2401.10001")
    assert status == 404 and "error" in body
    assert len(events(store)) == count


def test_unsave_of_a_paper_that_is_not_saved_is_404_and_writes_nothing(store):
    write(store, "2401.10001", "like", T1)
    assert unsave(store, "2401.10001")[0] == 404
    assert unsave(store, "2401.10002")[0] == 404
    assert [e["action"] for e in events(store)] == ["like"]


def test_unsave_of_an_unknown_paper_is_404_and_writes_nothing(store):
    assert unsave(store, "9999.99999") == (404, {"error": "unknown paper"})
    assert events(store) == []


@pytest.mark.parametrize("body", [None, [], "x", {}, {"paper_id": ""}, {"paper_id": 5}, {"paper_id": None}])
def test_bad_unsave_bodies_are_400(store, body):
    write(store, "2401.10001", "save", T1)
    assert call(api_library.post_unsave, store, body=body)[0] == 400
    assert ids(store) == ["2401.10001"]


def test_unsave_removes_only_that_paper(store):
    seed_three(store)
    unsave(store, "2401.10003")
    assert ids(store, order="asc") == ["2401.10002", "2401.10001"]


def serve(store):
    server = ApiV2.server(store, "127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, "http://127.0.0.1:{}".format(server.server_port)


def http(method, url, body=None, raw=None):
    data = raw if raw is not None else (None if body is None else json.dumps(body).encode("utf-8"))
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def test_http_round_trip_health_lists_api_library_and_save_then_unsave(store):
    server, base = serve(store)
    try:
        status, health = http("GET", base + "/api/v2/health")
        assert status == 200 and "api_library" in health["modules"]
        assert http("GET", base + "/api/v2/library") == (200, {"items": [], "count": 0})
        write(store, "2401.10002", "save", T1)
        status, body = http("GET", base + "/api/v2/library?sort=listed_at&order=asc&q=beta")
        assert status == 200 and [i["paper"]["id"] for i in body["items"]] == ["2401.10002"]
        assert http("POST", base + "/api/v2/library/unsave", {"paper_id": "2401.10002"})[0] == 200
        assert http("GET", base + "/api/v2/library") == (200, {"items": [], "count": 0})
        assert http("POST", base + "/api/v2/library/unsave", {"paper_id": "2401.10002"})[0] == 404
        assert http("POST", base + "/api/v2/library/unsave", raw=b"{nope")[0] == 400
        assert http("GET", base + "/api/v2/library?sort=bad")[0] == 400
    finally:
        server.shutdown()


def test_http_qa_faults_give_the_error_and_empty_states(store, monkeypatch):
    write(store, "2401.10001", "save", T1)
    server, base = serve(store)
    try:
        monkeypatch.setenv("LASSE_QA", "1")
        assert http("GET", base + "/api/v2/library?_fault=500") == (500, {"error": "injected"})
        assert http("GET", base + "/api/v2/library?_fault=empty") == (200, {"items": [], "count": 0})
        monkeypatch.delenv("LASSE_QA")
        assert http("GET", base + "/api/v2/library?_fault=500")[0] == 200
    finally:
        server.shutdown()


def test_api_feed_still_owns_event_writes():
    assert api_feed.USER_ID == api_library.USER_ID == "local"
