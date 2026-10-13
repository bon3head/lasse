"""Recommender v2 (PLAN v1.21 U7) behind a flag: behavior against v1 on the same swipe log."""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from impl.backend.pipeline import Card, Feed, PaperStore  # noqa: E402
from impl.recommender.recommender import (  # noqa: E402
    DEFAULT_RECOMMENDER,
    ContrastiveRanker,
    Paper,
    TfidfPaperVectorizer,
    UserProfile,
    ranked_slate,
    ranked_slate_v2,
)

NOW = datetime(2026, 10, 13, tzinfo=timezone.utc)

LIKED = [
    ("l1", "reinforcement learning verifier rewards math reasoning language models"),
    ("l2", "process reward verifier step reasoning language models"),
]
DISLIKED = [
    (f"d{i}", f"language models chat benchmark survey alignment instruction topic{i}") for i in range(6)
]
CANDIDATES = [
    ("want", "verifier rewards reinforcement learning reasoning language models chat"),
    ("near_dislikes", "language models chat benchmark survey alignment instruction"),
] + [(f"filler{i}", f"protein folding crystal lattice sample{i}") for i in range(10)]


def paper(pid: str, text: str) -> Paper:
    return Paper(paper_id=pid, title=pid, abstract=text, tags=["cs.LG"], published_at=NOW)


def profile_from(events, corpus) -> UserProfile:
    vectorizer = TfidfPaperVectorizer().fit(corpus)
    profile = UserProfile(vectorizer.transform(corpus[:1]).shape[1], vectorizer=vectorizer)
    by_id = {p.paper_id: p for p in corpus}
    for pid, signal in events:
        profile.record(by_id[pid], signal)
    return profile


@pytest.fixture
def world():
    rated = [paper(*x) for x in LIKED + DISLIKED]
    candidates = [paper(*x) for x in CANDIDATES]
    events = [(pid, "like") for pid, _ in LIKED] + [(pid, "dislike") for pid, _ in DISLIKED]
    return profile_from(events, rated + candidates), candidates


def rank_of(slate, pid: str) -> int:
    return [p.paper_id for p, _, _ in slate].index(pid)


def test_v2_keeps_a_liked_topic_on_top_when_dislikes_outnumber_likes(world):
    profile, candidates = world
    v1 = ranked_slate(profile, candidates, seed=0, now=NOW)
    v2 = ranked_slate_v2(profile, candidates, seed=0, now=NOW)
    assert rank_of(v2, "want") == 0
    assert rank_of(v1, "want") > 0


def test_v2_still_ranks_a_paper_like_the_dislikes_below_unrelated_ones(world):
    profile, candidates = world
    exploit = [p.paper_id for p, _, slot in ranked_slate_v2(profile, candidates, seed=0, now=NOW) if slot == "exploit"]
    assert "near_dislikes" not in exploit


def test_v2_beta_zero_ignores_dislikes_and_larger_beta_pushes_them_down(world):
    profile, candidates = world
    matrix = profile.vectorizer.transform(candidates)
    near = [p.paper_id for p in candidates].index("near_dislikes")
    assert ContrastiveRanker(beta=0.0).score(profile, matrix)[near] > ContrastiveRanker(beta=1.0).score(profile, matrix)[near]
    with pytest.raises(ValueError):
        ContrastiveRanker(beta=-0.1)


def test_v2_cold_start_is_v1_cold_start():
    candidates = [paper(*x) for x in CANDIDATES]
    profile = profile_from([], candidates)
    assert [p.paper_id for p, _, _ in ranked_slate_v2(profile, candidates, seed=3, now=NOW)] == \
        [p.paper_id for p, _, _ in ranked_slate(profile, candidates, seed=3, now=NOW)]


def feed_store(tmp_path) -> PaperStore:
    store = PaperStore(str(tmp_path / "feed.sqlite3"))
    store.upsert([Card(pid, pid, text, [], NOW.isoformat(), ["cs.LG"], "hf") for pid, text in LIKED + DISLIKED + CANDIDATES])
    for pid, _ in LIKED:
        store.add_event("u", pid, "like")
    for pid, _ in DISLIKED:
        store.add_event("u", pid, "dislike")
    return store


def test_feed_defaults_to_v1_and_the_flag_switches_to_v2(tmp_path):
    store = feed_store(tmp_path)
    ids = lambda feed: [c["arxiv_id"] for c in feed.slate("u", seed=0)]  # noqa: E731
    assert DEFAULT_RECOMMENDER == "v1"
    default = ids(Feed(store, now=lambda: NOW))
    assert default == ids(Feed(store, now=lambda: NOW, recommender="v1"))
    v2 = ids(Feed(store, now=lambda: NOW, recommender="v2"))
    assert v2[0] == "want" and default[0] != "want"
    with pytest.raises(ValueError):
        Feed(store, recommender="v3")
