"""
Recommender v1: TF-IDF with cosine similarity and per-tag linear SVM.

Clean-room implementation. No code copied from GPL repositories.
The design follows public *descriptions* of two baselines named in the
spec (arXiv Sanity family: linear SVM over TF-IDF of abstracts; NewsIO:
TF-IDF + cosine with a profile vector updated on like/dislike feedback).
Any scikit-learn usage follows scikit-learn's own documentation patterns
(MIT-adjacent BSD-3-Clause), not third-party repos.

Official docs referenced in comments:
- arXiv API: https://info.arxiv.org/help/api/user-manual.html
- GitHub REST search: https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10
- Semantic Scholar Academic Graph API: https://api.semanticscholar.org/api-docs/
- NewsIO pattern (TF-IDF + cosine + profile update):
  https://github.com/cmshebeeb/newsio
"""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Sequence, Tuple

import numpy as np
from scipy.sparse import csr_matrix, vstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import normalize
from sklearn.svm import LinearSVC


# ---------------------------------------------------------------------------
# Signal weights (spec section 3.2)
# ---------------------------------------------------------------------------
# Only positive interactions are observed directly; negative preference must
# be inferred from explicit dislike actions rather than from absence
# (spec 3.2). Skip is explicitly 0.0: absence is not dislike.
_SIGNAL_WEIGHTS_MUTABLE: Dict[str, float] = {
    "save": 2.0,      # strong positive; user intends reuse
    "like": 1.0,      # positive topical interest (swipe right)
    "dwell": 0.3,     # weak positive; dwell > 8s without action
    "skip": 0.0,      # ambiguous; no update
    "dislike": -1.0,  # negative topical interest (swipe left)
}
# MISSION-CRITICAL: not hackable - immutable view. Runtime mutation raises TypeError.
SIGNAL_WEIGHTS = MappingProxyType(_SIGNAL_WEIGHTS_MUTABLE)

_VALID_SIGNALS = frozenset(_SIGNAL_WEIGHTS_MUTABLE)


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------
@dataclass
class Paper:
    """Minimal paper record used by the recommender.

    The poller (Task Sheet A) ingests arXiv records — title, authors,
    summary/abstract, timestamps, arXiv ID — via the arXiv API
    (https://info.arxiv.org/help/api/user-manual.html) and enriches them
    with citation counts via Semantic Scholar
    (https://api.semanticscholar.org/api-docs/) and stars/license via
    GitHub (https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10).
    Only the fields the ranker needs are modelled here.
    """

    paper_id: str
    title: str
    abstract: str
    tags: List[str] = field(default_factory=list)
    published_at: datetime | None = None
    # Enrichment signals (Semantic Scholar / GitHub), used by cold start
    # and the detail sheet (MP-D4).
    citation_velocity: float = 0.0
    star_velocity: float = 0.0
    code_url: str = ""
    license: str = "NOASSERTION"
    key_results: str = ""

    def text(self) -> str:
        """Combined text used for TF-IDF features (title + abstract)."""
        return f"{self.title} {self.abstract}"


# ---------------------------------------------------------------------------
# Vectorizer
# ---------------------------------------------------------------------------
class TfidfPaperVectorizer:
    """TF-IDF over paper title + abstract (spec 3.3 step 1).

    Features are TF-IDF vectors over title and abstract. Wraps
    scikit-learn's TfidfVectorizer; see scikit-learn docs for the
    TF-IDF formulation. Follows the NewsIO pattern of converting
    title + description into TF-IDF vectors
    (https://github.com/cmshebeeb/newsio).
    """

    def __init__(
        self,
        max_features: int = 5000,
        ngram_range: Tuple[int, int] = (1, 2),
        stop_words: str = "english",
    ) -> None:
        self._vectorizer = TfidfVectorizer(
            max_features=max_features,
            ngram_range=ngram_range,
            stop_words=stop_words,
        )
        self._fitted = False

    def fit(self, papers: Sequence[Paper]) -> "TfidfPaperVectorizer":
        self._vectorizer.fit([p.text() for p in papers])
        self._fitted = True
        return self

    def transform(self, papers: Sequence[Paper]) -> csr_matrix:
        self._check_fitted()
        return self._vectorizer.transform([p.text() for p in papers])

    def transform_texts(self, texts: Sequence[str]) -> csr_matrix:
        self._check_fitted()
        return self._vectorizer.transform(list(texts))

    def fit_transform(self, papers: Sequence[Paper]) -> csr_matrix:
        self.fit(papers)
        return self.transform(papers)

    @property
    def is_fitted(self) -> bool:
        return self._fitted

    def _check_fitted(self) -> None:
        if not self._fitted:
            raise RuntimeError("TfidfPaperVectorizer must be fitted before transform.")


