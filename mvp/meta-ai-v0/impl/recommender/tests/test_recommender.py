"""Tests for the v1 TF-IDF recommender.

Covers the must-pass criteria owned by Task Sheet B:
- MP-D1: precision@10 beats popularity baseline by >= 20% (offline eval,
  fixed seed) — also asserted via evaluation.evaluate().
- MP-D2: signal weighting honored (save > like > dwell; dislike demotes).
- MP-D3: cold-start works with zero user history.
- MP-D4: per-paper detail exposes abstract, key results, code link,
  license, and citation velocity.

Run: pytest tests/test_recommender.py
"""

from datetime import datetime, timedelta, timezone

import numpy as np
import pytest
from scipy.sparse import csr_matrix

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from impl.recommender.evaluation import evaluate
from impl.recommender.recommender import (
    SIGNAL_WEIGHTS,
    CosineRanker,
    Paper,
    PerTagSvmRanker,
    TfidfPaperVectorizer,
    UserProfile,
    cold_start_rank,
    get_paper_detail,
    precision_at_k,
)


def _paper(pid: str, title: str, abstract: str, **kw) -> Paper:
    return Paper(paper_id=pid, title=title, abstract=abstract, **kw)


# ---------------------------------------------------------------------------
# MP-D2: signal weighting
# ---------------------------------------------------------------------------
def test_signal_weight_values_match_spec():
    assert SIGNAL_WEIGHTS == {
        "save": 2.0,
        "like": 1.0,
        "dwell": 0.3,
        "skip": 0.0,
        "dislike": -1.0,
    }
    # Ordering: save > like > dwell > skip > dislike
    assert SIGNAL_WEIGHTS["save"] > SIGNAL_WEIGHTS["like"] > SIGNAL_WEIGHTS["dwell"]
    assert SIGNAL_WEIGHTS["dwell"] > SIGNAL_WEIGHTS["skip"] > SIGNAL_WEIGHTS["dislike"]


def test_profile_update_applies_signal_weights():
    # Distinct orthogonal vectors let us check the arithmetic exactly.
    dim = 3
    profile = UserProfile(dim=dim)
    v_save = np.array([1.0, 0.0, 0.0])
    v_like = np.array([0.0, 1.0, 0.0])
    v_dwell = np.array([0.0, 0.0, 1.0])
    profile.update(v_save, "save", paper_id="p1")
    profile.update(v_like, "like", paper_id="p2")
    profile.update(v_dwell, "dwell", paper_id="p3")
    vec = profile.vector
    assert vec is not None
    total = 2.0 + 1.0 + 0.3
    np.testing.assert_allclose(vec, np.array([2.0 / total, 1.0 / total, 0.3 / total]))


def test_rank_order_reflects_weighting_save_over_like_over_dwell():
    papers = [
        _paper("p-save", "save topic alpha", "alpha alpha alpha"),
        _paper("p-like", "like topic beta", "beta beta beta"),
        _paper("p-dwell", "dwell topic gamma", "gamma gamma gamma"),
        _paper("p-other", "unrelated zeta", "zeta zeta zeta"),
    ]
    vec = TfidfPaperVectorizer(max_features=100)
    X = vec.fit_transform(papers)
    idx = {p.paper_id: i for i, p in enumerate(papers)}

    profile = UserProfile(dim=X.shape[1])
    profile.update(X[idx["p-save"]], "save", paper_id="p-save")
    profile.update(X[idx["p-like"]], "like", paper_id="p-like")
    profile.update(X[idx["p-dwell"]], "dwell", paper_id="p-dwell")
    assert profile.vector is not None

    # A candidate identical to the saved paper must outrank an identical
    # copy of the merely-liked paper, which outranks the dwelled one.
    probes = [
        _paper("probe-save", "save topic alpha", "alpha alpha alpha"),
        _paper("probe-like", "like topic beta", "beta beta beta"),
        _paper("probe-dwell", "dwell topic gamma", "gamma gamma gamma"),
    ]
    X_probe = vec.transform(probes)
    scores = CosineRanker.score(profile.vector, X_probe)
    assert scores[0] > scores[1] > scores[2], f"scores={scores}"


def test_dislike_demotes_similar_papers():
    papers = [
        _paper("p-good", "transformer language model", "attention pretraining transformer"),
        _paper("p-bad", "graph molecule docking", "graph molecule ligand docking"),
    ]
    vec = TfidfPaperVectorizer(max_features=100)
    X = vec.fit_transform(papers)
    idx = {p.paper_id: i for i, p in enumerate(papers)}

    profile = UserProfile(dim=X.shape[1])
    profile.update(X[idx["p-bad"]], "dislike", paper_id="p-bad")
    assert profile.vector is not None

    probes = [
        _paper("probe-good", "transformer language model", "attention pretraining transformer"),
        _paper("probe-bad", "graph molecule docking", "graph molecule ligand docking"),
    ]
    X_probe = vec.transform(probes)
    scores = CosineRanker.score(profile.vector, X_probe)
    # Profile points away from the disliked paper: similar paper scores lower.
    assert scores[0] > scores[1], f"scores={scores}"


