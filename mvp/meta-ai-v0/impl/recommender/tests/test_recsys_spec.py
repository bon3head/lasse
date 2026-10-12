"""Acceptance tests A1-A7 from audit/phase1/RECSYS_SPEC.md section 8.

Each test is deterministic over hand-built fixtures. Float tolerance is
1e-9 unless the spec states otherwise.

Kill matrix (spec section 9): RC3 alpha->0 dies on A1/A2, RC5 skip
early-return removed dies on A3, RC6 coefficient swap dies on A2.

Run: pytest impl/recommender/tests/test_recsys_spec.py
"""

from datetime import datetime, timedelta, timezone

import numpy as np
import pytest

from impl.recommender import recommender as rec
from impl.recommender.recommender import (
    SIGNAL_WEIGHTS,
    CosineRanker,
    HybridRanker,
    Paper,
    RankingMetrics,
    TfidfPaperVectorizer,
    UserProfile,
    popularity_baseline_rank,
    ranked_slate,
)

TOL = 1e-9
NOW = datetime(2026, 10, 12, 12, 0, tzinfo=timezone.utc)


class _StubSvm:
    """Injects fixed SVM decision values (spec A1: 'inject via a stub SVM')."""

    def __init__(self, values):
        self.values = np.asarray(values, dtype=float)

    def score(self, X):
        assert X.shape[0] == self.values.shape[0]
        return self.values


def _blend_fixture():
    """3 papers with mm(c) = (1, 0, 0.5) and mm(v) = (0, 1, 0.5)."""
    papers = [Paper(paper_id=f"p{i}", title=f"t{i}", abstract=f"a{i}") for i in (1, 2, 3)]
    profile_vector = np.array([1.0, 0.0])
    X = np.array([[1.0, 0.0], [0.0, 1.0], [0.5, np.sqrt(0.75)]])
    svm_values = np.array([0.0, 1.0, 0.5])
    return papers, profile_vector, X, svm_values


def _ids(ranked):
    return [p.paper_id for p, *_ in ranked]


# ---------------------------------------------------------------------------
# A1: alpha is load-bearing (kills RC3)
# ---------------------------------------------------------------------------
def test_a1_default_alpha_blend_values_and_order():
    papers, u, X, v = _blend_fixture()
    np.testing.assert_allclose(HybridRanker._minmax(CosineRanker.score(u, X)), [1.0, 0.0, 0.5], atol=TOL, rtol=0)

    ranked = HybridRanker(svm_ranker=_StubSvm(v)).rank(u, papers, X)
    b = {p.paper_id: s for p, s in ranked}

    np.testing.assert_allclose([b["p1"], b["p2"], b["p3"]], [0.7, 0.3, 0.5], atol=TOL, rtol=0)
    assert _ids(ranked) == ["p1", "p3", "p2"]


# ---------------------------------------------------------------------------
# A2: coefficient order (kills RC6)
# ---------------------------------------------------------------------------
def test_a2_coefficient_order_gap_is_two_alpha_minus_one():
    papers, u, X, v = _blend_fixture()
    b = {p.paper_id: s for p, s in HybridRanker(svm_ranker=_StubSvm(v)).rank(u, papers, X)}
    assert abs((b["p1"] - b["p2"]) - 0.4) <= TOL


def test_a2_alpha_one_is_cosine_order_and_alpha_zero_is_svm_order():
    papers, u, X, v = _blend_fixture()
    cosine_order = _ids(CosineRanker().rank(u, papers, X))
    svm_order = [papers[i].paper_id for i in np.argsort(-v, kind="stable")]
    assert cosine_order == ["p1", "p3", "p2"]
    assert svm_order == ["p2", "p3", "p1"]

    assert _ids(HybridRanker(alpha=1.0, svm_ranker=_StubSvm(v)).rank(u, papers, X)) == cosine_order
    assert _ids(HybridRanker(alpha=0.0, svm_ranker=_StubSvm(v)).rank(u, papers, X)) == svm_order


