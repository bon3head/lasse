"""A1 behavior tests 1–5 for impl.backend.store."""

from __future__ import annotations

import copy
import os
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(_REPO_ROOT / "audit" / "data" / "A1"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from fixtures import (  # noqa: E402
    feed,
    handoff_outcome,
    handoff_package,
    paper,
    repo,
    swipe_event,
    user_profile,
)
from impl.backend.store import (  # noqa: E402
    DuplicateOutcome,
    Store,
    UnknownPaper,
    ValidationError,
    canonical_json,
)
from impl.backend.store import flags  # noqa: E402


def _store() -> Store:
    return Store(":memory:")


def _seed_papers(store: Store, *ids: str) -> None:
    for i, pid in enumerate(ids):
        doc = paper()
        doc["id"] = pid
        body = {k: v for k, v in doc.items() if k not in ("ingest_sha256", "embedding_ref")}
        import hashlib

        doc["ingest_sha256"] = hashlib.sha256(canonical_json(body)).hexdigest()
        store.put("paper", doc)


def test_behavior_1_round_trip_every_kind():
    store = _store()
    _seed_papers(store, "2401.00001", "2401.00002", "2401.00003")
    p = paper()
    store.put("paper", p)
    assert store.raw("paper", p["id"]) == canonical_json(p)
    assert store.get("paper", p["id"]) == p

    r = repo()
    store.put("repo", r)
    assert store.raw("repo", r["id"]) == canonical_json(r)
    assert store.get("repo", r["id"]) == r

    profile = user_profile()
    store.put("user_profile", profile)
    assert store.raw("user_profile", profile["user_id"]) == canonical_json(profile)
    assert store.get("user_profile", profile["user_id"]) == profile

    store.put("swipe_event", swipe_event())
    sid = store.db.execute("SELECT id FROM swipe_events ORDER BY id DESC LIMIT 1").fetchone()[0]
    ev = swipe_event()
    assert store.raw("swipe_event", str(sid)) == canonical_json(ev)
    assert store.get("swipe_event", str(sid)) == ev

    fdoc = feed()
    store.put("feed", fdoc)
    assert store.raw("feed", fdoc["feed_id"]) == canonical_json(fdoc)
    assert store.get("feed", fdoc["feed_id"]) == fdoc

    pkg = handoff_package()
    store.put("handoff_package", pkg)
    assert store.raw("handoff_package", pkg["package_sha256"]) == canonical_json(pkg)
    assert store.get("handoff_package", pkg["package_sha256"]) == pkg

    outcome = handoff_outcome(pkg["package_sha256"])
    store.put("handoff_outcome", outcome)
    key = Store.outcome_key(outcome["package_sha256"], outcome["user_id"])
    assert store.raw("handoff_outcome", key) == canonical_json(outcome)
    assert store.get("handoff_outcome", key) == outcome


@pytest.mark.parametrize(
    "kind,builder,setup",
    [
        ("paper", paper, lambda s: None),
        ("repo", repo, lambda s: None),
        ("user_profile", user_profile, lambda s: _seed_papers(s, "2401.00001", "2401.00002", "2401.00003")),
        ("swipe_event", swipe_event, lambda s: _seed_papers(s, "2401.00001")),
        ("feed", feed, lambda s: _seed_papers(s, "2401.00001")),
        ("handoff_package", handoff_package, lambda s: _seed_papers(s, "2401.00001")),
        ("handoff_outcome", lambda: handoff_outcome("0" * 64), lambda s: None),
    ],
)
def test_behavior_2_missing_required_field_raises(kind, builder, setup):
    store = _store()
    setup(store)
    doc = builder()
    required = next(iter(doc.keys()))
    bad = copy.deepcopy(doc)
    del bad[required]
    before_swipes = store.swipe_event_count()
    with pytest.raises(ValidationError):
        store.put(kind, bad)
    assert store.swipe_event_count() == before_swipes
    if kind == "paper":
        assert store.get("paper", doc.get("id", "missing")) is None


def test_behavior_3_swipe_unknown_paper():
    store = _store()
    before = store.swipe_event_count()
    with pytest.raises(UnknownPaper):
        store.put("swipe_event", swipe_event("9999.99999"))
    assert store.swipe_event_count() == before


def test_behavior_4_duplicate_outcome_keeps_first():
    store = _store()
    _seed_papers(store, "2401.00001")
    pkg = handoff_package()
    store.put("handoff_package", pkg)
    first = handoff_outcome(pkg["package_sha256"])
    store.put("handoff_outcome", first)
    second = handoff_outcome(pkg["package_sha256"])
    second["status"] = "ran_ok"
    with pytest.raises(DuplicateOutcome):
        store.put("handoff_outcome", second)
    key = Store.outcome_key(first["package_sha256"], first["user_id"])
    assert store.get("handoff_outcome", key) == first


def test_behavior_5_flags(monkeypatch):
    monkeypatch.delenv("LASSE_FLAGS", raising=False)
    for name in flags.FLAG_NAMES:
        assert flags.enabled(name) is False
    monkeypatch.setenv("LASSE_FLAGS", "rec_v3")
    assert flags.enabled("rec_v3") is True
    assert flags.enabled("ingest_v2") is False
    with pytest.raises(ValueError):
        flags.enabled("not_a_flag")
