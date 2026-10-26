"""C5 behavior tests: settings, ingest status, export and delete.

rec_v3 is off in every test. The exploration behavior test and toy are DEFERRED under RULINGS_10
(v1 makes no explore items, so they cannot fail); only the persistence half of exploration is tested.
"""

from __future__ import annotations

import ast
import importlib
import json
import os
import threading
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from impl.backend import api_feed, api_profile, api_settings
from impl.backend.api_v2 import ApiV2, _load_routes
from impl.backend.store import Store, canonical_json
from impl.backend.tests.test_api_feed import (
    ALL_SOURCES,
    NOW,
    SEEDS,
    TS,
    call,
    make_paper,
    put_profile,
    seeded_store,
)

AGENTS = ("cursor", "claude_code", "codex", "generic")
HF_SOURCES = {"arxiv": None, "hf": {"url": "https://huggingface.co/papers/x", "fetched_at": TS}, "openalex": None, "s2": None}
BOTH_SOURCES = {
    "arxiv": {"url": "https://arxiv.org/abs/x", "fetched_at": TS},
    "hf": {"url": "https://huggingface.co/papers/x", "fetched_at": TS},
    "openalex": None,
    "s2": None,
}
OTHER = "someone-else"


def hf_paper(pid, title, listed_at=TS):
    sources = dict(HF_SOURCES, hf={"url": "https://huggingface.co/papers/" + pid, "fetched_at": TS})
    return make_paper(pid, title, sources=sources, listed_at=listed_at)


def both_paper(pid, title, listed_at=TS):
    sources = {k: (dict(v, url=v["url"].replace("/x", "/" + pid)) if v else v) for k, v in BOTH_SOURCES.items()}
    return make_paper(pid, title, sources=sources, listed_at=listed_at)


def fixture_store(path=":memory:", listed_at=TS):
    """3 seeds plus 21 candidates: 4 with a repo, 2 plain, 7 hf-only, 2 arxiv+hf, 6 plain arxiv-only."""
    store = seeded_store(path, listed_at=listed_at)
    for n in range(20, 26):
        store.put("paper", hf_paper("2401.000{}".format(n), "HF paper {}".format(n), listed_at))
    for n in (26, 27):
        store.put("paper", both_paper("2401.000{}".format(n), "Both paper {}".format(n), listed_at))
    for n in range(30, 36):
        store.put("paper", make_paper("2401.000{}".format(n), "Plain paper {}".format(n), listed_at=listed_at))
    return store


CANDIDATES = 21
REPO_PAPERS = {"2401.00004", "2401.00005", "2401.00006", "2401.00007"}


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.delenv("LASSE_FLAGS", raising=False)
    monkeypatch.setenv("LASSE_HOME", str(tmp_path / "lasse_home"))
    monkeypatch.setattr(api_profile, "_utcnow", lambda: NOW)
    monkeypatch.setattr(api_settings, "_utcnow", lambda: NOW)


@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "lasse.sqlite3")


@pytest.fixture
def store(db_path):
    s = fixture_store(db_path)
    put_profile(s)
    return s


def settings_of(**changes):
    base = {"default_agent": "generic", "exploration_on": True, "feed_size": 8, "sources_on": list(ALL_SOURCES)}
    base.update(changes)
    return base


def put(store, body):
    return call(api_settings.put_settings, store, body=body)


def get(store):
    return call(api_settings.get_settings, store)


def fresh_settings(db_path):
    return Store(db_path).get("user_profile", "local")["settings"]


def feed_of(store):
    status, body = call(api_feed.get_feed, store)
    assert status == 200
    return body


def log_line(source, finished_at, **extra):
    line = {
        "run_id": "run-1", "source": source, "started_at": finished_at, "finished_at": finished_at,
        "requests": 3, "request_cap": 10, "min_interval_s": 1.0, "stopped_by_budget": False,
        "papers_new": 4, "papers_dup": 1, "assumptions": [],
    }
    line.update(extra)
    return line