# ---------------------------------------------------------------------------
# User profile with signal weighting (spec 3.2 / 3.3)
# ---------------------------------------------------------------------------
class UserProfile:
    """Weighted-centroid user profile.

    Implements spec 3.3: "The user profile is the weighted centroid of liked
    and saved papers minus the centroid of disliked papers", matching the
    NewsIO approach of averaging liked articles into the profile vector
    (https://github.com/cmshebeeb/newsio), extended with the spec's
    five-level signal weights (spec 3.2).

    profile = sum_i w(signal_i) * vec_i / sum_i |w(signal_i)|

    Dividing by the sum of absolute weights keeps the profile on a
    comparable scale as feedback accumulates.
    """

    def __init__(
        self,
        dim: int,
        vectorizer: TfidfPaperVectorizer | None = None,
        categories: Sequence[str] = (),
    ) -> None:
        self.dim = dim
        self.vectorizer = vectorizer
        # The user's 3-5 picked arXiv categories; cold start ranks inside them (RECSYS_SPEC 6).
        self.categories = frozenset(categories)
        self._weighted_sum: np.ndarray = np.zeros(dim, dtype=float)
        self._abs_weight_total: float = 0.0
        self.history: List[Tuple[str, str, float]] = []  # (paper_id, signal, weight)
        self.rated: Dict[str, Tuple[Paper, float]] = {}  # paper_id -> (paper, weight), SVM training data

    def record(self, paper: Paper, signal: str) -> None:
        """Vectorize `paper` with the profile's vectorizer and apply `signal` to it."""
        if self.vectorizer is None:
            raise RuntimeError("UserProfile.record needs a fitted vectorizer.")
        self.update(self.vectorizer.transform([paper]), signal, paper_id=paper.paper_id)
        self.rated[paper.paper_id] = (paper, SIGNAL_WEIGHTS[signal])

    def update(self, paper_vector: np.ndarray | csr_matrix, signal: str, paper_id: str = "") -> None:
        """Apply one feedback event to the profile."""
        if signal not in _VALID_SIGNALS:
            raise ValueError(f"Unknown signal {signal!r}. Expected one of {sorted(_VALID_SIGNALS)}.")
        weight = SIGNAL_WEIGHTS[signal]
        if weight == 0.0:
            # Skip: ambiguous, absence is not dislike (spec 3.2). No update.
            self.history.append((paper_id, signal, weight))
            return
        vec = np.asarray(paper_vector.todense() if isinstance(paper_vector, csr_matrix) else paper_vector).ravel()
        if vec.shape[0] != self.dim:
            raise ValueError(f"Vector dim {vec.shape[0]} != profile dim {self.dim}.")
        self._weighted_sum += weight * vec
        self._abs_weight_total += abs(weight)
        self.history.append((paper_id, signal, weight))

    @property
    def vector(self) -> np.ndarray | None:
        """The current profile vector, or None when there is no signal yet."""
        if self._abs_weight_total == 0.0:
            return None
        return self._weighted_sum / self._abs_weight_total

    @property
    def num_interactions(self) -> int:
        """Count of non-zero-weight feedback events."""
        return sum(1 for _, _, w in self.history if w != 0.0)

    def reset(self) -> None:
        self._weighted_sum = np.zeros(self.dim, dtype=float)
        self._abs_weight_total = 0.0
        self.history.clear()
        self.rated.clear()


