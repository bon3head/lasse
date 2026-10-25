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


def slate_for(liked, disliked, candidates, seed=0):
    papers = [paper(*x) for x in liked + disliked + candidates]
    events = [(pid, "like") for pid, _ in liked] + [(pid, "dislike") for pid, _ in disliked]
    cands = [paper(*x) for x in candidates]
    return ranked_slate_v2(profile_from(events, papers), cands, seed=seed, now=NOW)


def exploit_ids(slate):
    return [p.paper_id for p, _, slot in slate if slot == "exploit"]


def test_generic_vocabulary_does_not_pull_in_papers_that_only_share_it():
    """P3: a like on a generic LLM paper must not make every LLM paper outrank the one on its real subject."""
    liked = [("l", "large language models retrieval augmented ranking passages")]
    candidates = (
        [("specific", "retrieval augmented ranking passages dense index")]
        + [(f"generic{i}", f"large language models training scaling topic{i}") for i in range(8)]
        + [(f"filler{i}", f"protein folding crystal lattice sample{i}") for i in range(8)]
    )
    assert exploit_ids(slate_for(liked, [], candidates))[0] == "specific"


def test_a_cluster_disliked_three_times_is_not_served_again_among_many_other_dislikes():
    """P5: three dislikes of one topic must survive being averaged with every other dislike."""
    liked = [("l", "image representation learning contrastive vision features")]
    disliked = [(f"a{i}", f"audio video generation synthesis stereo clip{i}") for i in range(3)] + [
        (f"o{i}", f"coding agents benchmark harness game{i} repair porting") for i in range(9)]
    candidates = [(f"audio{i}", f"audio video generation synthesis stereo fresh{i} image") for i in range(4)] + [
        (f"vision{i}", f"vision features contrastive learning transformer variant{i}") for i in range(10)]
    assert not {f"audio{i}" for i in range(4)} & set(exploit_ids(slate_for(liked, disliked, candidates)))


def test_one_like_does_not_fill_the_deck_with_one_neighbourhood():
    """P5: both neighbourhoods match the single like equally well; a deck of 8 must sample both."""
    liked = [("l", "audio video generation spatial correspondence matching")]
    candidates = [(f"av{i}", f"audio video generation clip{i} alpha{i}") for i in range(8)] + [
        (f"sp{i}", f"spatial correspondence matching beta{i} gamma{i}") for i in range(8)] + [
        (f"filler{i}", f"protein folding crystal lattice sample{i}") for i in range(8)]
    ids = exploit_ids(slate_for(liked, [], candidates))
    assert sum(i.startswith("av") for i in ids) in range(3, 6)
    assert sum(i.startswith("sp") for i in ids) in range(3, 6)


def test_explore_slots_come_from_near_the_top_not_the_whole_pool():
    liked = [("l", "reinforcement learning verifier rewards math reasoning")]
    candidates = [(f"c{i:03d}", f"reinforcement learning verifier topic{i} " + "pad " * 0 + f"word{i % 7}") for i in range(120)]
    for seed in range(12):
        slate = slate_for(liked, [], candidates, seed=seed)
        order = [p.paper_id for p, _ in sorted(((p, s) for p, s, _ in slate), key=lambda t: -t[1])]
        explore = [p.paper_id for p, _, slot in slate if slot == "explore"]
        assert len(explore) == 2
        assert all(order.index(e) < 8 + 40 for e in explore)