# ---------------------------------------------------------------------------
# A3: skip is an exact no-op (kills RC5)
# ---------------------------------------------------------------------------
def test_a3_skip_is_exact_noop_and_logged():
    x1 = np.array([1.0, 0.0, 0.0])
    x2 = np.array([0.0, 1.0, 0.0])
    x3 = np.array([0.6, 0.0, 0.8])
    profile = UserProfile(dim=3)
    profile.update(x1, "like", paper_id="p1")
    profile.update(x2, "dislike", paper_id="p2")

    u_before = profile.vector.copy()
    z_before = profile._abs_weight_total
    sum_before = profile._weighted_sum.copy()
    history_len_before = len(profile.history)
    cos_x3_u = float(x3 @ u_before) / (np.linalg.norm(x3) * np.linalg.norm(u_before))
    assert abs(cos_x3_u) < 1.0 - 1e-6, "x3 must not be parallel to u"

    profile.update(x3, "skip", paper_id="p3")

    assert np.array_equal(profile.vector, u_before)
    assert profile._abs_weight_total == z_before
    assert len(profile.history) == history_len_before + 1
    assert profile.history[-1] == ("p3", "skip", 0.0)
    assert np.array_equal(profile._weighted_sum, sum_before)


def test_a3_skip_only_profile_has_no_vector():
    profile = UserProfile(dim=3)
    profile.update(np.array([1.0, 0.0, 0.0]), "skip", paper_id="p1")
    profile.update(np.array([0.0, 1.0, 0.0]), "skip", paper_id="p2")
    assert profile.vector is None
    assert profile._abs_weight_total == 0.0
    assert len(profile.history) == 2


# ---------------------------------------------------------------------------
# A4: weight ratios (guards RC1/RC2)
# ---------------------------------------------------------------------------
def test_a4_weight_ratios_on_orthogonal_unit_vectors():
    signals = ("save", "like", "dwell", "skip", "dislike")
    eye = np.eye(5)
    profile = UserProfile(dim=5)
    for i, s in enumerate(signals):
        profile.update(eye[i], s, paper_id=f"e{i + 1}")
    assert [SIGNAL_WEIGHTS[s] for s in signals] == [2.0, 1.0, 0.3, 0.0, -1.0]
    np.testing.assert_allclose(profile.vector, np.array([2.0, 1.0, 0.3, 0.0, -1.0]) / 4.3, atol=1e-12, rtol=0)


# ---------------------------------------------------------------------------
# A5: exploration count and determinism
# ---------------------------------------------------------------------------
_A5_VOCAB = [f"w{i:03d}" for i in range(300)]


def _a5_fixture():
    rng = np.random.default_rng(5)
    papers = [
        Paper(
            paper_id=f"c{i:03d}",
            title=" ".join(rng.choice(_A5_VOCAB, size=4)),
            abstract=" ".join(rng.choice(_A5_VOCAB, size=30)),
        )
        for i in range(203)
    ]
    vectorizer = TfidfPaperVectorizer(max_features=2000).fit(papers)
    profile = UserProfile(dim=vectorizer.transform(papers[:1]).shape[1], vectorizer=vectorizer)
    for p, s in zip(papers[:3], ("save", "like", "dislike")):
        profile.record(p, s)
    return profile, papers[3:]


def test_a5_exploration_slots_count_positions_and_determinism():
    profile, candidates = _a5_fixture()
    assert len(candidates) == 200

    exploit_sets = set()
    explore_seen = set()
    for seed in range(100):
        slate = ranked_slate(profile, candidates, seed)
        again = ranked_slate(profile, candidates, seed)
        assert [(p.paper_id, s, k) for p, s, k in slate] == [(p.paper_id, s, k) for p, s, k in again]

        assert len(slate) == 10
        kinds = [k for _, _, k in slate]
        assert kinds.count("explore") == 2 and kinds.count("exploit") == 8
        assert [i + 1 for i, k in enumerate(kinds) if k == "explore"] == [4, 8]

        exploit = {p.paper_id for p, _, k in slate if k == "exploit"}
        explore = {p.paper_id for p, _, k in slate if k == "explore"}
        assert len(exploit) == 8 and len(explore) == 2
        assert exploit.isdisjoint(explore)
        assert min(s for _, s, k in slate if k == "exploit") >= max(s for _, s, k in slate if k == "explore")

        exploit_sets.add(frozenset(exploit))
        explore_seen |= explore

    assert len(exploit_sets) == 1, "exploit slots must not depend on the seed"
    assert len(explore_seen) >= 30