# ---------------------------------------------------------------------------
# Rankers
# ---------------------------------------------------------------------------
class CosineRanker:
    """Rank candidates by cosine similarity to the profile vector.

    Direct implementation of the NewsIO ranking step: compare the user
    interest vector against candidate TF-IDF vectors by cosine similarity
    (https://github.com/cmshebeeb/newsio).
    """

    @staticmethod
    def score(profile_vector: np.ndarray, candidate_matrix: csr_matrix) -> np.ndarray:
        """Return cosine-similarity scores, one per candidate row."""
        sims = cosine_similarity(profile_vector.reshape(1, -1), candidate_matrix)
        return np.asarray(sims).ravel()

    def rank(
        self,
        profile_vector: np.ndarray | None,
        papers: Sequence[Paper],
        candidate_matrix: csr_matrix,
    ) -> List[Tuple[Paper, float]]:
        if profile_vector is None:
            raise ValueError("CosineRanker needs a non-empty profile; use cold_start_rank instead.")
        scores = self.score(profile_vector, candidate_matrix)
        order = np.argsort(-scores, kind="stable")
        return [(papers[i], float(scores[i])) for i in order]


class PerTagSvmRanker:
    """One linear SVM per tag, trained over TF-IDF vectors (spec 3.1/3.3).

    Mirrors the arXiv Sanity family described in the spec: linear SVM
    classifiers trained over TF-IDF vectors of paper abstracts, one per
    user tag/library. Clean-room implementation using scikit-learn's
    LinearSVC; no code taken from arXiv Sanity or any GPL source.

    Activation rule (spec 3.4): per-tag SVMs activate after 50 rated
    papers. Below that threshold, `fit` is a no-op and `score` returns
    zeros so the hybrid ranker falls back to pure cosine.
    """

    ACTIVATION_THRESHOLD = 50

    def __init__(self, min_samples_per_tag: int = 5) -> None:
        self.min_samples_per_tag = min_samples_per_tag
        self._models: Dict[str, LinearSVC] = {}
        self._fitted = False

    def fit(
        self,
        X: csr_matrix,
        papers: Sequence[Paper],
        feedback_weights: Dict[str, float],
    ) -> "PerTagSvmRanker":
        """Train one SVM per tag from explicit feedback weights.

        Positive examples for a tag: papers carrying that tag with
        feedback weight > 0 (like/save/dwell). Negative examples:
        papers with feedback weight < 0 (dislike), plus papers carrying
        the tag that the user explicitly disliked.
        """
        self._models.clear()
        self._fitted = False
        n_rated = sum(1 for w in feedback_weights.values() if w != 0.0)
        if n_rated < self.ACTIVATION_THRESHOLD:
            return self  # not activated yet (spec 3.4)

        # Collect all tags present in feedback papers.
        all_tags: set[str] = set()
        for p in papers:
            if p.paper_id in feedback_weights:
                all_tags.update(p.tags)

        X_dense_needed = X  # LinearSVC accepts sparse input directly.
        for tag in sorted(all_tags):
            pos_idx, neg_idx = [], []
            for i, p in enumerate(papers):
                w = feedback_weights.get(p.paper_id, 0.0)
                if w == 0.0:
                    continue
                if tag in p.tags:
                    (pos_idx if w > 0 else neg_idx).append(i)
                elif w < 0:
                    # Disliked papers of other tags are negatives too:
                    # they teach the classifier what the tag is *not*.
                    neg_idx.append(i)
            if len(pos_idx) < self.min_samples_per_tag or len(neg_idx) < self.min_samples_per_tag:
                continue
            idx = pos_idx + neg_idx
            y = np.array([1] * len(pos_idx) + [0] * len(neg_idx))
            # Pinned: liblinear's dual solver shuffles, and slates must reproduce from `seed` alone.
            clf = LinearSVC(max_iter=2000, random_state=0)
            clf.fit(X_dense_needed[idx], y)
            self._models[tag] = clf
        self._fitted = bool(self._models)
        return self

    def score(self, X: csr_matrix) -> np.ndarray:
        """Mean decision-function score across trained tag models."""
        if not self._fitted or not self._models:
            return np.zeros(X.shape[0])
        decisions = np.column_stack([m.decision_function(X) for m in self._models.values()])
        return decisions.mean(axis=1)

    @property
    def trained_tags(self) -> List[str]:
        return sorted(self._models)


