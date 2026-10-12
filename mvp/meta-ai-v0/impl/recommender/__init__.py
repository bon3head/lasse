"""Paper Swipe Aggregator — Recommender v1.

Content-based TF-IDF + cosine + per-tag SVM recommender.
See README.md for spec mapping and usage.
"""

from .recommender import (
    SIGNAL_WEIGHTS,
    Paper,
    TfidfPaperVectorizer,
    UserProfile,
    CosineRanker,
    PerTagSvmRanker,
    HybridRanker,
    SlateBuilder,
    RankingMetrics,
    cold_start_rank,
    popularity_baseline_rank,
    ranked_slate,
    get_paper_detail,
    precision_at_k,
)

__all__ = [
    "SIGNAL_WEIGHTS",
    "Paper",
    "TfidfPaperVectorizer",
    "UserProfile",
    "CosineRanker",
    "PerTagSvmRanker",
    "HybridRanker",
    "SlateBuilder",
    "RankingMetrics",
    "cold_start_rank",
    "popularity_baseline_rank",
    "ranked_slate",
    "get_paper_detail",
    "precision_at_k",
]
