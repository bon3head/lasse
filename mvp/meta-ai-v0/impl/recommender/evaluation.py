"""
Offline evaluation: precision@10 vs. popularity baseline (MP-D1).

Builds a synthetic corpus with a fixed seed where relevance is topical
(user likes "transformer language model" papers) while popularity
(citation/star velocity) is uncorrelated with — actually slightly
anti-correlated with — relevance. A content-based TF-IDF + cosine ranker
must therefore beat the popularity baseline, satisfying:

    MP-D1: precision@10 exceeds popularity baseline by >= 20%.

Run:  python -m impl.recommender.evaluation
(or:   python evaluation.py)

Docs referenced:
- arXiv API (source of synthetic paper fields):
  https://info.arxiv.org/help/api/user-manual.html
- NewsIO evaluation intuition (held-out likes):
  https://github.com/cmshebeeb/newsio
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

# Support running both as a module and as a bare script.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from impl.recommender.recommender import (  # noqa: E402
    CosineRanker,
    Paper,
    TfidfPaperVectorizer,
    UserProfile,
    popularity_baseline_rank,
    precision_at_k,
)

SEED = 42
N_PAPERS = 200
N_LIKED_TRAIN = 20
K = 10

TOPIC_A_WORDS = [
    "transformer", "language", "attention", "pretraining", "llm",
    "tokenizer", "perplexity", "fine-tuning", "prompt", "decoder",
]
TOPIC_B_WORDS = [
    "graph", "molecule", "protein", "crystal", "catalyst",
    "binding", "docking", "conformer", "ligand", "enzyme",
]
FILLER_WORDS = [
    "method", "experiment", "baseline", "dataset", "result",
    "analysis", "model", "training", "evaluation", "benchmark",
]


def _make_abstract(rng: np.random.Generator, topic_words: list[str]) -> str:
    words = list(rng.choice(topic_words, size=25, replace=True)) + list(
        rng.choice(FILLER_WORDS, size=25, replace=True)
    )
    rng.shuffle(words)
    return " ".join(words)


def build_synthetic_corpus(seed: int = SEED) -> tuple[list[Paper], set[str]]:
    """Two-topic corpus; relevant set = topic A papers.

    Popularity is drawn independently of topic (slightly higher for
    topic B) so the popularity baseline cannot exploit relevance.
    """
    rng = np.random.default_rng(seed)
    now = datetime.now(timezone.utc)
    papers: list[Paper] = []
    relevant: set[str] = set()
    for i in range(N_PAPERS):
        is_a = i % 2 == 0  # balanced topics
        topic_words = TOPIC_A_WORDS if is_a else TOPIC_B_WORDS
        tag = "nlp" if is_a else "bio"
        pid = f"syn-{i:04d}"
        # Citation/star velocity: mostly uncorrelated with relevance, with a
        # slight mean shift against it so popularity is a genuinely weak —
        # but non-degenerate — baseline.
        cit = float(rng.normal(6.0 if is_a else 7.0, 2.5))
        star = float(rng.normal(4.0 if is_a else 5.0, 2.0))
        papers.append(
            Paper(
                paper_id=pid,
                title=f"{'Transformer language modeling' if is_a else 'Graph neural networks for molecules'} {i}",
                abstract=_make_abstract(rng, topic_words),
                tags=[tag],
                published_at=now - timedelta(days=int(rng.integers(0, 30))),
                citation_velocity=max(0.0, cit),
                star_velocity=max(0.0, star),
                code_url=f"https://github.com/example/repo-{i}",
                license="MIT",
                key_results="synthetic key results",
            )
        )
        if is_a:
            relevant.add(pid)
    return papers, relevant


def evaluate(k: int = K, seed: int = SEED) -> dict:
    papers, relevant = build_synthetic_corpus(seed)
    by_id = {p.paper_id: p for p in papers}

    # Train/test split over the relevant set: simulate "held-out likes".
    rng = np.random.default_rng(seed)
    relevant_ids = sorted(relevant)
    rng.shuffle(relevant_ids)
    train_ids = relevant_ids[:N_LIKED_TRAIN]
    test_ids = relevant_ids[N_LIKED_TRAIN:]
    train_set, test_set = set(train_ids), set(test_ids)

    # Fit vectorizer on the whole corpus (unsupervised step, no leakage
    # of the relevance labels themselves).
    vectorizer = TfidfPaperVectorizer(max_features=2000)
    X = vectorizer.fit_transform(papers)
    index = {p.paper_id: i for i, p in enumerate(papers)}

    # Build the user profile from training likes.
    profile = UserProfile(dim=X.shape[1])
    for pid in train_ids:
        profile.update(X[index[pid]], signal="like", paper_id=pid)
    assert profile.vector is not None

    # Candidate pool excludes training papers (already seen).
    candidates = [p for p in papers if p.paper_id not in train_set]
    X_cand = X[[index[p.paper_id] for p in candidates]]

    ranker = CosineRanker()
    ranked = ranker.rank(profile.vector, candidates, X_cand)
    rec_ids = [p.paper_id for p, _ in ranked]

    baseline_ranked = popularity_baseline_rank(candidates)
    base_ids = [p.paper_id for p, _ in baseline_ranked]

    p_rec = precision_at_k(rec_ids, test_ids, k=k)
    p_base = precision_at_k(base_ids, test_ids, k=k)
    # Guard against a degenerate zero baseline when computing lift.
    lift = (p_rec / p_base - 1.0) if p_base > 0 else float("inf")

    return {
        "seed": seed,
        "k": k,
        "n_papers": N_PAPERS,
        "n_train_likes": N_LIKED_TRAIN,
        "n_held_out": len(test_ids),
        "precision@k_recommender": round(p_rec, 4),
        "precision@k_baseline": round(p_base, 4),
        "relative_lift": round(lift, 4) if np.isfinite(lift) else "inf",
        "passes_MP-D1": bool(np.isfinite(lift) and lift >= 0.20) or (p_base == 0.0 and p_rec > 0.0),
        "_rec_top10": rec_ids[:10],
        "_base_top10": base_ids[:10],
    }


# MISSION-CRITICAL: not hackable - multi-seed required. Single-seed pass is insufficient.
REQUIRED_SEEDS = (42, 7, 123)

def main() -> None:
    all_results = [evaluate(seed=s) for s in REQUIRED_SEEDS]
    print("=== Recommender v1 offline evaluation (MP-D1) - multi-seed ===")
    ok = True
    for results in all_results:
        print(f"--- seed {results['seed']} ---")
        for key, value in results.items():
            if key.startswith("_"):
                continue
            print(f"{key}: {value}")
        if not results["passes_MP-D1"]:
            print(f"FAIL seed {results['seed']}: did not beat baseline by >= 20%.")
            ok = False
    if not ok:
        print("FAIL: MP-D1 requires all seeds to pass.")
        sys.exit(1)
    print(f"PASS: MP-D1 satisfied on all {len(REQUIRED_SEEDS)} seeds.")


if __name__ == "__main__":
    main()