class HybridRanker:
    """Blend of cosine similarity and per-tag SVM scores (spec 3.3 v1).

    Final score = alpha * cosine_norm + (1 - alpha) * svm_norm,
    where each component is min-max normalized to [0, 1] over the
    candidate set so the blend is scale-invariant.
    """

    def __init__(self, alpha: float = 0.7, svm_ranker: PerTagSvmRanker | None = None) -> None:
        if not 0.0 <= alpha <= 1.0:
            raise ValueError("alpha must be in [0, 1].")
        self.alpha = alpha
        self.svm_ranker = svm_ranker or PerTagSvmRanker()

    @staticmethod
    def _minmax(values: np.ndarray) -> np.ndarray:
        lo, hi = values.min(), values.max()
        if hi - lo < 1e-12:
            return np.zeros_like(values)
        return (values - lo) / (hi - lo)

    def rank(
        self,
        profile_vector: np.ndarray | None,
        papers: Sequence[Paper],
        candidate_matrix: csr_matrix,
    ) -> List[Tuple[Paper, float]]:
        if profile_vector is None:
            raise ValueError("HybridRanker needs a non-empty profile; use cold_start_rank instead.")
        cosine_scores = CosineRanker.score(profile_vector, candidate_matrix)
        svm_scores = self.svm_ranker.score(candidate_matrix)
        blended = self.alpha * self._minmax(cosine_scores) + (1 - self.alpha) * self._minmax(svm_scores)
        order = np.argsort(-blended, kind="stable")
        return [(papers[i], float(blended[i])) for i in order]


# ---------------------------------------------------------------------------
# Cold start + popularity baseline (spec 3.4)
# ---------------------------------------------------------------------------
def _recency_filter(papers: Sequence[Paper], days: int, now: datetime | None = None) -> List[Paper]:
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)
    recent = []
    for p in papers:
        if p.published_at is None:
            recent.append(p)  # keep undated papers rather than dropping them
        elif p.published_at >= cutoff:
            recent.append(p)
    return recent


def _velocity_score(p: Paper, w_cit: float = 0.5, w_star: float = 0.5) -> float:
    return w_cit * p.citation_velocity + w_star * p.star_velocity


def cold_start_rank(
    papers: Sequence[Paper],
    top_n: int | None = None,
    days: int = 7,
    w_citation: float = 0.5,
    w_star: float = 0.5,
    now: datetime | None = None,
) -> List[Tuple[Paper, float]]:
    """Cold-start baseline (spec 3.4, MP-D3).

    New users (zero history) receive papers from the last `days` days
    ranked by a blend of citation velocity (Semantic Scholar,
    https://api.semanticscholar.org/api-docs/) and GitHub star velocity
    (https://docs.github.com/en/rest/search/search?apiVersion=2026-03-10).
    Works with zero user history by construction.
    """
    recent = _recency_filter(papers, days, now=now)
    scored = [(p, _velocity_score(p, w_citation, w_star)) for p in recent]
    scored.sort(key=lambda t: t[1], reverse=True)
    return scored[:top_n] if top_n is not None else scored


def popularity_baseline_rank(
    papers: Sequence[Paper],
    top_n: int | None = None,
    w_citation: float = 0.5,
    w_star: float = 0.5,
) -> List[Tuple[Paper, float]]:
    """Popularity baseline used as the MP-D1 comparison point.

    Same velocity blend as cold start but *without* the recency filter,
    so it measures pure popularity ranking over the whole corpus.
    """
    scored = [(p, _velocity_score(p, w_citation, w_star)) for p in papers]
    scored.sort(key=lambda t: t[1], reverse=True)
    return scored[:top_n] if top_n is not None else scored