# ---------------------------------------------------------------------------
# A6: non-saturated ranking quality (replaces synthetic P@10)
# ---------------------------------------------------------------------------
A6_SEED = 2026
A6_TOPICS = 6
A6_TOPIC_WORDS = 10
A6_TOPIC_OVERLAP = 3
A6_PAPERS = 400
A6_USERS = 20
A6_LIKED_TOPICS = 2
A6_TRAIN = 120
A6_FLIP_RATE = 0.20
A6_SAVE_RATE = 0.25
A6_K = 8
A6_CATEGORIES = ["cs.CL", "cs.CV", "cs.LG", "cs.RO", "q-bio.BM", "stat.ML"]
A6_SHARED = [
    "model", "method", "results", "training", "data", "learning", "performance",
    "approach", "propose", "network", "task", "tasks", "experiments", "benchmark",
    "evaluation", "framework", "neural", "large", "baseline", "state", "art",
    "improve", "show", "novel", "efficient", "robust", "analysis", "dataset",
    "accuracy", "deep", "representation", "optimization", "scale", "study",
    "generalization", "inference", "architecture", "loss", "objective", "signal",
]


def _a6_topic_vocab():
    """Ring of topics; neighbours share A6_TOPIC_OVERLAP words."""
    stride = A6_TOPIC_WORDS - A6_TOPIC_OVERLAP
    pool = [f"term{i:03d}" for i in range(stride * A6_TOPICS)]
    return [
        [pool[(t * stride + j) % len(pool)] for j in range(A6_TOPIC_WORDS)]
        for t in range(A6_TOPICS)
    ]


def _a6_corpus(rng):
    vocab = _a6_topic_vocab()
    hotness = rng.lognormal(0.0, 0.5, size=A6_TOPICS)
    papers, primary = [], []
    for i in range(A6_PAPERS):
        t = int(rng.integers(A6_TOPICS))
        t2 = int((t + rng.integers(1, A6_TOPICS)) % A6_TOPICS)
        words = (
            list(rng.choice(vocab[t], size=16))
            + list(rng.choice(vocab[t2], size=8))
            + list(rng.choice(A6_SHARED, size=16))
        )
        rng.shuffle(words)
        papers.append(
            Paper(
                paper_id=f"a6-{i:04d}",
                title=" ".join(list(rng.choice(vocab[t], size=3)) + list(rng.choice(A6_SHARED, size=1))),
                abstract=" ".join(words),
                tags=[A6_CATEGORIES[t]],
                published_at=NOW - timedelta(days=float(rng.uniform(0.0, 30.0))),
                citation_velocity=float(hotness[t] * rng.lognormal(0.0, 0.75)),
                star_velocity=float(hotness[t] * rng.lognormal(0.0, 0.75)),
            )
        )
        primary.append(t)
    return papers, np.array(primary)


def _a6_user_split(rng, primary):
    """Labels with exactly 20% flipped, then a train/held-out split."""
    liked = rng.choice(A6_TOPICS, size=A6_LIKED_TOPICS, replace=False)
    labels = np.isin(primary, liked)
    flip = rng.choice(A6_PAPERS, size=int(round(A6_FLIP_RATE * A6_PAPERS)), replace=False)
    labels[flip] = ~labels[flip]
    order = rng.permutation(A6_PAPERS)
    return labels, order[:A6_TRAIN], order[A6_TRAIN:]