def iso(moment):
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_log(lines, raw=None):
    home = Path(api_settings.lasse_home())
    assert home == Path(os.environ["LASSE_HOME"]), "refusing to write a fixture outside the temp LASSE_HOME"
    home.mkdir(parents=True, exist_ok=True)
    path = home / "ingest_runs.jsonl"
    path.write_bytes(raw if raw is not None else b"".join(json.dumps(l).encode() + b"\n" for l in lines))
    return path


def ingest(store=None):
    status, body = call(api_settings.get_ingest_status, store or Store(":memory:"))
    assert status == 200
    return body


# --- module wiring -----------------------------------------------------------------------------


def test_module_imports_directly_and_registers_after_api_detail_slot():
    module = importlib.reload(api_settings)
    loaded, routes = _load_routes()
    assert "api_settings" in loaded
    assert loaded.index("api_feed") < loaded.index("api_settings")
    pairs = {(m, r.pattern) for m, r, _h in routes}
    for method, path, _handler in module.ROUTES:
        assert (method, path) in pairs


def test_no_rec_v3_no_is_explore_and_no_private_store_access():
    source = Path(api_settings.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
            imported.update((node.module or "") + "." + a.name for a in node.names)
    assert not [name for name in imported if "rec_v3" in name]
    assert "rec_v3" not in source
    assert "is_explore" not in source
    attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert "db" not in attrs
    assert not [a for a in attrs if a.startswith("_") and not a.startswith("__")]


# --- settings: read, write, validate -------------------------------------------------------------


def test_settings_need_a_profile():
    empty = Store(":memory:")
    assert get(empty)[0] == 404
    assert put(empty, settings_of())[0] == 404


def test_get_returns_the_stored_settings(store):
    assert get(store) == (200, settings_of())


@pytest.mark.parametrize("agent", AGENTS)
def test_default_agent_round_trips_and_persists_across_a_fresh_store(store, db_path, agent):
    status, body = put(store, settings_of(default_agent=agent))
    assert (status, body["default_agent"]) == (200, agent)
    assert get(store)[1]["default_agent"] == agent
    assert fresh_settings(db_path)["default_agent"] == agent
    assert call(api_settings.get_settings, Store(db_path))[1]["default_agent"] == agent


def test_exploration_off_persists_and_is_stored_false(store, db_path):
    """RULINGS_10 item 3. Toy: the stored value is False and PASSES; stored True or a missing key FAILS."""
    assert put(store, settings_of(exploration_on=False))[0] == 200
    for reader in (store, Store(db_path)):
        stored = reader.get("user_profile", "local")["settings"]
        assert "exploration_on" in stored
        assert stored["exploration_on"] is False
    assert get(Store(db_path))[1]["exploration_on"] is False
    assert put(store, settings_of(exploration_on=True))[0] == 200
    assert fresh_settings(db_path)["exploration_on"] is True


@pytest.mark.skip(reason="DEFERRED under RULINGS_10: v1 makes no explore items, so 'exploration_on: false gives 0 explore' cannot fail")
def test_exploration_off_gives_zero_explore_items_in_the_next_feed():
    raise AssertionError("runs only in the unit that wires B2 in")


@pytest.mark.skip(reason="DEFERRED under RULINGS_10: exploration toy (PLAN_V2_TRACK:229) cannot fail on v1")
def test_toy_exploration_off_means_zero_explore_items():
    raise AssertionError("runs only in the unit that wires B2 in")


@pytest.mark.parametrize("size", [1, 5, 50])
def test_feed_size_persists_across_a_fresh_store(store, db_path, size):
    assert put(store, settings_of(feed_size=size))[0] == 200
    assert fresh_settings(db_path)["feed_size"] == size


@pytest.mark.parametrize(
    "sources", [["arxiv"], ["hf"], ["github"], ["arxiv", "openalex", "s2"], list(ALL_SOURCES), []]
)
def test_sources_on_persists_across_a_fresh_store(store, db_path, sources):
    assert put(store, settings_of(sources_on=sources))[0] == 200
    assert fresh_settings(db_path)["sources_on"] == sources


def test_whole_settings_object_persists_across_a_fresh_store(store, db_path):
    wanted = settings_of(default_agent="codex", exploration_on=False, feed_size=12, sources_on=["hf", "github"])
    assert put(store, wanted) == (200, wanted)
    assert fresh_settings(db_path) == wanted


def test_integral_float_feed_size_is_stored_as_an_integer(store, db_path):
    assert put(store, settings_of(feed_size=9.0))[0] == 200
    stored = fresh_settings(db_path)["feed_size"]
    assert stored == 9 and type(stored) is int


INVALID = {
    "partial_missing_sources": {"default_agent": "generic", "exploration_on": True, "feed_size": 8},
    "partial_only_agent": {"default_agent": "codex"},
    "empty_object": {},
    "extra_key": dict(settings_of(), theme="dark"),
    "bad_agent": settings_of(default_agent="vim"),
    "agent_not_string": settings_of(default_agent=3),
    "exploration_string": settings_of(exploration_on="false"),
    "exploration_int": settings_of(exploration_on=0),
    "size_zero": settings_of(feed_size=0),
    "size_51": settings_of(feed_size=51),
    "size_negative": settings_of(feed_size=-1),
    "size_fraction": settings_of(feed_size=8.5),
    "size_string": settings_of(feed_size="8"),
    "size_bool": settings_of(feed_size=True),
    "size_null": settings_of(feed_size=None),
    "sources_unknown": settings_of(sources_on=["arxiv", "twitter"]),
    "sources_duplicate": settings_of(sources_on=["arxiv", "arxiv"]),
    "sources_string": settings_of(sources_on="arxiv"),
    "sources_null": settings_of(sources_on=None),
    "list_body": [settings_of()],
    "null_body": None,
    "string_body": "settings",
}


@pytest.mark.parametrize("name", sorted(INVALID))
def test_invalid_put_is_400_and_writes_nothing(store, db_path, name):
    before = store.raw("user_profile", "local")
    status, body = put(store, INVALID[name])
    assert status == 400
    assert isinstance(body["error"], str) and body["error"]
    assert store.raw("user_profile", "local") == before
    assert Store(db_path).raw("user_profile", "local") == before


def test_put_keeps_onboarding_and_user_id(store):
    before = store.get("user_profile", "local")
    put(store, settings_of(default_agent="cursor", feed_size=3))
    after = store.get("user_profile", "local")
    assert after["onboarding"] == before["onboarding"]
    assert after["user_id"] == before["user_id"] == "local"
    assert len(store.list("user_profile")) == 1


def test_settings_survive_a_re_onboard(store, db_path):
    wanted = settings_of(default_agent="claude_code", exploration_on=False, feed_size=4, sources_on=["hf"])
    put(store, wanted)
    status, _body = call(
        api_profile.post_profile, store, body={"topics": ["cs.LG"], "seed_paper_ids": SEEDS}
    )
    assert status == 200
    assert fresh_settings(db_path) == wanted
    assert get(store) == (200, wanted)


# --- settings take effect on the next feed ---------------------------------------------------------


@pytest.mark.parametrize("size", [1, 3, 8, CANDIDATES])
def test_feed_size_gives_exactly_that_many_items_when_every_source_is_on(store, size):
    assert len(feed_of(store)["feed"]["items"]) == 8
    assert put(store, settings_of(feed_size=size))[0] == 200
    body = feed_of(store)
    assert len(body["feed"]["items"]) == size
    assert len(body["cards"]) == size
    assert [i["rank"] for i in body["feed"]["items"]] == list(range(1, size + 1))
    assert not set(SEEDS) & {i["paper_id"] for i in body["feed"]["items"]}
    assert store.get("feed", body["feed"]["feed_id"]) == body["feed"]


def test_feed_size_is_an_upper_bound_when_papers_run_out(store):
    put(store, settings_of(feed_size=50))
    assert len(feed_of(store)["feed"]["items"]) == CANDIDATES


def test_feed_size_is_an_upper_bound_when_a_source_is_off(store):
    put(store, settings_of(feed_size=6, sources_on=["arxiv"]))
    items = feed_of(store)["feed"]["items"]
    assert 0 < len(items) <= 6


def test_feed_size_change_is_visible_on_the_very_next_get_both_ways(store):
    put(store, settings_of(feed_size=2))
    assert len(feed_of(store)["feed"]["items"]) == 2
    put(store, settings_of(feed_size=10))
    assert len(feed_of(store)["feed"]["items"]) == 10


def test_sources_hf_gives_only_papers_with_an_hf_source(store):
    before = {c["paper"]["id"]: c["paper"] for c in feed_of(store)["cards"]}
    put(store, settings_of(feed_size=50))
    everything = {c["paper"]["id"]: c["paper"] for c in feed_of(store)["cards"]}
    assert any((p["sources"] or {}).get("hf") is None for p in everything.values()), "fixture must include non-hf papers"
    assert before

    assert put(store, settings_of(feed_size=50, sources_on=["hf"]))[0] == 200
    body = feed_of(store)
    papers = [c["paper"] for c in body["cards"]]
    assert papers
    assert all(p["sources"]["hf"] is not None for p in papers)
    expected = {pid for pid, p in everything.items() if p["sources"]["hf"] is not None}
    assert {p["id"] for p in papers} == expected
    assert len(expected) == 9
    assert [i["rank"] for i in body["feed"]["items"]] == list(range(1, len(papers) + 1))


def test_sources_github_gives_only_papers_with_repo_ids(store):
    put(store, settings_of(feed_size=50, sources_on=["github"]))
    ids = {c["paper"]["id"] for c in feed_of(store)["cards"]}
    assert ids == REPO_PAPERS


def test_sources_switch_back_restores_the_other_papers(store):
    put(store, settings_of(feed_size=50, sources_on=["hf"]))
    hf_only = len(feed_of(store)["feed"]["items"])
    put(store, settings_of(feed_size=50))
    assert len(feed_of(store)["feed"]["items"]) == CANDIDATES > hf_only


def test_default_agent_does_not_change_the_feed(store):
    first = feed_of(store)["feed"]
    put(store, settings_of(default_agent="codex"))
    assert feed_of(store)["feed"] == first


# --- ingest status -----------------------------------------------------------------------------


def test_stale_is_true_for_a_72h_old_run_and_false_for_a_1h_old_run():
    write_log([log_line("arxiv", iso(NOW - timedelta(hours=72)))])
    assert ingest()["stale"] is True
    write_log([log_line("arxiv", iso(NOW - timedelta(hours=1)))])
    assert ingest()["stale"] is False


@pytest.mark.parametrize("age,stale", [(timedelta(hours=47, minutes=59), False), (timedelta(hours=48), False), (timedelta(hours=48, seconds=1), True)])
def test_stale_boundary_at_48_hours(age, stale):
    write_log([log_line("hf", iso(NOW - age))])
    assert ingest()["stale"] is stale


def test_no_log_file_means_never_run_and_stale_and_creates_nothing():
    body = ingest()
    assert body == {"by_source": {s: None for s in ("arxiv", "hf", "openalex", "s2", "github")}, "stale": True}
    assert not Path(api_settings.lasse_home()).exists()


def test_empty_log_file_is_never_run():
    write_log([], raw=b"")
    body = ingest()
    assert set(body["by_source"].values()) == {None}
    assert body["stale"] is True


def test_by_source_has_the_five_sources_and_the_newest_finished_line_each():
    old = log_line("hf", iso(NOW - timedelta(hours=30)), run_id="old-hf")
    new = log_line("hf", iso(NOW - timedelta(hours=2)), run_id="new-hf")
    newest_first = [new, old]
    gh = log_line("github", iso(NOW - timedelta(hours=5)), run_id="gh")
    write_log(newest_first + [gh, log_line("arxiv", iso(NOW - timedelta(hours=60)), run_id="ax")])
    body = ingest()
    assert list(body["by_source"]) == ["arxiv", "hf", "openalex", "s2", "github"]
    assert body["by_source"]["hf"] == new
    assert body["by_source"]["github"] == gh
    assert body["by_source"]["arxiv"]["run_id"] == "ax"
    assert body["by_source"]["openalex"] is None and body["by_source"]["s2"] is None
    assert body["stale"] is False


def test_one_fresh_source_makes_the_status_fresh_even_if_others_are_old():
    write_log([log_line("arxiv", iso(NOW - timedelta(hours=100))), log_line("s2", iso(NOW - timedelta(hours=3)))])
    assert ingest()["stale"] is False


def test_a_line_with_an_error_field_still_counts_as_finished():
    line = log_line("arxiv", iso(NOW - timedelta(hours=1)), error="HTTP 503")
    write_log([line])
    body = ingest()
    assert body["by_source"]["arxiv"] == line
    assert body["stale"] is False


def test_invalid_lines_are_skipped_and_counted():
    good = log_line("hf", iso(NOW - timedelta(hours=1)))
    raw = b"\n".join(
        [
            b"not json at all",
            json.dumps(good).encode(),
            b"",
            b'["a", "list"]',
            b'"a string"',
            b"{bad",
            json.dumps(log_line("twitter", iso(NOW))).encode(),
            json.dumps({"source": "arxiv"}).encode(),
            json.dumps(log_line("arxiv", "yesterday-ish")).encode(),
            b"\xff\xfe",
            b"[" * 100000,
        ]
    )
    path = write_log([], raw=raw)
    runs, skipped = api_settings.read_run_log(path)
    assert [line for _t, line in runs] == [good]
    assert skipped == 9
    body = ingest()
    assert body["by_source"]["hf"] == good
    assert body["stale"] is False


def test_timestamp_forms_z_offset_and_naive_are_read_as_utc():
    stamp = (NOW - timedelta(hours=1)).replace(tzinfo=None)
    write_log(
        [
            log_line("arxiv", stamp.isoformat() + "Z"),
            log_line("hf", stamp.isoformat() + "+00:00"),
            log_line("s2", stamp.isoformat()),
            log_line("openalex", (NOW - timedelta(hours=1)).astimezone(timezone(timedelta(hours=5))).isoformat()),
        ]
    )
    body = ingest()
    assert all(body["by_source"][s] is not None for s in ("arxiv", "hf", "s2", "openalex"))
    assert body["stale"] is False


def test_status_reads_the_log_without_writing_it():
    path = write_log([log_line("arxiv", iso(NOW - timedelta(hours=1)))], raw=None)
    before = (path.read_bytes(), path.stat().st_mtime_ns)
    ingest()
    ingest()
    assert (path.read_bytes(), path.stat().st_mtime_ns) == before
    assert sorted(p.name for p in path.parent.iterdir()) == ["ingest_runs.jsonl"]


def test_unreadable_log_is_a_500_not_a_crash(monkeypatch):
    home = Path(api_settings.lasse_home())
    (home / "ingest_runs.jsonl").mkdir(parents=True)
    status, body = call(api_settings.get_ingest_status, Store(":memory:"))
    assert status == 500 and "error" in body


def test_lasse_home_follows_the_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("LASSE_HOME", str(tmp_path / "elsewhere"))
    assert api_settings.lasse_home() == tmp_path / "elsewhere"
    monkeypatch.delenv("LASSE_HOME")
    assert api_settings.lasse_home() == Path.home() / ".lasse"


# --- export --------------------------------------------------------------------------------------


def swipe(paper_id, action, rank=1, user="local", feed_id="cold-x"):
    return {"user_id": user, "paper_id": paper_id, "action": action, "ts": TS, "feed_id": feed_id, "rank": rank, "rec_version": "v1"}


def outcome(user="local", package="a" * 64, status="ran_ok"):
    return {"package_sha256": package, "user_id": user, "target_agent": "codex", "status": status, "eval_match": "met", "ts": TS}


def other_feed(store):
    body = {"user_id": OTHER, "rec_version": "v1", "seed": 0, "items": [{"paper_id": "2401.00008", "rank": 1, "score": 0.5, "is_explore": False}]}
    feed = {"feed_id": "cold-other-1", **body}
    store.put("feed", feed)
    return feed


@pytest.fixture
def busy(store):
    """local: a profile, swipes (one duplicate), two feeds, an outcome. Another user has rows of every kind."""
    feed_a = feed_of(store)["feed"]
    put(store, settings_of(feed_size=3))
    feed_b = feed_of(store)["feed"]
    for pid, action in (("2401.00008", "like"), ("2401.00009", "save"), ("2401.00008", "like")):
        store.put("swipe_event", swipe(pid, action, feed_id=feed_a["feed_id"]))
    store.put("handoff_outcome", outcome())
    other_profile = {"user_id": OTHER, "onboarding": {"topics": [], "seed_paper_ids": SEEDS}, "settings": settings_of()}
    store.put("user_profile", other_profile)
    store.put("swipe_event", swipe("2401.00004", "skip", user=OTHER))
    other_feed(store)
    store.put("handoff_outcome", outcome(user=OTHER, package="b" * 64))
    return store, feed_a, feed_b


def export(store):
    status, payload = call(api_settings.post_export, store, body={})
    assert status == 200
    assert isinstance(payload, bytes)
    return payload


def test_export_is_canonical_json_of_the_four_collections_for_local(busy):
    store, feed_a, feed_b = busy
    payload = export(store)
    parsed = json.loads(payload.decode("utf-8"))
    assert list(parsed) == ["feeds", "handoff_outcomes", "profile", "swipe_events"]
    assert parsed["profile"] == store.get("user_profile", "local")
    assert parsed["swipe_events"] == store.list("swipe_event", user_id="local")
    assert parsed["feeds"] == store.list("feed", user_id="local") == [feed_a, feed_b]
    assert parsed["handoff_outcomes"] == [outcome()]
    assert payload == canonical_json(parsed)
    assert payload == json.dumps(parsed, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def test_export_holds_only_the_local_users_rows(busy):
    store, *_ = busy
    parsed = json.loads(export(store))
    assert parsed["profile"]["user_id"] == "local"
    for kind in ("swipe_events", "feeds", "handoff_outcomes"):
        assert parsed[kind]
        assert {row["user_id"] for row in parsed[kind]} == {"local"}
    assert OTHER.encode() not in export(store)


def test_export_keeps_insert_order_and_does_not_dedupe_events(busy):
    store, *_ = busy
    events = json.loads(export(store))["swipe_events"]
    assert [(e["paper_id"], e["action"]) for e in events] == [
        ("2401.00008", "like"), ("2401.00009", "save"), ("2401.00008", "like"),
    ]


def test_export_round_trips_through_store_values(busy, db_path):
    store, *_ = busy
    payload = export(Store(db_path))
    parsed = json.loads(payload)
    again = {
        "profile": store.get("user_profile", "local"),
        "swipe_events": store.list("swipe_event", user_id="local"),
        "feeds": store.list("feed", user_id="local"),
        "handoff_outcomes": store.list("handoff_outcome", user_id="local"),
    }
    assert parsed == again
    assert canonical_json(parsed) == payload


def test_export_with_a_handoff_outcome_fixture_validates_against_the_schema(busy):
    store, *_ = busy
    outcomes = json.loads(export(store))["handoff_outcomes"]
    assert outcomes == [outcome()]
    store.put("handoff_outcome", outcome(package="c" * 64, status="abandoned"))
    assert [o["status"] for o in json.loads(export(store))["handoff_outcomes"]] == ["ran_ok", "abandoned"]


def test_export_with_no_profile_is_null_and_empty_lists():
    parsed = json.loads(export(Store(":memory:")))
    assert parsed == {"feeds": [], "handoff_outcomes": [], "profile": None, "swipe_events": []}


def test_export_writes_nothing(busy):
    store, *_ = busy
    before = (store.swipe_event_count(), len(store.list("feed")), store.raw("user_profile", "local"))
    export(store)
    export(store)
    assert (store.swipe_event_count(), len(store.list("feed")), store.raw("user_profile", "local")) == before


# --- delete --------------------------------------------------------------------------------------


def delete(store, body):
    return call(api_settings.post_delete, store, body=body)


def snapshot(store):
    return {
        "profiles": store.list("user_profile"),
        "events": store.list("swipe_event"),
        "feeds": store.list("feed"),
        "outcomes": store.list("handoff_outcome"),
        "papers": store.list("paper"),
        "repos": store.list("repo"),
    }


BAD_CONFIRMS = [
    {}, {"confirm": "delete"}, {"confirm": "Delete"}, {"confirm": "DELETE "}, {"confirm": " DELETE"},
    {"confirm": ""}, {"confirm": None}, {"confirm": True}, {"confirm": 1}, {"confirm": ["DELETE"]},
    {"confirm": "yes"}, {"confirmed": "DELETE"}, "DELETE", ["DELETE"], None,
]


@pytest.mark.parametrize("body", BAD_CONFIRMS, ids=[repr(b) for b in BAD_CONFIRMS])
def test_any_other_confirm_is_400_and_deletes_nothing(busy, monkeypatch, body):
    store, *_ = busy
    calls = []
    monkeypatch.setattr(Store, "delete_user", lambda self, user_id: calls.append(user_id))
    before = snapshot(store)
    status, payload = delete(store, body)
    assert status == 400 and "error" in payload
    assert calls == []
    assert snapshot(store) == before


def test_delete_calls_delete_user_for_local_and_nothing_else(busy, monkeypatch):
    store, *_ = busy
    calls = []
    real = Store.delete_user
    monkeypatch.setattr(Store, "delete_user", lambda self, user_id: (calls.append(user_id), real(self, user_id))[1])
    assert delete(store, {"confirm": "DELETE"}) == (200, {"deleted": True, "user_id": "local"})
    assert calls == ["local"]


def test_delete_removes_the_local_users_rows_and_keeps_papers_repos_and_other_users(busy, db_path):
    store, *_ = busy
    before = snapshot(store)
    assert before["profiles"] and before["events"] and before["feeds"] and before["outcomes"]
    assert delete(store, {"confirm": "DELETE"})[0] == 200
    for reader in (store, Store(db_path)):
        assert reader.get("user_profile", "local") is None
        assert reader.list("swipe_event", user_id="local") == []
        assert reader.list("feed", user_id="local") == []
        assert reader.list("handoff_outcome", user_id="local") == []
        after = snapshot(reader)
        assert after["papers"] == before["papers"] and len(after["papers"]) == 3 + CANDIDATES
        assert after["repos"] == before["repos"] and len(after["repos"]) == 4
        assert [p["user_id"] for p in after["profiles"]] == [OTHER]
        assert [e["user_id"] for e in after["events"]] == [OTHER]
        assert [f["user_id"] for f in after["feeds"]] == [OTHER]
        assert [o["user_id"] for o in after["outcomes"]] == [OTHER]


def test_after_delete_settings_are_404_export_is_empty_and_delete_is_repeatable(busy):
    store, *_ = busy
    assert delete(store, {"confirm": "DELETE"})[0] == 200
    assert get(store)[0] == 404
    assert put(store, settings_of())[0] == 404
    assert call(api_feed.get_feed, store)[0] == 404
    parsed = json.loads(export(store))
    assert parsed == {"feeds": [], "handoff_outcomes": [], "profile": None, "swipe_events": []}
    assert delete(store, {"confirm": "DELETE"})[0] == 200


def test_delete_leaves_the_c2_meta_rows_event_id_and_undone(store):
    """RULINGS_10 item 5: delete_user does not remove meta rows and Store has no public meta delete.

    Carry-forward, not fixed here: because v1 feed_ids are deterministic, a re-onboarded user can
    match a stale ``undone:`` marker.
    """
    feed = feed_of(store)["feed"]
    top = feed["items"][0]
    status, _ = call(
        api_feed.post_event, store,
        body={"event_id": "ev-1", "paper_id": top["paper_id"], "action": "like", "feed_id": feed["feed_id"], "rank": top["rank"]},
    )
    assert status == 200
    assert call(api_feed.post_undo, store, body={"feed_id": feed["feed_id"]})[0] == 200
    event_key = "event_id:ev-1"
    undone_key = "undone:{}:0".format(feed["feed_id"])
    assert store.get_meta(top["paper_id"], event_key) is not None
    assert store.get_meta(top["paper_id"], undone_key) is not None

    assert delete(store, {"confirm": "DELETE"})[0] == 200
    assert store.list("swipe_event", user_id="local") == []
    assert json.loads(store.get_meta(top["paper_id"], event_key)) == {"feed_id": feed["feed_id"], "rank": top["rank"]}
    assert store.get_meta(top["paper_id"], undone_key) is not None


# --- over HTTP through api_v2 ----------------------------------------------------------------------


@pytest.fixture
def server(store):
    srv = ApiV2.server(store, "127.0.0.1", 0)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield "http://127.0.0.1:{}".format(srv.server_port)
    srv.shutdown()
    srv.server_close()


def http(base, method, path, body=None, raw=None):
    data = raw if raw is not None else (None if body is None else json.dumps(body).encode())
    request = urllib.request.Request(base + path, data=data, method=method)
    if data is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request) as resp:
            return resp.status, resp.headers.get("Content-Type"), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, err.headers.get("Content-Type"), err.read()


def test_http_health_lists_api_settings(server):
    status, _ctype, raw = http(server, "GET", "/api/v2/health")
    assert status == 200
    modules = json.loads(raw)["modules"]
    assert "api_settings" in modules and modules.index("api_feed") < modules.index("api_settings")


def test_http_settings_round_trip_and_next_feed(server, store, db_path):
    status, _c, raw = http(server, "GET", "/api/v2/settings")
    assert (status, json.loads(raw)) == (200, settings_of())
    wanted = settings_of(default_agent="cursor", exploration_on=False, feed_size=5, sources_on=["arxiv", "hf", "github"])
    status, _c, raw = http(server, "PUT", "/api/v2/settings", wanted)
    assert (status, json.loads(raw)) == (200, wanted)
    assert fresh_settings(db_path) == wanted
    status, _c, raw = http(server, "GET", "/api/v2/feed")
    assert status == 200 and len(json.loads(raw)["feed"]["items"]) == 5


def test_http_invalid_put_and_invalid_json_are_400(server, db_path):
    before = fresh_settings(db_path)
    assert http(server, "PUT", "/api/v2/settings", {"feed_size": 3})[0] == 400
    assert http(server, "PUT", "/api/v2/settings", settings_of(feed_size=99))[0] == 400
    assert http(server, "PUT", "/api/v2/settings", raw=b"{not json")[0] == 400
    assert fresh_settings(db_path) == before


def test_http_export_returns_the_canonical_bytes(server, busy):
    store, *_ = busy
    status, ctype, raw = http(server, "POST", "/api/v2/export", {})
    assert status == 200 and ctype == "application/json"
    assert raw == export(store)
    assert raw == canonical_json(json.loads(raw))


def test_http_ingest_status_reads_the_temp_lasse_home(server):
    write_log([log_line("hf", iso(NOW - timedelta(hours=1)))])
    status, _c, raw = http(server, "GET", "/api/v2/ingest/status")
    body = json.loads(raw)
    assert status == 200 and body["by_source"]["hf"]["source"] == "hf" and body["stale"] is False


def test_http_delete_needs_the_exact_confirm(server, busy, db_path):
    store, *_ = busy
    assert http(server, "POST", "/api/v2/delete", {"confirm": "delete"})[0] == 400
    assert http(server, "POST", "/api/v2/delete", {})[0] == 400
    assert http(server, "POST", "/api/v2/delete")[0] == 400
    assert Store(db_path).get("user_profile", "local") is not None
    status, _c, raw = http(server, "POST", "/api/v2/delete", {"confirm": "DELETE"})
    assert (status, json.loads(raw)) == (200, {"deleted": True, "user_id": "local"})
    assert Store(db_path).get("user_profile", "local") is None
    assert len(Store(db_path).list("paper")) == 3 + CANDIDATES
    assert http(server, "GET", "/api/v2/settings")[0] == 404


def test_http_qa_fault_hooks_reach_the_settings_routes(server, monkeypatch):
    monkeypatch.setenv("LASSE_QA", "1")
    assert http(server, "GET", "/api/v2/settings?_fault=500")[0] == 500
    assert http(server, "GET", "/api/v2/ingest/status?_fault=500")[0] == 500
    assert http(server, "GET", "/api/v2/settings?_fault=empty")[0] == 404