# ---------------------------------------------------------------------------
# Slate: freshness + exploration (RECSYS_SPEC 5 and 7)
# ---------------------------------------------------------------------------
class SlateBuilder:
    """K-slot slate with floor(epsilon*K) seeded explore slots at fixed positions."""

    K = 10
    EPSILON = 0.2
    EXPLORE_POSITIONS = (3, 7)  # 0-indexed, i.e. slate positions 4 and 8; never position 1
    HALF_LIFE_DAYS = 14.0

    @staticmethod
    def freshness(paper: Paper, now: datetime) -> float:
        """fresh = 2^(-age / 14 d). Undated papers count as fresh, matching the recency filter."""
        if paper.published_at is None:
            return 1.0
        age_days = max((now - paper.published_at).total_seconds() / 86400.0, 0.0)
        return 2.0 ** (-age_days / SlateBuilder.HALF_LIFE_DAYS)

    @staticmethod
    def assemble(ranked: Sequence[Tuple[Paper, float]], seed: int) -> List[Tuple[Paper, float, str]]:
        """Top K-m of `ranked` exploit; m explore drawn uniformly from the rest with `seed`."""
        n_exploit = SlateBuilder.K - int(SlateBuilder.EPSILON * SlateBuilder.K)
        slate = [(p, s, "exploit") for p, s in ranked[:n_exploit]]
        rest = ranked[n_exploit:]
        n_explore = min(len(SlateBuilder.EXPLORE_POSITIONS), len(rest))
        picks = np.random.default_rng(seed).choice(len(rest), size=n_explore, replace=False)
        for pos, i in zip(SlateBuilder.EXPLORE_POSITIONS, picks):
            paper, score = rest[i]
            slate.insert(min(pos, len(slate)), (paper, score, "explore"))
        return slate


def ranked_slate(
    profile: UserProfile,
    candidates: Sequence[Paper],
    seed: int,
    now: datetime | None = None,
) -> List[Tuple[Paper, float, str]]:
    """Ranked slate of (paper, score, "exploit" | "explore") for one user.

    Z = 0 routes to velocity cold start inside the profile's categories
    (RECSYS_SPEC 6). Otherwise exploit score r = b * fresh, where b is the
    HybridRanker blend (RECSYS_SPEC 5). Candidates must already have passed
    the license gate, which is a filter before scoring, not a multiplier.
    """
    now = now or datetime.now(timezone.utc)
    if profile.vector is None:
        in_categories = [p for p in candidates if not profile.categories or profile.categories & set(p.tags)]
        return SlateBuilder.assemble(cold_start_rank(in_categories, now=now), seed)
    if profile.vectorizer is None:
        raise RuntimeError("ranked_slate needs a profile built with a fitted vectorizer.")

    rated = [p for p, _ in profile.rated.values()]
    svm = PerTagSvmRanker().fit(
        profile.vectorizer.transform(rated),
        rated,
        {pid: w for pid, (_, w) in profile.rated.items()},
    )
    blended = HybridRanker(svm_ranker=svm).rank(profile.vector, candidates, profile.vectorizer.transform(candidates))
    scored = [(p, b * SlateBuilder.freshness(p, now)) for p, b in blended]
    scored.sort(key=lambda t: -t[1])
    return SlateBuilder.assemble(scored, seed)