def test_a6_hybrid_beats_popularity_without_saturating():
    hand = RankingMetrics.ndcg_at_k(["a", "x", "b"], ["a", "b"], k=3)
    assert abs(hand - (1.0 + 1.0 / np.log2(4)) / (1.0 + 1.0 / np.log2(3))) <= TOL

    rng = np.random.default_rng(A6_SEED)
    papers, primary = _a6_corpus(rng)
    vectorizer = TfidfPaperVectorizer().fit(papers)
    dim = vectorizer.transform(papers[:1]).shape[1]

    hybrid_scores, pop_scores = [], []
    for user in range(A6_USERS):
        labels, train, held_out = _a6_user_split(rng, primary)
        profile = UserProfile(dim=dim, vectorizer=vectorizer)
        for i in train:
            signal = ("save" if rng.random() < A6_SAVE_RATE else "like") if labels[i] else "dislike"
            profile.record(papers[i], signal)

        candidates = [papers[i] for i in held_out]
        relevant = [papers[i].paper_id for i in held_out if labels[i]]

        slate = ranked_slate(profile, candidates, user, now=NOW)
        exploit_ids = [p.paper_id for p, _, kind in slate if kind == "exploit"]
        pop_ids = _ids(popularity_baseline_rank(candidates, top_n=A6_K))
        assert len(exploit_ids) == A6_K and len(pop_ids) == A6_K

        hybrid_scores.append(RankingMetrics.ndcg_at_k(exploit_ids, relevant, k=A6_K))
        pop_scores.append(RankingMetrics.ndcg_at_k(pop_ids, relevant, k=A6_K))

    hybrid = float(np.mean(hybrid_scores))
    popularity = float(np.mean(pop_scores))
    print(
        f"\nA6 NDCG@8 hybrid={hybrid:.4f} popularity={popularity:.4f} "
        f"delta={hybrid - popularity:.4f} users={A6_USERS} seed={A6_SEED}",
        flush=True,
    )

    assert hybrid >= popularity + 0.05, f"hybrid={hybrid:.4f} popularity={popularity:.4f}"
    assert hybrid < 0.98, f"saturation alarm: hybrid={hybrid:.4f}"


# ---------------------------------------------------------------------------
# A7: degenerate guards
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("alpha", [-0.01, 1.01])
def test_a7_alpha_out_of_range_raises(alpha):
    with pytest.raises(ValueError):
        HybridRanker(alpha=alpha)


def test_a7_all_equal_component_minmaxes_to_zero():
    out = HybridRanker._minmax(np.full(4, 0.37))
    assert np.array_equal(out, np.zeros(4))


@pytest.mark.parametrize("events", [(), ("skip", "skip")])
def test_a7_zero_weight_profile_routes_to_cold_start(monkeypatch, events):
    papers = [
        Paper(
            paper_id=f"cs{i}",
            title=f"title {i}",
            abstract=f"abstract {i}",
            published_at=NOW - timedelta(days=1),
            citation_velocity=float(i),
        )
        for i in range(12)
    ]
    vectorizer = TfidfPaperVectorizer().fit(papers)
    profile = UserProfile(dim=vectorizer.transform(papers[:1]).shape[1], vectorizer=vectorizer)
    for p, s in zip(papers, events):
        profile.record(p, s)
    assert profile.vector is None

    calls = []
    real_cold_start = rec.cold_start_rank

    def spy(*args, **kwargs):
        calls.append(1)
        return real_cold_start(*args, **kwargs)

    def forbidden(*args, **kwargs):
        raise AssertionError("HybridRanker must not run when Z == 0")

    monkeypatch.setattr(rec, "cold_start_rank", spy)
    monkeypatch.setattr(HybridRanker, "rank", forbidden)

    slate = ranked_slate(profile, papers, 0, now=NOW)
    assert calls == [1]
    exploit_ids = [p.paper_id for p, _, k in slate if k == "exploit"]
    assert exploit_ids == [f"cs{i}" for i in range(11, 3, -1)]