def test_skip_leaves_profile_unchanged():
    profile = UserProfile(dim=2)
    profile.update(np.array([1.0, 0.0]), "like", paper_id="p1")
    before = profile.vector.copy()
    profile.update(np.array([0.0, 1.0]), "skip", paper_id="p2")
    np.testing.assert_allclose(profile.vector, before)


def test_unknown_signal_raises():
    profile = UserProfile(dim=2)
    with pytest.raises(ValueError):
        profile.update(np.array([1.0, 0.0]), "super-like")


# ---------------------------------------------------------------------------
# MP-D3: cold start
# ---------------------------------------------------------------------------
def test_cold_start_with_empty_profile():
    now = datetime.now(timezone.utc)
    papers = [
        _paper("p1", "t1", "a1", published_at=now - timedelta(days=1),
               citation_velocity=10.0, star_velocity=5.0),
        _paper("p2", "t2", "a2", published_at=now - timedelta(days=2),
               citation_velocity=1.0, star_velocity=1.0),
        _paper("p3", "t3", "a3", published_at=now - timedelta(days=30),
               citation_velocity=999.0, star_velocity=999.0),  # stale: excluded
    ]
    ranked = cold_start_rank(papers, days=7)
    ids = [p.paper_id for p, _ in ranked]
    assert "p3" not in ids, "papers older than 7 days must be excluded"
    assert ids[0] == "p1", "higher velocity paper should rank first"
    assert len(ids) == 2


def test_cold_start_empty_corpus_returns_empty():
    assert cold_start_rank([]) == []


def test_ranker_requires_profile_and_points_to_cold_start():
    papers = [_paper("p1", "transformer language model", "attention pretraining")]
    vec = TfidfPaperVectorizer()
    X = vec.fit_transform(papers)
    with pytest.raises(ValueError, match="cold_start"):
        CosineRanker().rank(None, papers, X)


# ---------------------------------------------------------------------------
# MP-D4: detail exposes metrics
# ---------------------------------------------------------------------------
def test_get_paper_detail_exposes_required_fields():
    p = _paper(
        "p1", "Some title", "Some abstract",
        key_results="beats baseline by 3 points",
        code_url="https://github.com/example/repo",
        license="MIT",
        citation_velocity=4.2,
    )
    detail = get_paper_detail(p)
    for required in ("abstract", "key_results", "code_link", "license", "citation_velocity"):
        assert required in detail, f"missing {required}"
    assert detail["abstract"] == "Some abstract"
    assert detail["code_link"] == "https://github.com/example/repo"
    assert detail["license"] == "MIT"
    assert detail["citation_velocity"] == 4.2


# ---------------------------------------------------------------------------
# MP-D1: precision@10 beats baseline by >= 20%
# ---------------------------------------------------------------------------
def test_precision_at_k_basic():
    assert precision_at_k(["a", "b", "c"], ["a", "b"], k=2) == 1.0
    assert precision_at_k(["a", "x", "y"], ["a", "b"], k=2) == 0.5
    assert precision_at_k([], ["a"], k=10) == 0.0
    with pytest.raises(ValueError):
        precision_at_k(["a"], ["a"], k=0)


def test_mp_d1_precision_beats_baseline_by_20_percent():
    results = evaluate(seed=42)
    assert results["passes_MP-D1"], results
    assert results["precision@k_recommender"] > 0
    base = results["precision@k_baseline"]
    rec = results["precision@k_recommender"]
    if base > 0:
        assert rec >= 1.2 * base, f"rec={rec} baseline={base}"


def test_per_tag_svm_inactive_below_threshold():
    # Below 50 rated papers the SVM must stay inactive (spec 3.4) and
    # return zero scores so the hybrid ranker falls back to cosine.
    papers = [
        _paper(f"p{i}", f"title {i}", f"abstract words {i}", tags=["nlp"] if i % 2 == 0 else ["bio"])
        for i in range(10)
    ]
    vec = TfidfPaperVectorizer(max_features=50)
    X = vec.fit_transform(papers)
    feedback = {f"p{i}": 1.0 for i in range(6)}
    svm = PerTagSvmRanker().fit(X, papers, feedback)
    assert svm.trained_tags == []
    np.testing.assert_allclose(svm.score(X), np.zeros(X.shape[0]))