# ---------------------------------------------------------------------------
# Recommender v2 (PLAN v1.21 U7), behind a flag; v1 stays the default
# ---------------------------------------------------------------------------
class ContrastiveRanker:
    """score = cos(x, c_pos) - beta * max_j cos(x, d_j) over specificity-weighted TF-IDF.

    v1 sums likes and dislikes into one centroid, so six dislikes outweigh two likes. v2 keeps the sides
    apart and adds two fixes taken from the U7 judge's failure patterns:
    - P3, drift to generic-LLM papers: a term found in most candidates says little about taste, so each
      term is weighted by 1 - document frequency over the candidates before any cosine is taken.
    - P5, a topic that keeps coming back after dislikes: the penalty is the nearest single dislike, not
      the dislike centroid, so three dislikes of one cluster are not diluted by every other dislike.
    """

    BETA = 0.5

    def __init__(self, beta: float = BETA) -> None:
        if beta < 0.0:
            raise ValueError("beta must be >= 0.")
        self.beta = beta

    @staticmethod
    def specificity(candidate_matrix: csr_matrix) -> np.ndarray:
        """1 - document frequency: a term in every candidate weighs 0, a term in one weighs ~1."""
        if candidate_matrix.shape[0] < 2:
            return np.ones(candidate_matrix.shape[1])
        return 1.0 - np.asarray((candidate_matrix > 0).mean(axis=0)).ravel()

    @staticmethod
    def _weighted(matrix: csr_matrix, weights: np.ndarray) -> csr_matrix:
        return csr_matrix(matrix.multiply(weights.reshape(1, -1)))

    def embed(self, candidate_matrix: csr_matrix) -> csr_matrix:
        """Candidate rows after specificity weighting; the same space score() and diversity work in."""
        return self._weighted(candidate_matrix, self.specificity(candidate_matrix))

    def score(self, profile: UserProfile, candidate_matrix: csr_matrix) -> np.ndarray:
        if profile.vectorizer is None:
            raise RuntimeError("ContrastiveRanker needs a profile built with a fitted vectorizer.")
        weights = self.specificity(candidate_matrix)
        candidates = self._weighted(candidate_matrix, weights)
        scores = np.zeros(candidate_matrix.shape[0])
        liked = [(p, w) for p, w in profile.rated.values() if w > 0]
        disliked = [p for p, w in profile.rated.values() if w < 0]
        if liked:
            vectors = self._weighted(profile.vectorizer.transform([p for p, _ in liked]), weights)
            mass = np.array([w for _, w in liked])
            centroid = np.asarray(vectors.multiply(mass.reshape(-1, 1)).sum(axis=0)).ravel() / mass.sum()
            scores += CosineRanker.score(centroid, candidates)
        if disliked:
            vectors = self._weighted(profile.vectorizer.transform(disliked), weights)
            scores -= self.beta * cosine_similarity(vectors, candidates).max(axis=0)
        return scores


class DiverseSlate:
    """v2 slate: exploit slots chosen by maximal marginal relevance, explore slots drawn from near the top.

    A single like used to fill the whole deck with that paper's neighbours (P5, 0/24 hits). MMR lets each
    exploit slot trade relevance (weight LAMBDA) against its mean similarity to the slots already chosen. Explore
    slots drawn uniformly from the whole pool hit about as often as chance and fell 7/30 -> 3/30 across
    rounds, so they are drawn from the next EXPLORE_DEPTH papers by rank instead.
    """

    LAMBDA = 0.7
    MMR_DEPTH = 60
    EXPLORE_DEPTH = 40

    @staticmethod
    def assemble(scored: Sequence[Tuple[Paper, float]], rows: csr_matrix, seed: int) -> List[Tuple[Paper, float, str]]:
        """`scored` is sorted by score, descending; `rows[i]` is the embedding of scored[i]."""
        n_exploit = SlateBuilder.K - int(SlateBuilder.EPSILON * SlateBuilder.K)
        rows = csr_matrix(normalize(rows))
        top = scored[0][1]
        chosen: List[int] = []
        for _ in range(min(n_exploit, len(scored))):
            best, best_value = -1, -np.inf
            for i in range(min(DiverseSlate.MMR_DEPTH, len(scored))):
                if i in chosen:
                    continue
                overlap = float(np.mean([rows[i].multiply(rows[j]).sum() for j in chosen])) if chosen else 0.0
                value = DiverseSlate.LAMBDA * scored[i][1] / (top or 1.0) - (1 - DiverseSlate.LAMBDA) * overlap
                if value > best_value:
                    best, best_value = i, value
            chosen.append(best)
        slate = [(*scored[i], "exploit") for i in chosen]
        rest = [t for i, t in enumerate(scored) if i not in chosen][:DiverseSlate.EXPLORE_DEPTH]
        n_explore = min(len(SlateBuilder.EXPLORE_POSITIONS), len(rest))
        picks = np.random.default_rng(seed).choice(len(rest), size=n_explore, replace=False)
        for pos, i in zip(SlateBuilder.EXPLORE_POSITIONS, picks):
            slate.insert(min(pos, len(slate)), (*rest[i], "explore"))
        return slate


def ranked_slate_v2(
    profile: UserProfile,
    candidates: Sequence[Paper],
    seed: int,
    now: datetime | None = None,
) -> List[Tuple[Paper, float, str]]:
    """ranked_slate with ContrastiveRanker in place of the profile-vector cosine and DiverseSlate in place of
    SlateBuilder.assemble. Cold start, the SVM blend and freshness are v1's."""
    now = now or datetime.now(timezone.utc)
    if profile.vector is None:
        return ranked_slate(profile, candidates, seed, now=now)
    if profile.vectorizer is None:
        raise RuntimeError("ranked_slate_v2 needs a profile built with a fitted vectorizer.")
    rated = [p for p, _ in profile.rated.values()]
    svm = PerTagSvmRanker().fit(
        profile.vectorizer.transform(rated),
        rated,
        {pid: w for pid, (_, w) in profile.rated.items()},
    )
    matrix = profile.vectorizer.transform(candidates)
    ranker = ContrastiveRanker()
    hybrid = HybridRanker(svm_ranker=svm)
    blended = (hybrid.alpha * HybridRanker._minmax(ranker.score(profile, matrix))
               + (1 - hybrid.alpha) * HybridRanker._minmax(svm.score(matrix)))
    fresh = [SlateBuilder.freshness(p, now) for p in candidates]
    order = sorted(range(len(candidates)), key=lambda i: -float(blended[i]) * fresh[i])
    scored = [(candidates[i], float(blended[i]) * fresh[i]) for i in order]
    return DiverseSlate.assemble(scored, ranker.embed(matrix)[order], seed)


RECOMMENDERS = MappingProxyType({"v1": ranked_slate, "v2": ranked_slate_v2})
DEFAULT_RECOMMENDER = "v1"


# ---------------------------------------------------------------------------
# Per-paper detail (MP-D4)
# ---------------------------------------------------------------------------
def get_paper_detail(p: Paper) -> Dict[str, str | float]:
    """Detail payload for the paper detail sheet (MP-D4).

    Exposes abstract, key results, code link, license, and citation
    velocity — the five fields the must-pass criterion requires the
    detail sheet to show.
    """
    return {
        "paper_id": p.paper_id,
        "title": p.title,
        "abstract": p.abstract,
        "key_results": p.key_results,
        "code_link": p.code_url,
        "license": p.license,
        "citation_velocity": p.citation_velocity,
        "star_velocity": p.star_velocity,
        "tags": list(p.tags),
    }


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------
def precision_at_k(ranked_ids: Sequence[str], relevant_ids: Sequence[str], k: int = 10) -> float:
    """Precision@k over a ranked id list."""
    if k <= 0:
        raise ValueError("k must be positive.")
    relevant = set(relevant_ids)
    top_k = list(ranked_ids)[:k]
    if not top_k:
        return 0.0
    hits = sum(1 for pid in top_k if pid in relevant)
    return hits / len(top_k)


class RankingMetrics:
    """Rank-aware offline metrics (RECSYS_SPEC A6)."""

    @staticmethod
    def ndcg_at_k(ranked_ids: Sequence[str], relevant_ids: Sequence[str], k: int = 10) -> float:
        """Binary-gain NDCG@k: DCG over the top k, divided by the DCG of an ideal ranking."""
        if k <= 0:
            raise ValueError("k must be positive.")
        relevant = set(relevant_ids)
        dcg = sum(1.0 / np.log2(i + 2) for i, pid in enumerate(list(ranked_ids)[:k]) if pid in relevant)
        ideal = sum(1.0 / np.log2(i + 2) for i in range(min(len(relevant), k)))
        return dcg / ideal if ideal > 0 else 0.0
